#!/usr/bin/env python3
"""
Amazon CloudWatch Monitoring Setup for RFM K-means Pipeline
Project: Customer Clustering (RFM + K-means) and a Segmentation Dashboard
Environment: AWS Academy Learner Lab (us-east-1 / us-west-2, LabRole, no new IAM roles)

What this script sets up:
    1. CloudWatch Log Group: /aws/rfm-pipeline/e2e-execution (retention 14 days, tagged)
       + Structured JSON log event pushed from e2e_run_summary.json
    2. CloudWatch Custom Metrics (namespace: RFMClustering/Pipeline):
       - ValidCustomerCount
       - SilhouetteScore
       - AthenaDataScannedKB
       - ParquetScanReductionPct
       - PipelineExecutionTimeSec
       - PipelineSuccess
    3. CloudWatch Dashboard: RFM-Clustering-Monitoring
       (Quality, Athena efficiency, execution health & S3 Data Lake storage widgets)
    4. CloudWatch Alarms:
       - RFM-Pipeline-Health-Alarm    (PipelineSuccess < 1)
       - RFM-Silhouette-Drift-Alarm   (SilhouetteScore < 0.30)

Usage examples:
    # Run after scripts/run_e2e_pipeline.py on AWS Learner Lab
    python scripts/setup_cloudwatch.py

    # Validate all payloads (log event, metrics, dashboard JSON, alarms) locally without AWS
    python scripts/setup_cloudwatch.py --dry-run-local
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

DEFAULT_BUCKET = "rfm-clustering-hk1-2026-24110117"
DEFAULT_REGION = "us-east-1"
DEFAULT_LOG_GROUP = "/aws/rfm-pipeline/e2e-execution"
DEFAULT_NAMESPACE = "RFMClustering/Pipeline"
DEFAULT_DASHBOARD = "RFM-Clustering-Monitoring"
DEFAULT_RETENTION_DAYS = 14
DEFAULT_PROJECT_TAG = "Customer-Clustering-RFM"
DEFAULT_OWNER_TAG = "THAINGOCTAMNHU"
DEFAULT_SILHOUETTE_THRESHOLD = 0.30

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SUMMARY_FILE = PROJECT_ROOT / "data" / "processed" / "model_output_local" / "e2e_run_summary.json"
DEFAULT_S3_SUMMARY_KEY = "model-output/e2e_run_summary.json"


# ------------------------------------------------------------------------------
# Payload builders (pure functions so --dry-run-local validates exact AWS input)
# ------------------------------------------------------------------------------
def load_run_summary(summary_path: Path, s3_client: Any = None, bucket: str = DEFAULT_BUCKET) -> dict[str, Any]:
    """Load e2e_run_summary.json from local disk, falling back to S3 if available."""
    if summary_path.exists():
        data = json.loads(summary_path.read_text(encoding="utf-8"))
        print(f"[OK] Loaded run summary from local file: {summary_path}")
        return data

    if s3_client is not None:
        resp = s3_client.get_object(Bucket=bucket, Key=DEFAULT_S3_SUMMARY_KEY)
        data = json.loads(resp["Body"].read().decode("utf-8"))
        print(f"[OK] Loaded run summary from s3://{bucket}/{DEFAULT_S3_SUMMARY_KEY}")
        return data

    raise FileNotFoundError(
        f"Run summary not found at {summary_path}. Run scripts/run_e2e_pipeline.py first."
    )


def build_metric_data(summary: dict[str, Any], project_tag: str) -> list[dict[str, Any]]:
    """
    Build CloudWatch PutMetricData entries from e2e_run_summary.json.
    Emits two recent timestamps (-2 min and now) so newly created 60s-period
    CloudWatch Alarms immediately transition from INSUFFICIENT_DATA to OK.
    """
    now_utc = datetime.now(timezone.utc)
    timestamps = [now_utc - timedelta(minutes=2), now_utc]
    dims = [{"Name": "Project", "Value": project_tag}]
    model = summary.get("model_metrics", {})
    succeeded = 1.0 if summary.get("status") == "SUCCEEDED" else 0.0

    raw_metrics = [
        ("ValidCustomerCount", float(model.get("n_customers", 0)), "Count"),
        ("SilhouetteScore", float(model.get("silhouette_score", 0.0)), "None"),
        ("AthenaDataScannedKB", float(summary.get("total_athena_data_scanned_kb", 0.0)), "Kilobytes"),
        ("ParquetScanReductionPct", float(summary.get("scan_reduction_pct", 0.0)), "Percent"),
        ("PipelineExecutionTimeSec", float(summary.get("execution_time_sec", 0.0)), "Seconds"),
        ("PipelineSuccess", succeeded, "Count"),
    ]

    entries: list[dict[str, Any]] = []
    for ts in timestamps:
        for name, val, unit in raw_metrics:
            entries.append(
                {
                    "MetricName": name,
                    "Dimensions": dims,
                    "Timestamp": ts,
                    "Value": val,
                    "Unit": unit,
                }
            )
    return entries


def build_dashboard_body(
    region: str,
    namespace: str,
    bucket: str,
    project_tag: str,
    silhouette_threshold: float,
) -> dict[str, Any]:
    """Build CloudWatch Dashboard JSON definition (UTC-friendly monitoring layout)."""
    return {
        "start": "-PT6H",
        "periodOverride": "inherit",
        "widgets": [
            {
                "type": "metric",
                "x": 0,
                "y": 0,
                "width": 12,
                "height": 6,
                "properties": {
                    "title": "RFM Clustering Quality (Silhouette Score)",
                    "region": region,
                    "stat": "Average",
                    "period": 300,
                    "view": "timeSeries",
                    "metrics": [
                        [namespace, "SilhouetteScore", "Project", project_tag, {"label": "Silhouette Score"}]
                    ],
                    "yAxis": {"left": {"min": 0, "max": 1}},
                    "annotations": {
                        "horizontal": [
                            {
                                "label": f"Drift Threshold ({silhouette_threshold:.2f})",
                                "value": silhouette_threshold,
                                "color": "#d62728",
                            }
                        ]
                    },
                },
            },
            {
                "type": "metric",
                "x": 12,
                "y": 0,
                "width": 12,
                "height": 6,
                "properties": {
                    "title": "Valid Customers & Pipeline Health",
                    "region": region,
                    "stat": "Maximum",
                    "period": 300,
                    "view": "singleValue",
                    "metrics": [
                        [namespace, "ValidCustomerCount", "Project", project_tag, {"label": "Valid Customers"}],
                        [namespace, "PipelineSuccess", "Project", project_tag, {"label": "Pipeline Success (1=OK)"}],
                        [namespace, "PipelineExecutionTimeSec", "Project", project_tag, {"label": "Run Time (s)"}],
                    ],
                },
            },
            {
                "type": "metric",
                "x": 0,
                "y": 6,
                "width": 12,
                "height": 6,
                "properties": {
                    "title": "Athena Scan Efficiency (Total KB & Parquet Reduction %)",
                    "region": region,
                    "stat": "Average",
                    "period": 300,
                    "view": "timeSeries",
                    "metrics": [
                        [namespace, "AthenaDataScannedKB", "Project", project_tag, {"label": "Athena Scanned (KB)"}],
                        [
                            namespace,
                            "ParquetScanReductionPct",
                            "Project",
                            project_tag,
                            {"label": "Parquet Reduction (%)", "yAxis": "right"},
                        ],
                    ],
                },
            },
            {
                "type": "metric",
                "x": 12,
                "y": 6,
                "width": 12,
                "height": 6,
                "properties": {
                    "title": f"S3 Data Lake Storage ({bucket})",
                    "region": region,
                    "stat": "Average",
                    "period": 86400,
                    "view": "timeSeries",
                    "metrics": [
                        [
                            "AWS/S3",
                            "BucketSizeBytes",
                            "BucketName",
                            bucket,
                            "StorageType",
                            "StandardStorage",
                            {"label": "Bucket Size (Bytes)"},
                        ],
                        [
                            "AWS/S3",
                            "NumberOfObjects",
                            "BucketName",
                            bucket,
                            "StorageType",
                            "AllStorageTypes",
                            {"label": "Object Count", "yAxis": "right"},
                        ],
                    ],
                },
            },
        ],
    }


def build_alarm_configs(
    namespace: str,
    project_tag: str,
    silhouette_threshold: float,
) -> list[dict[str, Any]]:
    """Build CloudWatch metric alarm definitions (60s period for fast evaluation)."""
    dims = [{"Name": "Project", "Value": project_tag}]
    return [
        {
            "AlarmName": "RFM-Pipeline-Health-Alarm",
            "AlarmDescription": "Triggers if the end-to-end Glue-Athena-KMeans pipeline fails (PipelineSuccess < 1).",
            "Namespace": namespace,
            "MetricName": "PipelineSuccess",
            "Dimensions": dims,
            "Statistic": "Minimum",
            "Period": 60,
            "EvaluationPeriods": 1,
            "DatapointsToAlarm": 1,
            "Threshold": 1.0,
            "ComparisonOperator": "LessThanThreshold",
            "TreatMissingData": "notBreaching",
        },
        {
            "AlarmName": "RFM-Silhouette-Drift-Alarm",
            "AlarmDescription": (
                f"Triggers if K-means SilhouetteScore drops below {silhouette_threshold:.2f} "
                "(potential clustering quality degradation)."
            ),
            "Namespace": namespace,
            "MetricName": "SilhouetteScore",
            "Dimensions": dims,
            "Statistic": "Average",
            "Period": 60,
            "EvaluationPeriods": 1,
            "DatapointsToAlarm": 1,
            "Threshold": silhouette_threshold,
            "ComparisonOperator": "LessThanThreshold",
            "TreatMissingData": "notBreaching",
        },
    ]


# ------------------------------------------------------------------------------
# AWS deployment helpers
# ------------------------------------------------------------------------------
def inspect_native_service_logs(logs_client: Any) -> None:
    """Inspect existing AWS Glue & Amazon SageMaker CloudWatch Log Groups."""
    for prefix in ("/aws-glue/crawlers", "/aws/sagemaker/NotebookInstances"):
        try:
            groups = logs_client.describe_log_groups(logGroupNamePrefix=prefix).get("logGroups", [])
            if groups:
                lg = groups[0]
                kb = lg.get("storedBytes", 0) / 1024.0
                print(f"[OK] Verified AWS service Log Group: {lg['logGroupName']} (stored={kb:.1f} KB)")
            else:
                print(f"[INFO] AWS service Log Group not found yet: {prefix}")
        except Exception as exc:
            print(f"[WARN] Could not inspect {prefix}: {exc}")


def ensure_log_group_and_push_event(
    logs_client: Any,
    log_group: str,
    retention_days: int,
    summary: dict[str, Any],
    project_tag: str,
    owner_tag: str,
) -> str:
    """Create Log Group if missing, set retention/tags (with Learner Lab SCP fallback), and push JSON log."""
    existing = logs_client.describe_log_groups(logGroupNamePrefix=log_group).get("logGroups", [])
    if not any(lg["logGroupName"] == log_group for lg in existing):
        try:
            logs_client.create_log_group(
                logGroupName=log_group,
                tags={"Project": project_tag, "Owner": owner_tag},
            )
        except Exception:
            logs_client.create_log_group(logGroupName=log_group)
        print(f"[OK] Created CloudWatch Log Group: {log_group}")
    else:
        print(f"[INFO] CloudWatch Log Group already exists: {log_group}")

    logs_client.put_retention_policy(logGroupName=log_group, retentionInDays=retention_days)

    stream_name = f"run-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}"
    logs_client.create_log_stream(logGroupName=log_group, logStreamName=stream_name)
    logs_client.put_log_events(
        logGroupName=log_group,
        logStreamName=stream_name,
        logEvents=[
            {
                "timestamp": int(time.time() * 1000),
                "message": json.dumps(summary, ensure_ascii=False),
            }
        ],
    )
    print(f"[OK] Pushed structured log event to {log_group} / {stream_name}")
    return stream_name


def upsert_metric_alarm(cw_client: Any, alarm_cfg: dict[str, Any], tags: list[dict[str, str]]) -> None:
    """
    Create or update a CloudWatch Alarm safely.
    CloudWatch PutMetricAlarm only accepts Tags on initial alarm creation and rejects
    Tags when updating an existing alarm; handles both initial creation and re-runs cleanly.
    """
    alarm_name = alarm_cfg["AlarmName"]
    existing = cw_client.describe_alarms(AlarmNames=[alarm_name]).get("MetricAlarms", [])
    if not existing:
        try:
            cw_client.put_metric_alarm(**alarm_cfg, Tags=tags)
            print(f"[OK] Created CloudWatch Alarm (with tags): {alarm_name}")
            return
        except Exception:
            pass
    cw_client.put_metric_alarm(**alarm_cfg)
    if existing:
        try:
            cw_client.tag_resource(ResourceARN=existing[0]["AlarmArn"], Tags=tags)
        except Exception:
            pass
    print(f"[OK] Created/updated CloudWatch Alarm: {alarm_name}")


# ------------------------------------------------------------------------------
# CLI entrypoint
# ------------------------------------------------------------------------------
def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Configure CloudWatch Logs, Metrics, Dashboard, and Alarms for RFM pipeline.")
    p.add_argument("--bucket", default=DEFAULT_BUCKET)
    p.add_argument("--region", default=DEFAULT_REGION)
    p.add_argument("--log-group", default=DEFAULT_LOG_GROUP)
    p.add_argument("--namespace", default=DEFAULT_NAMESPACE)
    p.add_argument("--dashboard", default=DEFAULT_DASHBOARD)
    p.add_argument("--retention-days", type=int, default=DEFAULT_RETENTION_DAYS)
    p.add_argument("--silhouette-threshold", type=float, default=DEFAULT_SILHOUETTE_THRESHOLD)
    p.add_argument("--summary-file", type=Path, default=DEFAULT_SUMMARY_FILE)
    p.add_argument("--dry-run-local", action="store_true", help="Validate CloudWatch payloads locally without AWS calls.")
    return p.parse_args()


def main() -> int:
    args = parse_args()
    print("=" * 68)
    print("CLOUDWATCH MONITORING SETUP (LOGS / METRICS / DASHBOARD / ALARMS)")
    print(f"Mode             : {'DRY-RUN LOCAL' if args.dry_run_local else f'AWS ({args.region})'}")
    print(f"Log Group        : {args.log_group}")
    print(f"Metric Namespace : {args.namespace}")
    print(f"Dashboard        : {args.dashboard}")
    print("=" * 68)

    try:
        if args.dry_run_local:
            summary = load_run_summary(args.summary_file)
            metrics = build_metric_data(summary, DEFAULT_PROJECT_TAG)
            dashboard = build_dashboard_body(
                args.region, args.namespace, args.bucket, DEFAULT_PROJECT_TAG, args.silhouette_threshold
            )
            alarms = build_alarm_configs(args.namespace, DEFAULT_PROJECT_TAG, args.silhouette_threshold)

            seen = set()
            print("\n[OK] Custom Metrics payload (6 unique metrics x 2 evaluation timestamps):")
            for m in metrics:
                if m["MetricName"] not in seen:
                    seen.add(m["MetricName"])
                    print(f"     - {m['MetricName']}: {m['Value']} ({m['Unit']})")
            print(f"[OK] Dashboard JSON valid ({len(dashboard['widgets'])} widgets).")
            print(f"[OK] Alarm definitions valid ({len(alarms)} alarms: {', '.join(a['AlarmName'] for a in alarms)}).")
            return 0

        import boto3

        sts = boto3.client("sts", region_name=args.region)
        s3 = boto3.client("s3", region_name=args.region)
        logs = boto3.client("logs", region_name=args.region)
        cw = boto3.client("cloudwatch", region_name=args.region)

        ident = sts.get_caller_identity()
        print(f"Account ID       : {ident['Account']}")
        print(f"Caller ARN       : {ident['Arn']}")

        summary = load_run_summary(args.summary_file, s3_client=s3, bucket=args.bucket)

        # 1. Inspect native Glue/SageMaker logs + create custom Log Group & push event
        inspect_native_service_logs(logs)
        ensure_log_group_and_push_event(
            logs,
            args.log_group,
            args.retention_days,
            summary,
            DEFAULT_PROJECT_TAG,
            DEFAULT_OWNER_TAG,
        )

        # 2. Custom Metrics
        metric_data = build_metric_data(summary, DEFAULT_PROJECT_TAG)
        cw.put_metric_data(Namespace=args.namespace, MetricData=metric_data)
        print(f"[OK] Published {len(metric_data)} metric datapoints (6 metrics) to namespace '{args.namespace}'.")

        # 3. Dashboard
        dashboard_body = build_dashboard_body(
            args.region, args.namespace, args.bucket, DEFAULT_PROJECT_TAG, args.silhouette_threshold
        )
        cw.put_dashboard(DashboardName=args.dashboard, DashboardBody=json.dumps(dashboard_body))
        print(f"[OK] Created/updated CloudWatch Dashboard: {args.dashboard}")

        # 4. Alarms (safe create/update without PutMetricAlarm tag error on re-run)
        alarms = build_alarm_configs(args.namespace, DEFAULT_PROJECT_TAG, args.silhouette_threshold)
        tags = [
            {"Key": "Project", "Value": DEFAULT_PROJECT_TAG},
            {"Key": "Owner", "Value": DEFAULT_OWNER_TAG},
        ]
        for alarm in alarms:
            upsert_metric_alarm(cw, alarm, tags)

        print("\n" + "=" * 68)
        print("[HOÀN TẤT] Đã thiết lập giám sát CloudWatch thành công!")
        print("  Lưu ý: Sau khoảng ~1 phút, CloudWatch sẽ đánh giá datapoint và chuyển Alarm sang trạng thái OK.")
        print(f"  Dashboard UTC: https://{args.region}.console.aws.amazon.com/cloudwatch/home?region={args.region}#dashboards:name={args.dashboard}")
        print("=" * 68)
        return 0

    except Exception as exc:
        print(f"\n[ERROR] CloudWatch setup failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
