# Báo cáo Tiến độ & Weekly Worklog — Tuần 2

## 1. Thông tin chung
- **Đề tài:** Customer Clustering (RFM + K-means) and a Segmentation Dashboard (Nhóm: AI/ML)
- **Môn học:** Cloud Computing đợt 2 — HK1 2026-2027
- **Giảng viên hướng dẫn (GVHD):** Huỳnh Xuân Phụng
- **Sinh viên thực hiện (nhóm 1 người):** Thái Ngọc Tâm Như — MSSV: `24110117`
- **Repository GitHub:** https://github.com/NhuThai006/aws-kmeans-rfm-customer.git
- **Nhánh phát triển Tuần 2:** https://github.com/NhuThai006/aws-kmeans-rfm-customer/tree/week-2
- **Môi trường triển khai:** AWS Academy Learner Lab (Region: `us-east-1`, Account ID: `919644888987`, IAM Role: `LabRole`)

---

## 2. Mục tiêu Tuần 2 & Kết quả đạt được

Theo kế hoạch 4 tuần của Phase 1 (*implement the core features on AWS and test each component*), toàn bộ các thành phần cốt lõi đã được triển khai và kiểm thử thực tế trên AWS Learner Lab:

### 2.1. AWS Glue Data Catalog & Crawler (Nhận diện schema dữ liệu thô)
- Tạo Glue Database **`retail_rfm_db`** trỏ tới `s3://rfm-clustering-hk1-2026-24110117/raw/`.
- Tạo và chạy Glue Crawler **`retail-raw-crawler`** sử dụng sẵn **`LabRole`** (không tạo IAM Role mới), gắn đầy đủ tags `Project=Customer-Clustering-RFM` và `Owner=THAINGOCTAMNHU`, với `Table name prefix = online_retail_`.
- Kết quả: tự động đăng ký bảng **`online_retail_raw`** (Classification: `CSV`) vào AWS Glue Data Catalog (có kèm DDL dự phòng tại `sql/00_create_raw_table.sql`).

### 2.2. Amazon Athena — Làm sạch dữ liệu, tính RFM & Xuất CTAS Parquet
- Cấu hình `Query result location` tại `s3://rfm-clustering-hk1-2026-24110117/athena-results/` (Athena engine v3).
- Thực thi truy vấn làm sạch & tính toán đặc trưng RFM (`sql/01_compute_rfm.sql`):
  - Tạo view **`v_retail_clean`**: loại bỏ `CustomerID` null/rỗng, đơn hủy (`InvoiceNo LIKE 'C%'`), `Quantity <= 0`, `UnitPrice <= 0`, parse cột `InvoiceDate` an toàn bằng `TRY(date_parse(...))`.
  - Tạo view **`v_customer_rfm`**: tính **Recency** (so với `MAX(invoice_date) + 1 ngày = 2011-12-10`), **Frequency** (`COUNT(DISTINCT InvoiceNo)`), và **Monetary** (`SUM(Quantity * UnitPrice)`).
  - Kết quả kiểm tra chất lượng dữ liệu: **4,336 khách hàng** hợp lệ, tổng doanh thu **£8,703,833.70**.
- Thực thi truy vấn CTAS (`sql/02_export_rfm_ctas.sql`):
  - Xuất bảng **`customer_rfm_features`** định dạng **Parquet (nén SNAPPY)** vào `s3://rfm-clustering-hk1-2026-24110117/rfm-features/customer_rfm/` — giảm dung lượng quét từ `43.47 MB` (CSV gốc) xuống chỉ còn **`21.67 KB`** (Parquet).

### 2.3. Amazon SageMaker — K-means Clustering, Silhouette & So sánh phương pháp
- Triển khai Notebook Instance **`rfm-kmeans-notebook`** (`ml.t3.medium`, nằm trong giới hạn `nano`–`large`), dùng sẵn **`LabRole`**, gắn tags `Project`/`Owner`.
- Chạy `notebooks/01_kmeans_rfm_sagemaker.ipynb` (kernel `conda_python3`):
  - Đọc trực tiếp file Parquet từ `s3://rfm-clustering-hk1-2026-24110117/rfm-features/`.
  - Giảm độ lệch phải mạnh bằng `np.log1p` (skewness Monetary giảm từ `19.32` xuống `0.39`; Frequency từ `12.07` xuống `1.21`) và chuẩn hóa bằng `StandardScaler`.
  - Chạy K-means với `K = 2..8`, tính **Inertia (Elbow)**, **Silhouette Score**, **Davies–Bouldin** và **Calinski–Harabasz**; tự động chọn **`K = 3`** (Silhouette cao nhất với `K >= 3`, tránh `K = 2` quá thô cho marketing).
  - Kết quả phân khúc khách hàng (lưu tại `s3://rfm-clustering-hk1-2026-24110117/model-output/customer_segments.csv` và `cluster_summary.csv`):

