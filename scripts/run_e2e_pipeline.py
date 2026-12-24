#!/usr/bin/env python3
"""
Automated End-to-End Pipeline: S3 -> AWS Glue -> Amazon Athena -> K-means RFM -> S3
Project: Customer Clustering (RFM + K-means) and a Segmentation Dashboard
Environment: AWS Academy Learner Lab (us-east-1 / us-west-2, LabRole, no new IAM roles)

Usage examples:
    # Run full end-to-end pipeline on AWS Learner Lab
    python scripts/run_e2e_pipeline.py

    # Skip Glue Crawler (when schema of online_retail_raw is already registered)
    python scripts/run_e2e_pipeline.py --skip-crawler

    # Use CloudFormation Athena WorkGroup created in Commit 1
    python scripts/run_e2e_pipeline.py --workgroup rfm-analytics-wg --skip-crawler

    # Validate SQL parsing, output schema compatibility, and K-means locally without AWS
    python scripts/run_e2e_pipeline.py --dry-run-local
"""

from __future__ import annotations

import argparse
import io
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import (
    calinski_harabasz_score,
    davies_bouldin_score,
    silhouette_samples,
    silhouette_score,
)
from sklearn.preprocessing import StandardScaler

# ------------------------------------------------------------------------------
# Default configuration (matches Week 1-2 resources)
# ------------------------------------------------------------------------------
DEFAULT_BUCKET = "rfm-clustering-hk1-2026-24110117"
DEFAULT_REGION = "us-east-1"
DEFAULT_DATABASE = "retail_rfm_db"
DEFAULT_CRAWLER = "retail-raw-crawler"
DEFAULT_WORKGROUP = "rfm-analytics-wg"
DEFAULT_RAW_KEY = "raw/online_retail_raw.csv"
DEFAULT_RFM_PREFIX = "rfm-features/customer_rfm/"
DEFAULT_ATHENA_RESULTS_PREFIX = "athena-results/"
DEFAULT_OUTPUT_PREFIX = "model-output/"
DEFAULT_K = 3
DEFAULT_EXPECTED_CUSTOMERS = 4336
FEATURES = ["recency", "frequency", "monetary"]
REQUIRED_COLS = ["customer_id", *FEATURES]

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SQL_COMPUTE_RFM = PROJECT_ROOT / "sql" / "01_compute_rfm.sql"
SQL_EXPORT_CTAS = PROJECT_ROOT / "sql" / "02_export_rfm_ctas.sql"
LOCAL_SAMPLE = PROJECT_ROOT / "data" / "processed" / "rfm_features_sample.csv"
DEFAULT_SUMMARY_OUT = PROJECT_ROOT / "data" / "processed" / "model_output_local" / "e2e_run_summary.json"


# ------------------------------------------------------------------------------
# SQL helpers
# ------------------------------------------------------------------------------
def _strip_sql_line_comment(line: str) -> str:
    """Strip '-- ...' comment from a SQL line while ignoring '--' inside single quotes."""
    in_quote = False
    i = 0
    while i < len(line):
        ch = line[i]
        if ch == "'":
            if in_quote and i + 1 < len(line) and line[i + 1] == "'":
                i += 2
                continue
            in_quote = not in_quote
        elif not in_quote and ch == "-" and i + 1 < len(line) and line[i + 1] == "-":
            return line[:i]
        i += 1
    return line


def split_sql_statements(sql_text: str) -> list[str]:
    """Strip '--' comments (full-line and trailing inline) and split SQL into statements."""
    cleaned_lines = [_strip_sql_line_comment(line) for line in sql_text.splitlines()]
    joined = "\n".join(cleaned_lines)
    return [stmt.strip() for stmt in joined.split(";") if stmt.strip()]


def parameterize_sql(sql: str, bucket: str, database: str) -> str:
    """Substitute target bucket and Glue database names when overridden via CLI flags."""
    return sql.replace(DEFAULT_BUCKET, bucket).replace(DEFAULT_DATABASE, database)


