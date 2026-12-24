# Minh chứng AWS Console & CLI — Tuần 3

> **Lưu ý quan trọng trước khi chụp ảnh (từ góp ý GVHD Tuần 2):**
> 1. Đồng bộ lại giờ Windows (`Settings → Time & language → Date & time → Sync now`) để góc dưới màn hình đúng ngày/giờ thực tế trước hạn nộp.
> 2. Chuyển timezone hiển thị trên AWS Console (Athena, CloudWatch) sang **`UTC`** để thống nhất hoàn toàn với log AWS.
> 3. Mỗi ảnh Console cần thấy rõ **Account ID (`919644888987`)**, **Region (`us-east-1`)** và **thời gian**.

## Checklist minh chứng Tuần 3

- [ ] `week3_cli_evidence.txt` — Log terminal chạy `bash scripts/secure_s3.sh` (hiển thị đủ kết quả `get-public-access-block`, `get-bucket-encryption`, `get-bucket-policy`, `get-bucket-lifecycle-configuration`, `get-bucket-tagging`).
- [ ] `01a_s3_permissions_bpa_policy.png` — S3 Console tab **Permissions** của bucket `rfm-clustering-hk1-2026-24110117` (*Block all public access: On* + *Bucket policy* chặn HTTP).
- [ ] `01b_s3_properties_encryption_lifecycle.png` — S3 Console tab **Properties** (*Default encryption: SSE-S3 AES256*, *Tags*) và tab **Management** (*Lifecycle rule 7 days*).
- [ ] `02a_cloudformation_stack_complete.png` — CloudFormation Stack trạng thái **`CREATE_COMPLETE`** (Account ID, Region, thời gian UTC).
- [ ] `02b_cloudformation_resources_tags.png` — CloudFormation tab **Resources** (thấy `RfmAthenaWorkGroup` và 3 `NamedQueries`) & **Tags**.
- [ ] `03a_e2e_pipeline_terminal.png` — Terminal chạy `python scripts/run_e2e_pipeline.py` thành công 1 mạch (Glue → Athena CTAS → K-means `4,336` KH, `K=3`, Silhouette `~0.338` → Upload S3).
- [ ] `03b_athena_recent_queries_e2e.png` — Athena **Recent queries** hiển thị các truy vấn vừa chạy `Completed` bởi WorkGroup `rfm-analytics-wg`.
- [ ] `04a_cloudwatch_log_group_event.png` — CloudWatch Log Group `/aws/rfm-pipeline/e2e-execution` và nội dung structured JSON log event bên trong.
- [ ] `04b_cloudwatch_custom_metrics.png` — CloudWatch Metrics namespace `RFMClustering/Pipeline` hiển thị đủ 6 metrics.
- [ ] `04c_cloudwatch_dashboard.png` — CloudWatch Dashboard `RFM-Clustering-Monitoring` hiển thị đầy đủ 4 widgets (timezone góc phải: **`UTC`**).
- [ ] `04d_cloudwatch_alarms_ok.png` — CloudWatch Alarms `RFM-Pipeline-Health-Alarm` & `RFM-Silhouette-Drift-Alarm` ở trạng thái **`OK`**.
- [ ] `05_sagemaker_stopped_cost_control.png` — Xác nhận SageMaker Notebook Instance `rfm-kmeans-notebook` đang ở trạng thái **`Stopped`**.

## Lệnh chạy gợi ý trên AWS Learner Lab

```bash
# 1. Bảo mật S3 & xuất bằng chứng CLI
bash scripts/secure_s3.sh | tee docs/evidence/week3/week3_cli_evidence.txt

# 2. Kiểm tra & deploy CloudFormation Stack (tích hợp trên môi trường đã có Tuần 1-2)
aws cloudformation validate-template \
  --template-body file://iac/cloudformation_rfm_pipeline.yaml \
  --region us-east-1

aws cloudformation deploy \
  --stack-name rfm-clustering-week3 \
  --template-file iac/cloudformation_rfm_pipeline.yaml \
  --parameter-overrides DeploymentMode=integrate-existing \
  --tags Project=Customer-Clustering-RFM Owner=THAINGOCTAMNHU \
  --region us-east-1

# 3. Chạy End-to-End Pipeline
python scripts/run_e2e_pipeline.py

# 4. Thiết lập CloudWatch (Logs, Custom Metrics, Dashboard, Alarms)
python scripts/setup_cloudwatch.py
```
