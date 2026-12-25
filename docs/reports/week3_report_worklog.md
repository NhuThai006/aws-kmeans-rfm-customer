# Báo cáo Tiến độ & Weekly Worklog — Tuần 3

## 1. Thông tin chung
- **Đề tài:** Customer Clustering (RFM + K-means) and a Segmentation Dashboard (Nhóm: AI/ML)
- **Môn học:** Cloud Computing đợt 2 — HK1 2026-2027
- **Giảng viên hướng dẫn (GVHD):** Huỳnh Xuân Phụng
- **Sinh viên thực hiện (nhóm 1 người):** Thái Ngọc Tâm Như — MSSV: `24110117`
- **Repository GitHub:** https://github.com/NhuThai006/aws-kmeans-rfm-customer.git
- **Nhánh phát triển Tuần 3:** https://github.com/NhuThai006/aws-kmeans-rfm-customer/tree/week-3
- **Môi trường triển khai:** AWS Academy Learner Lab (Region: `us-east-1`, Account ID: `919644888987`, IAM Role: `LabRole`)

---

## 2. Khắc phục góp ý Tuần 2 của GVHD
- Đã đưa đủ 18 ảnh minh chứng Tuần 2 vào `docs/evidence/week2/`, tick đủ checklist và đồng nhất số liệu `4,336 KH` giữa báo cáo và repo (commit `2842315` trên nhánh `week-2`).
- Đưa `docs/evidence/*.zip` vào `.gitignore` và tách nhánh `week-3` sạch đẹp.
- Đồng bộ giờ máy tính Windows và chuyển timezone AWS Console sang **`UTC`** thống nhất trước khi chụp toàn bộ minh chứng Tuần 3.

---

## 3. Mục tiêu Tuần 3 & Kết quả triển khai (Code & AWS)

Theo kế hoạch 4 tuần của Phase 1 (*integration, security, monitoring (CloudWatch), and automation/IaC*), Tuần 3 gồm 4 hạng mục chính chia thành 3 commit rõ ràng trên nhánh `week-3`:

### 3.1. Bảo mật S3 & Infrastructure as Code (Commit 1: `c9bec15`)
- **Bảo mật S3 Data Lake (`scripts/secure_s3.sh`, tích hợp vào `scripts/setup_s3.sh`):**
  - Bật **Block Public Access** cả 4 cờ (`BlockPublicAcls`, `IgnorePublicAcls`, `BlockPublicPolicy`, `RestrictPublicBuckets = true`).
  - Bật mã hóa mặc định **SSE-S3 (`AES256`)**.
  - Áp dụng **Bucket Policy** chặn truy cập HTTP không mã hóa (`aws:SecureTransport = false` → `Deny`).
  - Cấu hình **S3 Lifecycle Rule** tự động xóa file tạm trong `athena-results/` và hủy multipart upload dang dở sau **7 ngày**.
  - Xuất lệnh `get-*` kiểm chứng CLI ở cuối script.
- **AWS CloudFormation IaC (`iac/cloudformation_rfm_pipeline.yaml`):**
  - Hỗ trợ 2 chế độ triển khai qua tham số `DeploymentMode`:
    - `integrate-existing` *(mặc định Tuần 3)*: khởi tạo `RfmAthenaWorkGroup` (`rfm-analytics-wg`, SSE-S3, CloudWatch Metrics, giới hạn quét `100 MB`/query) và 3 `NamedQueries` (`v_retail_clean`, `v_customer_rfm`, CTAS Parquet) kết nối vào S3/Glue sẵn có từ Tuần 1–2.
    - `full-greenfield`: đóng gói trọn bộ 8 tài nguyên (S3 + Policy + Glue DB + Crawler + Athena WG + 3 Named Queries) để tái sử dụng cho Phase 2–3.
  - Tuân thủ Learner Lab: nhận `LabRoleArn` qua parameter (**0** resource `AWS::IAM::Role`/`User`), Rule ép Region `us-east-1`/`us-west-2`, gắn đầy đủ tag `Project`/`Owner`.