def extract_view_statements(sql_path: Path, bucket: str = DEFAULT_BUCKET, database: str = DEFAULT_DATABASE) -> list[str]:
    """Extract CREATE OR REPLACE VIEW statements from 01_compute_rfm.sql."""
    stmts = split_sql_statements(sql_path.read_text(encoding="utf-8"))
    views = [parameterize_sql(s, bucket, database) for s in stmts if s.upper().startswith("CREATE OR REPLACE VIEW")]
    if len(views) < 2:
        raise ValueError(f"Expected >= 2 CREATE OR REPLACE VIEW statements in {sql_path}, got {len(views)}")
    return views


def extract_ctas_statement(sql_path: Path, bucket: str = DEFAULT_BUCKET, database: str = DEFAULT_DATABASE) -> str:
    """Extract CREATE TABLE ... AS SELECT statement from 02_export_rfm_ctas.sql."""
    stmts = split_sql_statements(sql_path.read_text(encoding="utf-8"))
    ctas = [parameterize_sql(s, bucket, database) for s in stmts if s.upper().startswith("CREATE TABLE")]
    if len(ctas) != 1:
        raise ValueError(f"Expected 1 CREATE TABLE CTAS statement in {sql_path}, got {len(ctas)}")
    return ctas[0]


# ------------------------------------------------------------------------------
# AWS helpers (imported lazily so --dry-run-local works without boto3/creds)
# ------------------------------------------------------------------------------
def delete_s3_prefix(s3_client: Any, bucket: str, prefix: str) -> int:
    """Delete all objects under a specific S3 prefix (required for idempotent Athena CTAS)."""
    deleted = 0
    paginator = s3_client.get_paginator("list_objects_v2")
    for page in paginator.paginate(Bucket=bucket, Prefix=prefix):
        objects = [{"Key": obj["Key"]} for obj in page.get("Contents", []) if not obj["Key"].endswith("/")]
        if not objects:
            continue
        for i in range(0, len(objects), 1000):
            chunk = objects[i : i + 1000]
            s3_client.delete_objects(Bucket=bucket, Delete={"Objects": chunk})
            deleted += len(chunk)
    return deleted


def verify_raw_data(s3_client: Any, bucket: str, raw_key: str) -> dict[str, Any]:
    """Verify that raw CSV exists on S3 and return size metadata."""
    resp = s3_client.head_object(Bucket=bucket, Key=raw_key)
    size_mb = resp["ContentLength"] / (1024 * 1024)
    print(f"[STEP 1/4] Raw data verified: s3://{bucket}/{raw_key} ({size_mb:.2f} MB)")
    return {"bucket": bucket, "key": raw_key, "size_bytes": resp["ContentLength"]}


def run_glue_crawler(glue_client: Any, crawler_name: str, poll_seconds: int = 10, timeout_seconds: int = 600) -> dict[str, Any]:
    """Trigger Glue Crawler and wait until state returns to READY."""
    print(f"[STEP 1/4] Starting Glue Crawler '{crawler_name}'...")
    t0 = time.monotonic()
    info = glue_client.get_crawler(Name=crawler_name)["Crawler"]
    state = info.get("State", "UNKNOWN")

    if state == "READY":
        glue_client.start_crawler(Name=crawler_name)
        time.sleep(2)
    else:
        print(f"           Crawler is already '{state}', waiting for completion...")

    while True:
        elapsed = time.monotonic() - t0
        if elapsed > timeout_seconds:
            raise TimeoutError(f"Glue Crawler '{crawler_name}' timed out after {timeout_seconds}s")
        info = glue_client.get_crawler(Name=crawler_name)["Crawler"]
        state = info.get("State", "UNKNOWN")
        last_crawl = info.get("LastCrawl", {})
        if state == "READY":
            status = last_crawl.get("Status", "UNKNOWN")
            print(f"[OK] Glue Crawler finished in {elapsed:.1f}s (LastCrawl status: {status})")
            if status not in ("SUCCEEDED", "UNKNOWN"):
                raise RuntimeError(f"Glue Crawler failed: {last_crawl.get('ErrorMessage', status)}")
            return {"crawler_name": crawler_name, "status": status, "duration_sec": round(elapsed, 2)}
        print(f"           Crawler state: {state} ({elapsed:.0f}s elapsed)...")
        time.sleep(poll_seconds)


