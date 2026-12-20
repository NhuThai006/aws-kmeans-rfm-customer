# Minh chứng triển khai Tuần 2 — AWS Learner Lab (Core Features)

Thư mục này lưu toàn bộ ảnh chụp màn hình AWS Console / SageMaker cho Tuần 2 của đề tài **Customer Clustering (RFM + K-means) and a Segmentation Dashboard**.

> **Quy định bắt buộc đối với ảnh chụp minh chứng:**
> Mỗi ảnh chụp hiển thị rõ **AWS Account ID (`919644888987`)**, **Region (`us-east-1`)** ở góc phải trên AWS Console và **thời gian thực hiện** (đồng hồ hệ thống hoặc timestamp trong log/output).

## Danh sách ảnh minh chứng Tuần 2 (10/10 hạng mục đã hoàn tất)

| STT | Tên file | Nội dung hiển thị trong ảnh | Trạng thái |
| :-: | :--- | :--- | :-: |
| 1 | `01a_glue_crawler_config_tags.png`, `01b_glue_crawler_completed.png` | AWS Glue Crawler `retail-raw-crawler` dùng IAM Role `LabRole`, S3 `raw/`, Tags (`Project`, `Owner`), trạng thái `Completed` (`1 table change`, `0.036 DPU hours`). | [x] |
| 2 | `02_glue_table_online_retail_raw.png` | AWS Glue Data Catalog: database `retail_rfm_db` và bảng `online_retail_raw` (`CSV`). | [x] |
| 3 | `03a_athena_clean_check.png`, `03b_athena_rfm_stats.png` | Amazon Athena Query Editor: kiểm tra làm sạch `raw_rows/clean_rows` và thống kê RFM (`Completed`, Athena v3). | [x] |
| 4 | `04a_athena_ctas_verify.png`, `04b_athena_ctas_s3_path.png` | Kiểm chứng bảng CTAS `customer_rfm_features` (`21.67 KB` Parquet) và truy vấn `$path` trên S3. | [x] |
| 5 | `05a_sagemaker_instance_inservice.png`, `05b_sagemaker_instance_tags.png` | SageMaker Notebook Instance `rfm-kmeans-notebook` (`InService`, `ml.t3.medium`, `5GB EBS`, `LabRole`) cùng mục Tags (`Project`, `Owner`). | [x] |
| 6 | `06_sagemaker_elbow_silhouette.png` | Output notebook `01_kmeans_rfm_sagemaker.ipynb` trên SageMaker: biểu đồ Elbow, Silhouette (`K = 2..8`, chọn `K = 3`, Silhouette = `0.338`) và Davies–Bouldin. | [x] |
| 7 | `07_sagemaker_method_comparison.png` | Biểu đồ so sánh 3 phương pháp phân cụm (K-Means, GMM, Agglomerative) và log ghi `method_comparison.csv` lên S3 `model-output/`. | [x] |
| 8 | `08a_dashboard_customers.jpg`, `08b_dashboard_revenue.jpg`, `08c_dashboard_3d_rfm.jpg`, `08d_dashboard_marketing_table.jpg`, `08e_dashboard_s3_upload_log.jpg` | Output notebook `02_segmentation_dashboard.ipynb` trên SageMaker: phân bố KH (`4,336` KH), doanh thu Pareto (`£8,703,834`), 3D RFM, bảng đề xuất marketing & log ghi 8 file lên S3 `model-output/dashboard/`. | [x] |
| 9 | `09_s3_model_output.jpg` | S3 Console liệt kê đủ 8 mục trong `s3://rfm-clustering-hk1-2026-24110117/model-output/` (`customer_segments.csv`, `cluster_summary.csv`, `method_comparison.csv`, `dashboard/`, `figures/`, `artifacts/`...). | [x] |
| 10 | `10_sagemaker_stopped.jpg` | SageMaker Console xác nhận đã thực hiện dừng (`Stopping` → `Stopped`) Notebook Instance `rfm-kmeans-notebook` sau phiên làm việc để tiết kiệm chi phí. | [x] |