| Cụm | Phân khúc | Số KH | Tỷ lệ % KH | Recency TB (ngày) | Frequency TB (đơn) | Monetary TB (£) | Tổng doanh thu (£) | Tỷ lệ % Doanh thu |
| :-: | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | **Champions** | 757 | 17.46% | 17.68 | 13.49 | £7,747.99 | £5,865,231.75 | **67.39%** |
| 2 | **Loyal Customers** | 1,694 | 39.07% | 43.89 | 3.39 | £1,271.39 | £2,153,741.79 | 24.74% |
| 0 | **Hibernating** | 1,885 | 43.47% | 167.53 | 1.36 | £363.32 | £684,860.16 | 7.87% |

- **So sánh với các cách tiếp cận phân cụm khác** (chạy thực tế trên SageMaker, cùng `K = 3`, lưu tại `s3://.../model-output/method_comparison.csv`):

| Phương pháp | Silhouette Score (↑) | Davies–Bouldin Index (↓) | Nhận xét |
| :--- | ---: | ---: | :--- |
| **K-Means (scikit-learn)** | **0.338** | **1.043** | Tốt nhất trên cả 2 chỉ số, tốc độ nhanh, tâm cụm rõ ràng |
| Agglomerative Clustering (Ward) | 0.263 | 1.204 | Thấp hơn K-Means, tốn thời gian tính ma trận khoảng cách hơn |
| Gaussian Mixture Model (GMM) | 0.259 | 1.206 | Phân cụm mềm, biên cụm chồng lấn nhiều hơn trên RFM |
| *SageMaker Built-in K-Means (Training Job)* | *(mục tuỳ chọn `RUN_SAGEMAKER_BUILTIN_KMEANS`)* | — | Tích hợp sẵn mã nguồn chạy `ml.c5.large` + Batch Transform |

### 2.4. Segmentation Dashboard (`notebooks/02_segmentation_dashboard.ipynb`)
- Đọc trực tiếp `customer_segments.csv` và `cluster_summary.csv` từ `s3://rfm-clustering-hk1-2026-24110117/model-output/`.
- Xây dựng trọn bộ biểu đồ trực quan hóa:
  - Thẻ KPI tổng quan (4,336 KH, doanh thu £8,703,834, `K = 3`, Silhouette `0.338`, nhóm Champions chiếm 67.4% doanh thu).
  - Biểu đồ cột & Donut số lượng / tỷ lệ % khách hàng theo từng phân khúc.
  - Biểu đồ đóng góp doanh thu (Monetary) và so sánh Pareto (% KH vs % doanh thu).
  - Scatter 2D & 3D thể hiện các cụm khách hàng theo R, F, M (`log1p`) kèm bản 3D tương tác Plotly.
  - Heatmap đặc trưng R/F/M và bảng đề xuất chiến dịch marketing, kênh triển khai, KPI theo dõi cho từng phân khúc; lưu toàn bộ hình ảnh & CSV lên `s3://.../model-output/dashboard/`.

### 2.5. Tổng hợp tài nguyên AWS đã triển khai trong Tuần 2

| Thành phần AWS | Giá trị thực tế trên AWS Learner Lab | Trạng thái |
| :--- | :--- | :--- |
| **AWS Account ID / Region** | `919644888987` / `us-east-1` (`N. Virginia`) | Đúng quy định Learner Lab |
| **AWS Glue Database** | `retail_rfm_db` (`s3://rfm-clustering-hk1-2026-24110117/raw/`) | Đã tạo & xác minh |
| **AWS Glue Crawler** | `retail-raw-crawler` (`LabRole`, tags `Project`/`Owner`) | Chạy `Completed`, tạo bảng `online_retail_raw` |
| **Amazon Athena Views & CTAS** | `v_retail_clean`, `v_customer_rfm`, `customer_rfm_features` | Đã chạy `Completed`, xuất Parquet `21.67 KB` |
| **Amazon SageMaker Notebook** | `rfm-kmeans-notebook` (`ml.t3.medium`, `LabRole`, tags `Project`/`Owner`) | Đã chạy notebook `01` & `02`, **Stop** sau phiên |
| **S3 Outputs** | `rfm-features/customer_rfm/`, `model-output/`, `model-output/dashboard/` | Đã ghi đầy đủ kết quả & biểu đồ |