def resolve_workgroup(athena_client: Any, requested_wg: str) -> tuple[str, bool]:
    """
    Resolve Athena WorkGroup and inspect EnforceWorkGroupConfiguration.
    Falls back to 'primary' if requested WorkGroup does not exist or is disabled.
    """
    for candidate in ([requested_wg, "primary"] if requested_wg != "primary" else ["primary"]):
        try:
            wg = athena_client.get_work_group(WorkGroup=candidate)["WorkGroup"]
            if wg.get("State", "ENABLED") != "ENABLED":
                print(f"[WARN] Athena WorkGroup '{candidate}' is DISABLED -> trying fallback.")
                continue
            cfg = wg.get("Configuration", {})
            enforced = bool(cfg.get("EnforceWorkGroupConfiguration", False))
            has_output = bool(cfg.get("ResultConfiguration", {}).get("OutputLocation"))
            return candidate, (enforced and has_output)
        except Exception:
            if candidate != "primary":
                print(f"[WARN] Athena WorkGroup '{candidate}' not found -> falling back to 'primary'.")
    return "primary", False


def run_athena_query(
    athena_client: Any,
    query: str,
    database: str,
    workgroup: str,
    enforced_output: bool,
    output_location: str,
    label: str,
    poll_seconds: int = 2,
    timeout_seconds: int = 300,
) -> dict[str, Any]:
    """Execute one Athena SQL statement and return execution metrics."""
    kwargs: dict[str, Any] = {
        "QueryString": query,
        "QueryExecutionContext": {"Database": database},
        "WorkGroup": workgroup,
    }
    if not enforced_output:
        kwargs["ResultConfiguration"] = {"OutputLocation": output_location}

    t0 = time.monotonic()
    qid = athena_client.start_query_execution(**kwargs)["QueryExecutionId"]

    while True:
        elapsed = time.monotonic() - t0
        if elapsed > timeout_seconds:
            raise TimeoutError(f"Athena query '{label}' ({qid}) timed out after {timeout_seconds}s")
        qe = athena_client.get_query_execution(QueryExecutionId=qid)["QueryExecution"]
        status = qe["Status"]
        state = status["State"]
        if state in ("SUCCEEDED", "FAILED", "CANCELLED"):
            stats = qe.get("Statistics", {})
            scanned_bytes = int(stats.get("DataScannedInBytes", 0))
            engine_ms = int(stats.get("EngineExecutionTimeInMillis", 0))
            if state != "SUCCEEDED":
                reason = status.get("StateChangeReason", "Unknown error")
                raise RuntimeError(f"Athena query '{label}' {state}: {reason}")
            print(
                f"[OK] Athena '{label}' ({qid}) | "
                f"scanned={scanned_bytes / 1024:.2f} KB | engine={engine_ms} ms"
            )
            return {
                "label": label,
                "query_execution_id": qid,
                "state": state,
                "data_scanned_bytes": scanned_bytes,
                "engine_execution_ms": engine_ms,
                "wall_time_sec": round(elapsed, 2),
            }
        time.sleep(poll_seconds)


def load_rfm_from_s3(s3_client: Any, bucket: str, prefix: str) -> pd.DataFrame:
    """Download and read Athena CTAS Parquet/CSV objects (including extension-less Parquet files)."""
    frames: list[pd.DataFrame] = []
    paginator = s3_client.get_paginator("list_objects_v2")
    for page in paginator.paginate(Bucket=bucket, Prefix=prefix):
        for obj in page.get("Contents", []):
            key = obj["Key"]
            name = key.rsplit("/", 1)[-1]
            if key.endswith("/") or obj["Size"] == 0 or name.startswith(("_", ".")) or name.endswith(".metadata"):
                continue
            body = s3_client.get_object(Bucket=bucket, Key=key)["Body"].read()
            if key.endswith(".csv") or key.endswith(".csv.gz"):
                frames.append(pd.read_csv(io.BytesIO(body), compression="infer" if key.endswith(".gz") else None))
            else:
                try:
                    frames.append(pd.read_parquet(io.BytesIO(body)))
                except Exception:
                    frames.append(pd.read_csv(io.BytesIO(body)))
    if not frames:
        raise FileNotFoundError(f"No RFM feature files found under s3://{bucket}/{prefix}")
    return pd.concat(frames, ignore_index=True)