### 3.2. Tích hợp tự động hóa End-to-End Pipeline (Commit 2: `791a668`)
- **Script tích hợp (`scripts/run_e2e_pipeline.py`):**
  - Chạy xuyên suốt chỉ với 1 lệnh: xác minh `raw/online_retail_raw.csv` → chạy Glue Crawler `retail-raw-crawler` (hỗ trợ `--skip-crawler`) → thực thi SQL tạo View & CTAS Parquet trên Athena (**idempotent**: tự động `DROP TABLE` và dọn prefix `rfm-features/customer_rfm/` cũ) → đọc Parquet trực tiếp từ S3 (hỗ trợ cả file không đuôi) → kiểm tra chất lượng & trùng `customer_id` → huấn luyện `KMeans(K=3)` → upload kết quả SSE-S3 lên `s3://.../model-output/`.
  - **Đồng bộ 100% schema** với Notebook 01 & Notebook 02 Dashboard (`customer_segments.csv`: 16 cột, `cluster_summary.csv`: 19 cột) và xuất `e2e_run_summary.json` lưu thống kê `ctas_raw_scanned_mb`, `parquet_rfm_scanned_kb`, `scan_reduction_pct`.
  - Có cờ `--dry-run-local` để kiểm thử logic SQL/ML cục bộ trước khi chạy trên AWS.

### 3.3. Giám sát Amazon CloudWatch (Commit 3)
- **Script giám sát (`scripts/setup_cloudwatch.py`):**
  - Tạo CloudWatch Log Group `/aws/rfm-pipeline/e2e-execution` (retention `14 days`, gắn tags `Project`/`Owner`) và đẩy structured JSON log từ `e2e_run_summary.json`.
  - Đẩy 6 **Custom Metrics** vào namespace `RFMClustering/Pipeline`: `ValidCustomerCount`, `SilhouetteScore`, `AthenaDataScannedKB`, `ParquetScanReductionPct`, `PipelineExecutionTimeSec`, `PipelineSuccess`.
  - Tạo **CloudWatch Dashboard** `RFM-Clustering-Monitoring` hiển thị chất lượng phân cụm, sức khỏe pipeline, hiệu quả quét Parquet trên Athena và dung lượng S3 Data Lake (`AWS/S3`).
  - Tạo 2 **CloudWatch Alarms**: `RFM-Pipeline-Health-Alarm` (`PipelineSuccess < 1`) và `RFM-Silhouette-Drift-Alarm` (`SilhouetteScore < 0.30`).

---

## 4. Kết quả kiểm chứng thực tế trên AWS Learner Lab (`2026-12-25`)

| Hạng mục AWS | Giá trị / Trạng thái thực tế | Ghi chú minh chứng |
| :--- | :--- | :--- |
| **AWS Account ID / Region** | `919644888987` / `us-east-1` (timezone Console: `UTC`) | Xác nhận trên mọi ảnh Console & CLI |
| **S3 Security (`rfm-clustering-hk1-2026-24110117`)** | Block Public Access: `On` (4/4) · SSE-S3 `AES256` · Bucket Policy Deny HTTP (`aws:SecureTransport=false`) · Lifecycle 7d (`ExpireAthenaResultsAfter7Days`, `AbortIncompleteMultipartUploads7Days`) · Tags `Project`/`Owner` | `week3_cli_evidence.txt`, `01a_s3_permissions_bpa_policy.png`, `01b_s3_encryption_tags.png`, `01c_s3_lifecycle.png` |
| **CloudFormation Stack (`rfm-clustering-week3`)** | `UPDATE_COMPLETE` (`integrate-existing`, 4 resources: `RfmAthenaWorkGroup` + 3 `NamedQueries`). Đã chỉnh `EnforceWorkGroupConfiguration: false` để Athena CTAS ghi đúng prefix `rfm-features/customer_rfm/` thay vì bị ép vào `athena-results/`. | `02a_cloudformation_stack_complete.png`, `02b_cloudformation_resources_tags.png` |
| **E2E Pipeline (`run_e2e_pipeline.py`)** | `SUCCEEDED` trong **80.95s** (`2026-12-25T13:02:45Z`) · Glue Crawler `retail-raw-crawler`: `SUCCEEDED` (44.86s) · Athena CTAS: `86.94 MB` (`2,814 ms`) → Verify Parquet: **`30.98 KB`** (`602 ms`, giảm **`99.97%`** dung lượng quét) | `03a_e2e_pipeline_terminal.png`, `03b_athena_recent_queries_e2e.png` |
| **Kết quả K-means (S3 `model-output/`)** | **`4,336` KH hợp lệ** · Revenue **`£8,703,833.70`** · `K=3` · Silhouette **`0.3375`** · Davies-Bouldin **`1.0426`** · Calinski-Harabasz **`3,640.32`** · Inertia **`4,853.23`** | Đã upload `customer_segments.csv`, `cluster_summary.csv`, `e2e_run_summary.json` |
| **CloudWatch Logs / Metrics / Dashboard / Alarms** | Log Group `/aws/rfm-pipeline/e2e-execution` (stream `run-20261225-130449`) · **6/6** custom metrics (`RFMClustering/Pipeline`) · Dashboard `RFM-Clustering-Monitoring` (`1h`, `UTC`, 4 widgets) · 2 Alarms **`OK`** (`RFM-Pipeline-Health-Alarm`, `RFM-Silhouette-Drift-Alarm`) | `04a_cloudwatch_log_group_event.png`, `04b_cloudwatch_custom_metrics.png`, `04c_cloudwatch_dashboard.png`, `04d_cloudwatch_alarms_ok.png` |
| **Cost Control (SageMaker Notebook)** | `rfm-kmeans-notebook` (`ml.t3.medium`): **`Stopped`** | `05_sagemaker_stopped_cost_control.png` |