---

## 3. Weekly Worklog — Tuần 2 (Yêu cầu ≥ 8 giờ/tuần/SV)

| Thành viên | MSSV | Vai trò | Hạng mục công việc thực hiện trong Tuần 2 | Số giờ |
| :--- | :--- | :--- | :--- | ---: |
| Thái Ngọc Tâm Như | `24110117` | Toàn bộ (Cloud Infra, Data & ML) | Tạo Glue Database `retail_rfm_db`, cấu hình & chạy Glue Crawler `retail-raw-crawler` (`LabRole`, tags) và kiểm tra bảng `online_retail_raw` | 1.5 |
| Thái Ngọc Tâm Như | `24110117` | Toàn bộ (Cloud Infra, Data & ML) | Viết và chạy truy vấn Amazon Athena (`00`, `01`, `02`) làm sạch dữ liệu, tính RFM (4,336 KH) và xuất Parquet ra S3 bằng CTAS | 2.5 |
| Thái Ngọc Tâm Như | `24110117` | Toàn bộ (Cloud Infra, Data & ML) | Khởi tạo SageMaker Notebook Instance `ml.t3.medium` (`LabRole`, tags), triển khai & kiểm thử `01_kmeans_rfm_sagemaker.ipynb` (K-means `K=2..8`, Silhouette, so sánh GMM/Agglomerative) | 2.5 |
| Thái Ngọc Tâm Như | `24110117` | Toàn bộ (Cloud Infra, Data & ML) | Triển khai `02_segmentation_dashboard.ipynb` (KPI, phân bố KH, doanh thu Pareto, Scatter 2D/3D, Heatmap & đề xuất chiến dịch marketing) | 2.0 |
| Thái Ngọc Tâm Như | `24110117` | Toàn bộ (Cloud Infra, Data & ML) | Kiểm tra dữ liệu đầu ra trên S3, Stop SageMaker instance, thu thập minh chứng AWS Console, tổng hợp báo cáo & đẩy code lên GitHub (`week-2`) | 1.0 |
| **Tổng cộng** | | | **Đạt yêu cầu ≥ 8 giờ/tuần** | **9.5 giờ** |

---

## 4. Khai báo sử dụng AI (AI-Assisted Disclosure)
Theo quy định của môn học, trợ lý AI chỉ được sử dụng ở mức độ tham khảo, gợi ý cú pháp và rà soát trình bày. Toàn bộ quá trình triển khai, chạy thực tế trên AWS Learner Lab và kiểm chứng đều do sinh viên trực tiếp thực hiện:
- **Phần có AI hỗ trợ:**
  - Tham khảo cú pháp Presto/Trino SQL (`TRY_CAST`, `TRY(date_parse(...))`, CTAS xuất định dạng Parquet nén SNAPPY) cho các file trong `sql/`.
  - Tham khảo khung mã Python kết nối `boto3` đọc/ghi S3, vẽ biểu đồ trực quan (`matplotlib`/`seaborn`/`plotly`) và cấu trúc bảng đề xuất marketing trong `notebooks/`.
  - Hỗ trợ kiểm tra, rà soát cấu trúc và định dạng Markdown cho tài liệu `week2_report_worklog.md`, `README.md` và checklist minh chứng.
- **Phần sinh viên trực tiếp thực hiện, triển khai và nắm vững để giải thích vấn đáp:**
  - Thiết kế quy tắc làm sạch giao dịch bán lẻ (`CustomerID` null, đơn hủy `C%`, `Quantity <= 0`, `UnitPrice <= 0`) và công thức tính Recency, Frequency, Monetary.
  - Trực tiếp cấu hình và vận hành AWS Glue (`retail_rfm_db`, `retail-raw-crawler` dùng `LabRole`, gắn tags `Project`/`Owner`), Amazon Athena (chạy toàn bộ truy vấn & CTAS) và Amazon SageMaker (`ml.t3.medium`, cài thư viện trên `conda_python3`, chạy 2 notebook) trên AWS Account `919644888987` (`us-east-1`).
  - Phân tích lý do chọn `np.log1p` + `StandardScaler`, giải thích lựa chọn số cụm `K = 3` theo Silhouette Score (`0.338`) và ý nghĩa kinh doanh (so với `K = 2`), so sánh K-Means với GMM và Agglomerative, đồng thời giải thích chiến dịch marketing cho từng phân khúc.
  - Quản lý tài nguyên & chi phí (Stop SageMaker Notebook Instance sau khi hoàn tất), thu thập ảnh chụp minh chứng có Account ID, Region, thời gian và quản lý lịch sử commit trên nhánh `week-2`.