# ------------------------------------------------------------------------------
# Data validation & K-means clustering (100% schema parity with Notebooks 01 & 02)
# ------------------------------------------------------------------------------
def rule_label(r_score: float, f_score: float, m_score: float) -> str:
    """Assign marketing-friendly segment name from standardized RFM centroids."""
    fm = (f_score + m_score) / 2.0
    if r_score > 0:
        if fm >= 0.8:
            return "Champions"
        if fm > 0:
            return "Loyal Customers"
        return "Potential Loyalists"
    if fm > 0:
        return "At Risk"
    if r_score <= -0.8 and fm <= -0.5:
        return "Lost"
    return "Hibernating"


def validate_rfm(df: pd.DataFrame, expected_customers: int | None) -> None:
    """Validate RFM schema, primary key uniqueness, nulls, positive ranges, and row count."""
    missing = [c for c in REQUIRED_COLS if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns in RFM dataset: {missing}")

    if df[REQUIRED_COLS].isna().any().any():
        raise ValueError("RFM dataset contains NULL values in required columns.")

    if df["customer_id"].duplicated().any():
        dup_cnt = int(df["customer_id"].duplicated().sum())
        raise ValueError(f"RFM dataset contains {dup_cnt} duplicate customer_id row(s).")

    if (df["recency"] < 0).any() or (df["frequency"] <= 0).any() or (df["monetary"] <= 0).any():
        raise ValueError("RFM dataset contains invalid non-positive Frequency/Monetary or negative Recency.")

    n_rows = len(df)
    if expected_customers is not None and n_rows != expected_customers:
        print(f"[WARN] Expected {expected_customers} customers, got {n_rows}. Verify upstream data.")
    else:
        print(f"[OK] Data validation passed: {n_rows:,} unique valid customers.")


def run_kmeans_rfm(
    df: pd.DataFrame,
    k: int = DEFAULT_K,
    random_state: int = 42,
    n_init: int = 10,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """
    Apply log1p + StandardScaler + KMeans(K), compute metrics, and produce
    customer_segments & cluster_summary DataFrames with exact schema parity
    required by notebooks/01_kmeans_rfm_sagemaker.ipynb and notebooks/02_segmentation_dashboard.ipynb.
    """
    work = df.copy()
    X_log = np.log1p(work[FEATURES].astype(float))
    for col in FEATURES:
        work[f"log1p_{col}"] = X_log[col]

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X_log)

    model = KMeans(n_clusters=k, random_state=random_state, n_init=n_init)
    labels = model.fit_predict(X_scaled)

    sil = float(silhouette_score(X_scaled, labels))
    sil_vals = silhouette_samples(X_scaled, labels)
    db = float(davies_bouldin_score(X_scaled, labels))
    ch = float(calinski_harabasz_score(X_scaled, labels))

    centers = pd.DataFrame(model.cluster_centers_, columns=FEATURES)
    centers.index.name = "cluster"
    profile = centers.rename(columns={"recency": "r_score", "frequency": "f_score", "monetary": "m_score"})
    profile["r_score"] = -profile["r_score"]
    profile["composite_score"] = profile[["r_score", "f_score", "m_score"]].mean(axis=1)
    profile["segment"] = [rule_label(r.r_score, r.f_score, r.m_score) for r in profile.itertuples()]
    profile = profile.sort_values("composite_score", ascending=False)
    profile["segment"] = [
        seg if i == 0 else f"{seg} (Tier {i + 1})"
        for seg, i in zip(profile["segment"], profile.groupby("segment").cumcount())
    ]
    profile = profile.sort_index()

    cluster_to_segment = profile["segment"].to_dict()
    work["cluster"] = labels
    work["segment"] = work["cluster"].map(cluster_to_segment)
    work["silhouette"] = sil_vals

    total_customers = len(work)
    total_revenue = float(work["monetary"].sum())
    summary = (
        work.groupby(["cluster", "segment"], as_index=False)
        .agg(
            n_customers=("customer_id", "count"),
            recency_mean=("recency", "mean"),
            recency_median=("recency", "median"),
            frequency_mean=("frequency", "mean"),
            frequency_median=("frequency", "median"),
            monetary_mean=("monetary", "mean"),
            monetary_median=("monetary", "median"),
            monetary_sum=("monetary", "sum"),
        )
    )
    summary["pct_customers"] = 100.0 * summary["n_customers"] / total_customers
    summary["pct_revenue"] = 100.0 * summary["monetary_sum"] / total_revenue
    summary = summary.merge(
        profile[["r_score", "f_score", "m_score", "composite_score"]].reset_index(),
        on="cluster",
    )
    summary["silhouette_cluster_mean"] = (
        pd.Series(sil_vals).groupby(work["cluster"]).mean().reindex(summary["cluster"]).values
    )
    summary["k"] = k
    summary["silhouette_overall"] = sil
    summary = summary.sort_values("composite_score", ascending=False).reset_index(drop=True)

    metrics = {
        "n_customers": total_customers,
        "total_revenue_gbp": round(total_revenue, 2),
        "k": k,
        "silhouette_score": round(sil, 4),
        "davies_bouldin_index": round(db, 4),
        "calinski_harabasz_score": round(ch, 2),
        "inertia": round(float(model.inertia_), 2),
    }
    return work, summary, metrics


def upload_csv_to_s3(s3_client: Any, bucket: str, key: str, df: pd.DataFrame) -> None:
    buf = io.StringIO()
    df.to_csv(buf, index=False)
    s3_client.put_object(
        Bucket=bucket,
        Key=key,
        Body=buf.getvalue().encode("utf-8"),
        ContentType="text/csv",
        ServerSideEncryption="AES256",
    )
    print(f"[OK] Uploaded s3://{bucket}/{key} ({len(df):,} rows)")


def upload_json_to_s3(s3_client: Any, bucket: str, key: str, payload: dict[str, Any]) -> None:
    s3_client.put_object(
        Bucket=bucket,
        Key=key,
        Body=json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8"),
        ContentType="application/json",
        ServerSideEncryption="AES256",
    )
    print(f"[OK] Uploaded s3://{bucket}/{key}")


# ------------------------------------------------------------------------------
# Main orchestration
# ------------------------------------------------------------------------------
def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="End-to-end RFM K-means pipeline (Glue -> Athena -> K-means -> S3).")
    p.add_argument("--bucket", default=DEFAULT_BUCKET)
    p.add_argument("--region", default=DEFAULT_REGION)
    p.add_argument("--database", default=DEFAULT_DATABASE)
    p.add_argument("--crawler", default=DEFAULT_CRAWLER)
    p.add_argument("--workgroup", default=DEFAULT_WORKGROUP)
    p.add_argument("--k", type=int, default=DEFAULT_K)
    p.add_argument("--expected-customers", type=int, default=DEFAULT_EXPECTED_CUSTOMERS)
    p.add_argument("--skip-crawler", action="store_true", help="Skip Glue Crawler run if raw table schema is already ready.")
    p.add_argument("--skip-athena", action="store_true", help="Skip Athena SQL/CTAS and read existing Parquet from S3.")
    p.add_argument("--summary-out", type=Path, default=DEFAULT_SUMMARY_OUT, help="Local path to save e2e_run_summary.json.")
    p.add_argument("--dry-run-local", action="store_true", help="Validate SQL parsing and run K-means on local sample CSV without AWS.")
    return p.parse_args()