### Tóm tắt 3 phân khúc khách hàng (từ `e2e_run_summary.json`)

| Cluster | Phân khúc | Số KH | Tỷ lệ KH | Recency TB | Frequency TB | Monetary TB (£) | Tổng doanh thu (£) | Tỷ trọng DT |
| :---: | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | **Champions** | 757 | 17.46% | 17.68 | 13.49 | 7,747.99 | 5,865,231.75 | **67.39%** |
| 1 | **Loyal Customers** | 1,699 | 39.18% | 44.10 | 3.39 | 1,269.63 | 2,157,098.58 | 24.78% |
| 0 | **Hibernating** | 1,880 | 43.36% | 167.67 | 1.36 | 362.50 | 681,503.37 | 7.83% |
| **Tổng** | | **4,336** | **100.00%** | | | | **8,703,833.70** | **100.00%** |

---

## 5. Weekly Worklog — Tuần 3 (Yêu cầu ≥ 8 giờ/tuần/SV)

| Thành viên | MSSV | Vai trò | Hạng mục công việc thực hiện trong Tuần 3 | Số giờ |
| :--- | :--- | :--- | :--- | ---: |
| Thái Ngọc Tâm Như | `24110117` | Toàn bộ (Cloud Infra, Data & ML) | Hoàn thiện khắc phục Tuần 2, viết & kiểm chứng `scripts/secure_s3.sh` (Block Public Access, SSE-S3, TLS Policy, Lifecycle 7 ngày) | 2.0 |
| Thái Ngọc Tâm Như | `24110117` | Toàn bộ (Cloud Infra, Data & ML) | Thiết kế, deploy & xử lý lỗi `EnforceWorkGroupConfiguration` cho AWS CloudFormation template `iac/cloudformation_rfm_pipeline.yaml` (2 chế độ triển khai, tuân thủ `LabRole`) | 2.0 |
| Thái Ngọc Tâm Như | `24110117` | Toàn bộ (Cloud Infra, Data & ML) | Xây dựng & chạy thực tế `scripts/run_e2e_pipeline.py` tích hợp tự động Glue → Athena idempotent CTAS → K-means → S3 (`80.95s`, giảm `99.97%` scan) | 2.5 |
| Thái Ngọc Tâm Như | `24110117` | Toàn bộ (Cloud Infra, Data & ML) | Xây dựng & chạy `scripts/setup_cloudwatch.py` (Logs, 6 Custom Metrics, Dashboard, 2 Alarms `OK`) & chụp 12 ảnh minh chứng trên AWS Console (`UTC`) | 2.0 |
| Thái Ngọc Tâm Như | `24110117` | Toàn bộ (Cloud Infra, Data & ML) | Cập nhật sơ đồ kiến trúc, `README.md`, báo cáo `week3_report_worklog.md`, kiểm tra tắt tài nguyên (`Stopped`) & push nhánh `week-3` | 1.0 |
| **Tổng cộng** | | | **Đạt yêu cầu ≥ 8 giờ/tuần** | **9.5 giờ** |

