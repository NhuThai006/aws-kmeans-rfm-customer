# Minh chứng triển khai Tuần 2 — AWS Learner Lab (Core Features)

Thư mục này lưu các ảnh chụp màn hình AWS Console / CLI cho Tuần 2 của đề tài **Customer Clustering (RFM + K-means) and a Segmentation Dashboard**.

> **Quy định bắt buộc đối với ảnh chụp minh chứng:**
> Mỗi ảnh chụp cần hiển thị rõ **AWS Account ID (`919644888987`)**, **Region (`us-east-1`)** ở góc phải trên AWS Console và **thời gian thực hiện** (đồng hồ hệ thống hoặc timestamp trong log/output).

## Danh sách ảnh minh chứng cần chụp (Checklist)

| STT | Tên file gợi ý | Nội dung cần hiển thị rõ trong ảnh | Trạng thái |
| :-: | :--- | :--- | :-: |
| 1 | `01_glue_crawler_completed.png` | AWS Glue Crawler `retail-raw-crawler` dùng IAM Role `LabRole`, trạng thái `Completed`, kèm tab Tags (`Project`, `Owner`). | [ ] |
| 2 | `02_glue_table_schema.png` | AWS Glue Data Catalog: database `retail_rfm_db` và schema 8 cột của bảng `online_retail_raw`. | [ ] |
| 3 | `03_athena_clean_rfm_stats.png` | Amazon Athena Query Editor: kết quả câu kiểm tra làm sạch `(3a)` và thống kê RFM `(3c)` (`4,338` khách hàng), query result location `s3://.../athena-results/`. | [ ] |
| 4 | `04_athena_ctas_s3_parquet.png` | Câu lệnh CTAS (`02_export_rfm_ctas.sql`) chạy `Succeeded` và S3 Console hiển thị file Parquet trong `rfm-features/customer_rfm/`. | [ ] |
| 5 | `05_sagemaker_instance_tags.png` | SageMaker Notebook Instance `rfm-kmeans-notebook` (`ml.t3.medium`, `LabRole`) cùng tab Tags (`Project=Customer-Clustering-RFM`, `Owner=THAINGOCTAMNHU`). | [ ] |
| 6 | `06_sagemaker_elbow_silhouette.png` | Output notebook `01_kmeans_rfm_sagemaker.ipynb` chạy trên SageMaker: cell STS identity, biểu đồ Elbow + Silhouette (`K=2..8`) và bảng so sánh các phương pháp phân cụm. | [ ] |
| 7 | `07_sagemaker_builtin_kmeans_job.png` | *(Tuỳ chọn — nếu bật `RUN_SAGEMAKER_BUILTIN_KMEANS=True`)* SageMaker Training Job & Batch Transform trạng thái `Completed` dùng `ml.c5.large` + `LabRole`. | [ ] |
| 8 | `08_sagemaker_dashboard_charts.png` | Output notebook `02_segmentation_dashboard.ipynb` trên SageMaker: KPI, biểu đồ số lượng & doanh thu theo phân khúc, Scatter 2D/3D RFM, bảng đề xuất marketing. | [ ] |
| 9 | `09_s3_model_output.png` | S3 Console liệt kê các file đã xuất trong `model-output/` (`customer_segments.csv`, `cluster_summary.csv`, `method_comparison.csv`, `dashboard/`). | [ ] |
| 10 | `10_sagemaker_stopped.png` | SageMaker Console xác nhận Notebook Instance đã chuyển về trạng thái **`Stopped`** sau khi hoàn tất phiên làm việc (tối ưu chi phí). | [ ] |

## Lưu ý khi bổ sung minh chứng
1. Chụp ảnh và đặt tên đúng theo bảng trên, lưu vào chính thư mục `docs/evidence/week2/`.
2. Đánh dấu `[x]` vào cột **Trạng thái** ở bảng trên và cập nhật đường dẫn ảnh tương ứng trong `docs/reports/week2_report_worklog.md`.
3. Commit & push ảnh minh chứng lên GitHub trước khi nộp báo cáo Tuần 2.