def main() -> int:
    args = parse_args()
    started_at = datetime.now(timezone.utc)
    t_pipeline = time.monotonic()

    print("=" * 68)
    print("RFM K-MEANS END-TO-END PIPELINE")
    print(f"Start time (UTC) : {started_at.strftime('%Y-%m-%d %H:%M:%S UTC')}")
    print(f"Mode             : {'DRY-RUN LOCAL' if args.dry_run_local else f'AWS ({args.region})'}")
    print("=" * 68)

    # Parse & parameterize SQL up front so syntax errors fail fast before AWS calls
    view_queries = extract_view_statements(SQL_COMPUTE_RFM, bucket=args.bucket, database=args.database)
    ctas_query = extract_ctas_statement(SQL_EXPORT_CTAS, bucket=args.bucket, database=args.database)
    print(f"[OK] Loaded SQL files: {len(view_queries)} view queries + 1 CTAS query.")

    summary_payload: dict[str, Any] = {
        "run_timestamp_utc": started_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "mode": "dry-run-local" if args.dry_run_local else "aws",
        "region": args.region,
        "bucket": args.bucket,
        "database": args.database,
        "crawler": args.crawler,
        "workgroup": args.workgroup,
        "status": "FAILED",
        "athena_queries": [],
        "total_athena_data_scanned_bytes": 0,
        "total_athena_data_scanned_kb": 0.0,
        "ctas_raw_scanned_mb": 0.0,
        "parquet_rfm_scanned_kb": 0.0,
        "scan_reduction_pct": 0.0,
    }

    try:
        if args.dry_run_local:
            if not LOCAL_SAMPLE.exists():
                raise FileNotFoundError(f"Local sample not found: {LOCAL_SAMPLE}")
            df_rfm = pd.read_csv(LOCAL_SAMPLE)
            validate_rfm(df_rfm, expected_customers=None)
            segmented, seg_summary, metrics = run_kmeans_rfm(df_rfm, k=args.k)
            summary_payload["model_metrics"] = metrics
            summary_payload["segments"] = seg_summary.round(4).to_dict(orient="records")
            summary_payload["execution_time_sec"] = round(time.monotonic() - t_pipeline, 2)
            summary_payload["status"] = "SUCCEEDED"
            print("\n[SUMMARY - DRY-RUN LOCAL]")
            print(json.dumps(metrics, indent=2))
            cols_show = ["cluster", "segment", "n_customers", "pct_customers", "monetary_sum", "pct_revenue"]
            print(seg_summary[cols_show].round(2).to_string(index=False))
            args.summary_out.parent.mkdir(parents=True, exist_ok=True)
            args.summary_out.write_text(json.dumps(summary_payload, indent=2, ensure_ascii=False), encoding="utf-8")
            print(f"[OK] Saved local summary: {args.summary_out}")
            return 0

        # Real AWS execution
        import boto3

        sts = boto3.client("sts", region_name=args.region)
        s3 = boto3.client("s3", region_name=args.region)
        glue = boto3.client("glue", region_name=args.region)
        athena = boto3.client("athena", region_name=args.region)

        ident = sts.get_caller_identity()
        summary_payload["account_id"] = ident["Account"]
        summary_payload["caller_arn"] = ident["Arn"]
        print(f"Account ID       : {ident['Account']}")
        print(f"Caller ARN       : {ident['Arn']}")

        # Step 1: Verify raw CSV & optionally run Glue Crawler
        summary_payload["raw_data"] = verify_raw_data(s3, args.bucket, DEFAULT_RAW_KEY)
        if args.skip_crawler:
            print("[STEP 1/4] Skipping Glue Crawler (--skip-crawler).")
            summary_payload["glue_crawler"] = {"crawler_name": args.crawler, "status": "SKIPPED"}
        else:
            summary_payload["glue_crawler"] = run_glue_crawler(glue, args.crawler)

        # Step 2: Athena Views + idempotent CTAS Parquet export
        if args.skip_athena:
            print("[STEP 2/4] Skipping Athena SQL/CTAS (--skip-athena).")
        else:
            active_wg, enforced_out = resolve_workgroup(athena, args.workgroup)
            summary_payload["workgroup"] = active_wg
            athena_out = f"s3://{args.bucket}/{DEFAULT_ATHENA_RESULTS_PREFIX}"
            print(f"[STEP 2/4] Running Athena pipeline (workgroup={active_wg}, enforced_output={enforced_out})...")

            for idx, q in enumerate(view_queries, start=1):
                res = run_athena_query(athena, q, args.database, active_wg, enforced_out, athena_out, f"view_{idx}")
                summary_payload["athena_queries"].append(res)

            # Idempotent CTAS cleanup
            drop_res = run_athena_query(
                athena,
                f"DROP TABLE IF EXISTS {args.database}.customer_rfm_features",
                args.database,
                active_wg,
                enforced_out,
                athena_out,
                "drop_customer_rfm_features",
            )
            summary_payload["athena_queries"].append(drop_res)

            removed = delete_s3_prefix(s3, args.bucket, DEFAULT_RFM_PREFIX)
            print(f"[OK] Cleared {removed} old object(s) under s3://{args.bucket}/{DEFAULT_RFM_PREFIX}")

            ctas_res = run_athena_query(
                athena, ctas_query, args.database, active_wg, enforced_out, athena_out, "ctas_customer_rfm_features"
            )
            summary_payload["athena_queries"].append(ctas_res)

            verify_res = run_athena_query(
                athena,
                (
                    "SELECT COUNT(*) AS n_customers, ROUND(SUM(monetary), 2) AS total_revenue, "
                    "AVG(recency) AS avg_r, AVG(frequency) AS avg_f "
                    f"FROM {args.database}.customer_rfm_features"
                ),
                args.database,
                active_wg,
                enforced_out,
                athena_out,
                "verify_parquet_rfm_stats",
            )
            summary_payload["athena_queries"].append(verify_res)

            total_bytes = sum(q["data_scanned_bytes"] for q in summary_payload["athena_queries"])
            ctas_bytes = ctas_res["data_scanned_bytes"]
            parquet_bytes = verify_res["data_scanned_bytes"]
            summary_payload["total_athena_data_scanned_bytes"] = total_bytes
            summary_payload["total_athena_data_scanned_kb"] = round(total_bytes / 1024.0, 2)
            summary_payload["ctas_raw_scanned_mb"] = round(ctas_bytes / (1024.0 * 1024.0), 2)
            summary_payload["parquet_rfm_scanned_kb"] = round(parquet_bytes / 1024.0, 2)
            if ctas_bytes > 0:
                summary_payload["scan_reduction_pct"] = round((1.0 - parquet_bytes / ctas_bytes) * 100.0, 4)

        # Step 3: Read Parquet RFM from S3, validate & run K-means
        print(f"[STEP 3/4] Reading RFM Parquet from s3://{args.bucket}/{DEFAULT_RFM_PREFIX}...")
        df_rfm = load_rfm_from_s3(s3, args.bucket, DEFAULT_RFM_PREFIX)
        validate_rfm(df_rfm, expected_customers=args.expected_customers)
        segmented, seg_summary, metrics = run_kmeans_rfm(df_rfm, k=args.k)
        summary_payload["model_metrics"] = metrics
        summary_payload["segments"] = seg_summary.round(4).to_dict(orient="records")

        # Step 4: Upload results + run summary to S3 & save locally for CloudWatch script
        summary_payload["execution_time_sec"] = round(time.monotonic() - t_pipeline, 2)
        summary_payload["status"] = "SUCCEEDED"

        print(f"[STEP 4/4] Uploading clustering outputs to s3://{args.bucket}/{DEFAULT_OUTPUT_PREFIX}...")
        upload_csv_to_s3(s3, args.bucket, f"{DEFAULT_OUTPUT_PREFIX}customer_segments.csv", segmented)
        upload_csv_to_s3(s3, args.bucket, f"{DEFAULT_OUTPUT_PREFIX}cluster_summary.csv", seg_summary)
        upload_json_to_s3(s3, args.bucket, f"{DEFAULT_OUTPUT_PREFIX}e2e_run_summary.json", summary_payload)

        args.summary_out.parent.mkdir(parents=True, exist_ok=True)
        args.summary_out.write_text(json.dumps(summary_payload, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"[OK] Saved local run summary for CloudWatch: {args.summary_out}")

        print("\n" + "=" * 68)
        print(f"[HOÀN TẤT] E2E Pipeline succeeded in {summary_payload['execution_time_sec']:.2f}s")
        print(
            f"Customers: {metrics['n_customers']:,} | Revenue: £{metrics['total_revenue_gbp']:,.2f} | "
            f"K={metrics['k']} | Silhouette={metrics['silhouette_score']:.3f} | DB={metrics['davies_bouldin_index']:.3f}"
        )
        print("=" * 68)
        return 0

    except Exception as exc:
        summary_payload["error"] = str(exc)
        summary_payload["execution_time_sec"] = round(time.monotonic() - t_pipeline, 2)
        args.summary_out.parent.mkdir(parents=True, exist_ok=True)
        args.summary_out.write_text(json.dumps(summary_payload, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"\n[ERROR] Pipeline failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