---

## 6. Khai báo sử dụng AI (AI-Assisted Disclosure)
- **Phần có AI hỗ trợ:**
  - Tham khảo cú pháp AWS CLI (`put-public-access-block`, `put-bucket-encryption`, `put-bucket-policy`, `put-bucket-lifecycle-configuration`) và cấu trúc template YAML CloudFormation tuân thủ giới hạn Learner Lab.
  - Tham khảo khung mã Python (`boto3`) tự động hóa Glue/Athena/S3 (`scripts/run_e2e_pipeline.py`) và đẩy Log/Metrics/Dashboard/Alarms lên CloudWatch (`scripts/setup_cloudwatch.py`).
  - Hỗ trợ kiểm tra tính đồng nhất schema với Notebook 01/02 và định dạng tài liệu Markdown.
- **Phần sinh viên trực tiếp thực hiện, triển khai và nắm vững để giải thích vấn đáp:**
  - Trực tiếp cấu hình, thực thi toàn bộ script và deploy CloudFormation Stack trên AWS Learner Lab (`919644888987`, `us-east-1`).
  - Giải thích cơ chế Block Public Access, SSE-S3, Bucket Policy `aws:SecureTransport=false`, Lifecycle 7 ngày, idempotency khi chạy lại CTAS Parquet, và ngưỡng cảnh báo CloudWatch Alarms.
  - Đồng bộ thời gian máy/AWS Console (`UTC`), thu thập minh chứng và quản lý lịch sử commit trên nhánh `week-3`.

---

## 7. Tổng hợp đường dẫn mã nguồn & Commit Tuần 3 trên GitHub
- **Nhánh Tuần 3:** https://github.com/NhuThai006/aws-kmeans-rfm-customer/tree/week-3
- **Commit 1 (S3 Security & CloudFormation IaC):** `c9bec15`
  - `scripts/secure_s3.sh`: https://github.com/NhuThai006/aws-kmeans-rfm-customer/blob/week-3/scripts/secure_s3.sh
  - `scripts/setup_s3.sh`: https://github.com/NhuThai006/aws-kmeans-rfm-customer/blob/week-3/scripts/setup_s3.sh
  - `iac/cloudformation_rfm_pipeline.yaml`: https://github.com/NhuThai006/aws-kmeans-rfm-customer/blob/week-3/iac/cloudformation_rfm_pipeline.yaml
- **Commit 2 (End-to-End Pipeline Integration):** `791a668`
  - `scripts/run_e2e_pipeline.py`: https://github.com/NhuThai006/aws-kmeans-rfm-customer/blob/week-3/scripts/run_e2e_pipeline.py
- **Commit 3 (CloudWatch Monitoring & Docs):** `bf373a0`
  - `scripts/setup_cloudwatch.py`: https://github.com/NhuThai006/aws-kmeans-rfm-customer/blob/week-3/scripts/setup_cloudwatch.py
  - `docs/architecture/architecture.md`: https://github.com/NhuThai006/aws-kmeans-rfm-customer/blob/week-3/docs/architecture/architecture.md
  - `docs/evidence/week3/README.md`: https://github.com/NhuThai006/aws-kmeans-rfm-customer/blob/week-3/docs/evidence/week3/README.md
- **Commit 4 (AWS Execution, 12 Evidence Screenshots, CLI Log & Final Week 3 Report):** *(commit hiện tại trên nhánh `week-3`)*
  - `docs/evidence/week3/`: 12 ảnh Console/Terminal + `week3_cli_evidence.txt`
  - `docs/reports/week3_report_worklog.md`: cập nhật số liệu chạy thực tế AWS (`2026-12-25`)
  - `iac/cloudformation_rfm_pipeline.yaml`: chỉnh `EnforceWorkGroupConfiguration: false` hỗ trợ CTAS `external_location`