---

## 5. Tổng hợp đường dẫn mã nguồn & minh chứng Tuần 2 trên GitHub
- **Nhánh Tuần 2:** https://github.com/NhuThai006/aws-kmeans-rfm-customer/tree/week-2
- **Truy vấn Amazon Athena (`sql/`):**
  - `sql/00_create_raw_table.sql`: https://github.com/NhuThai006/aws-kmeans-rfm-customer/blob/week-2/sql/00_create_raw_table.sql
  - `sql/01_compute_rfm.sql`: https://github.com/NhuThai006/aws-kmeans-rfm-customer/blob/week-2/sql/01_compute_rfm.sql
  - `sql/02_export_rfm_ctas.sql`: https://github.com/NhuThai006/aws-kmeans-rfm-customer/blob/week-2/sql/02_export_rfm_ctas.sql
- **Notebooks Amazon SageMaker (`notebooks/`):**
  - `notebooks/01_kmeans_rfm_sagemaker.ipynb`: https://github.com/NhuThai006/aws-kmeans-rfm-customer/blob/week-2/notebooks/01_kmeans_rfm_sagemaker.ipynb
  - `notebooks/02_segmentation_dashboard.ipynb`: https://github.com/NhuThai006/aws-kmeans-rfm-customer/blob/week-2/notebooks/02_segmentation_dashboard.ipynb
- **Thư mục minh chứng Tuần 2 (`docs/evidence/week2/`):** https://github.com/NhuThai006/aws-kmeans-rfm-customer/tree/week-2/docs/evidence/week2
  - Glue Crawler (`LabRole`, Tags & `Completed`): `01a_glue_crawler_config_tags.png`, `01b_glue_crawler_completed.png`
  - Glue Table `online_retail_raw`: `02_glue_table_online_retail_raw.png`
  - Athena kiểm tra làm sạch & thống kê RFM: `03a_athena_clean_check.png`, `03b_athena_rfm_stats.png`
  - Athena CTAS Parquet & S3 path: `04a_athena_ctas_verify.png`, `04b_athena_ctas_s3_path.png`
  - SageMaker Notebook Instance (`InService`, `ml.t3.medium`, `LabRole`, Tags): `05a_sagemaker_instance_inservice.png`, `05b_sagemaker_instance_tags.png`
  - SageMaker Elbow/Silhouette (`K=2..8`) & so sánh phương pháp: `06_sagemaker_elbow_silhouette.png`, `07_sagemaker_method_comparison.png`
  - Segmentation Dashboard (số lượng KH, doanh thu Pareto, 3D RFM, bảng đề xuất marketing & log upload S3): `08a_dashboard_customers.jpg`, `08b_dashboard_revenue.jpg`, `08c_dashboard_3d_rfm.jpg`, `08d_dashboard_marketing_table.jpg`, `08e_dashboard_s3_upload_log.jpg`
  - S3 `model-output/` (8 objects/folders): `09_s3_model_output.jpg`
  - Dừng SageMaker Notebook Instance sau phiên làm việc: `10_sagemaker_stopped.jpg`
- **Các commit chính trong Tuần 2:**
  - Commit Core Features (SQL + K-means notebook): https://github.com/NhuThai006/aws-kmeans-rfm-customer/commit/6f59983
  - Commit Segmentation Dashboard: https://github.com/NhuThai006/aws-kmeans-rfm-customer/commit/3e6323e
  - Commit so sánh phương pháp & tài liệu Tuần 2: https://github.com/NhuThai006/aws-kmeans-rfm-customer/commit/c0f4c64

---

## 6. Kế hoạch Tuần 3
1. Tích hợp end-to-end luồng `S3 → Glue → Athena → SageMaker → S3` và tự động hóa triển khai bằng script/IaC (AWS CLI / boto3 / CloudFormation trong giới hạn `LabRole`).
2. Rà soát bảo mật cho Data Lake S3 (Block Public Access, mã hóa SSE-S3) và kiểm tra quyền thực thi của `LabRole`.
3. Thiết lập giám sát logs/metrics bằng **Amazon CloudWatch** (SageMaker & Glue/Athena) và theo dõi chi phí Learner Lab.
