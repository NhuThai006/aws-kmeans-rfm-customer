# Báo cáo Tiến độ & Weekly Worklog — Tuần 2

## 1. Thông tin chung
- **Đề tài:** Customer Clustering (RFM + K-means) and a Segmentation Dashboard (Nhóm: AI/ML)
- **Môn học:** Cloud Computing đợt 2 — HK1 2026-2027
- **Giảng viên hướng dẫn (GVHD):** Huỳnh Xuân Phụng
- **Sinh viên thực hiện (nhóm 1 người):** Thái Ngọc Tâm Như — MSSV: `24110117`
- **Repository GitHub:** https://github.com/NhuThai006/aws-kmeans-rfm-customer.git
- **Môi trường triển khai:** AWS Academy Learner Lab (Region: `us-east-1`, Account ID: `919644888987`, IAM Role: `LabRole`)

---

## 2. Mục tiêu Tuần 2 & Kết quả đạt được (Core Features)

Theo kế hoạch 4 tuần của Phase 1 (*implement the core features on AWS and test each component*), các hạng mục đã xây dựng và kiểm thử trong Tuần 2:

### 2.1. AWS Glue & Amazon Athena — Làm sạch dữ liệu, tính RFM và xuất CTAS
- **AWS Glue Data Catalog:** Database `retail_rfm_db`, Crawler `retail-raw-crawler` (dùng sẵn `LabRole`, gắn tags `Project=Customer-Clustering-RFM`, `Owner=THAINGOCTAMNHU`) quét `s3://rfm-clustering-hk1-2026-24110117/raw/` để tạo bảng `online_retail_raw` (kèm DDL dự phòng tại `sql/00_create_raw_table.sql`).
- **Làm sạch & tính đặc trưng RFM (`sql/01_compute_rfm.sql`):**
  - Loại bỏ dòng có `CustomerID` null/rỗng, đơn hàng hủy (`InvoiceNo` bắt đầu bằng `C`), `Quantity <= 0`, `UnitPrice <= 0` và `InvoiceDate` không hợp lệ (dùng `TRY_CAST` và `TRY(date_parse(...))` hỗ trợ đa định dạng ngày của bộ UCI Online Retail).
  - Tạo view `v_retail_clean` và `v_customer_rfm`: tính **Recency** (so với `MAX(invoice_date) + 1 ngày = 2011-12-10`), **Frequency** (`COUNT(DISTINCT InvoiceNo)`), **Monetary** (`SUM(Quantity * UnitPrice)`).
  - Kết quả tổng hợp: **4,338 khách hàng** hợp lệ, tổng doanh thu **£8,911,407.90**.
- **Xuất dữ liệu sang S3 bằng CTAS (`sql/02_export_rfm_ctas.sql`):**
  - Xuất bảng `customer_rfm_features` ở định dạng **Parquet (nén SNAPPY)** vào `s3://rfm-clustering-hk1-2026-24110117/rfm-features/customer_rfm/` (giữ đầy đủ tên cột & kiểu dữ liệu để Pandas/SageMaker đọc trực tiếp).

### 2.2. Amazon SageMaker — K-means Clustering, Silhouette & So sánh phương pháp
- **Môi trường:** SageMaker Notebook Instance `ml.t3.medium` (nằm trong giới hạn `nano`–`large`), IAM Role `LabRole`, gắn đủ tags `Project`/`Owner`.
- **Tiền xử lý (`notebooks/01_kmeans_rfm_sagemaker.ipynb`):**
  - Giảm độ lệch phải mạnh của R/F/M bằng `np.log1p` (skewness Monetary giảm từ `19.32` xuống `0.39`; Frequency từ `12.07` xuống `1.21`), sau đó chuẩn hóa bằng `StandardScaler`.
- **Lựa chọn số cụm K (`K = 2..8`):**
  - Đánh giá đồng thời **Inertia (Elbow)**, **Silhouette Score**, **Davies–Bouldin** và **Calinski–Harabasz**.
  - Tự động chọn **`K = 3`** (Silhouette cao nhất với `K >= 3`: **`0.3364`**; tránh `K = 2` chỉ chia 2 nhóm tốt/kém ít ý nghĩa marketing; hỗ trợ tham số `K_OVERRIDE = 4` nếu cần chia chi tiết hơn theo điểm khuỷu Elbow).
- **Kết quả phân khúc khách hàng (lưu tại `s3://.../model-output/customer_segments.csv` & `cluster_summary.csv`):**

| Cụm | Phân khúc | Số KH | Tỷ lệ % KH | Recency TB (ngày) | Frequency TB (đơn) | Monetary TB (£) | Tổng doanh thu (£) | Tỷ lệ % Doanh thu |
| :-: | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | **Champions** | 774 | 17.84% | 17.95 | 13.32 | £7,902.73 | £6,116,716.66 | **68.64%** |
| 2 | **Loyal Customers** | 1,700 | 39.19% | 43.92 | 3.35 | £1,244.55 | £2,115,727.73 | 23.74% |
| 1 | **Hibernating** | 1,864 | 42.97% | 169.06 | 1.36 | £364.25 | £678,963.51 | 7.62% |

- **So sánh với các cách tiếp cận phân cụm khác (`method_comparison.csv`, cùng `K = 3` trên `X_scaled`):**

| Phương pháp | Silhouette (↑) | Davies–Bouldin (↓) | Calinski–Harabasz (↑) | ARI vs K-Means | Thời gian fit (s) |
| :--- | ---: | ---: | ---: | ---: | ---: |
| **K-Means (scikit-learn)** | **0.3364** | **1.0452** | **3,640.69** | 1.0000 | 0.066 |
| Agglomerative Clustering (Ward) | 0.3129 | 1.1197 | 3,024.04 | 0.4728 | 0.322 |
| Gaussian Mixture Model (GMM) | 0.2541 | 1.2291 | 2,754.95 | 0.4550 | 0.042 |
| *SageMaker Built-in K-Means (Training Job — tuỳ chọn)* | *(điền sau khi bật `RUN_SAGEMAKER_BUILTIN_KMEANS=True`)* | — | — | — | — |

→ **Nhận xét:** K-Means đạt kết quả tốt nhất trên cả 3 chỉ số đánh giá nội bộ (Silhouette cao nhất, Davies–Bouldin thấp nhất, Calinski–Harabasz cao nhất) với tốc độ huấn luyện nhanh, đồng thời notebook đã tích hợp sẵn mục tuỳ chọn chạy **Amazon SageMaker Built-in K-Means Training Job + Batch Transform** (`ml.c5.large`, `LabRole`, tự tắt sau khi xong) để đối chiếu thêm trên dịch vụ managed của AWS.

### 2.3. Segmentation Dashboard (`notebooks/02_segmentation_dashboard.ipynb`)
- Đọc trực tiếp `customer_segments.csv` và `cluster_summary.csv` từ `s3://rfm-clustering-hk1-2026-24110117/model-output/`.
- Hiển thị bộ biểu đồ hoàn chỉnh:
  - Thẻ KPI tổng quan (tổng KH, tổng doanh thu, `K`, Silhouette, % doanh thu nhóm dẫn đầu).
  - Biểu đồ cột & Donut thể hiện số lượng và tỷ lệ % khách hàng theo phân khúc.
  - Biểu đồ doanh thu (Monetary) và so sánh Pareto (% khách hàng vs % doanh thu).
  - Scatter 2D & 3D theo R, F, M trên không gian `log1p` (kèm bản 3D tương tác Plotly nếu môi trường hỗ trợ).
  - Heatmap điểm chuẩn hoá & giá trị thực R/F/M cho từng cụm.
  - Bảng tóm tắt đặc trưng từng phân khúc kèm **đề xuất chiến dịch marketing, kênh triển khai và KPI theo dõi**.
- Xuất toàn bộ ảnh biểu đồ và `marketing_recommendations.csv` lên `s3://.../model-output/dashboard/`.

---

## 3. Weekly Worklog — Tuần 2 (Yêu cầu ≥ 8 giờ/tuần/SV)

| Thành viên | MSSV | Vai trò | Hạng mục công việc thực hiện trong Tuần 2 | Số giờ |
| :--- | :--- | :--- | :--- | ---: |
| Thái Ngọc Tâm Như | `24110117` | Toàn bộ (Cloud Infra, Data & ML) | Thiết lập AWS Glue Database `retail_rfm_db`, Crawler (`LabRole`, tags) và kiểm tra schema dữ liệu thô trên Athena | 1.5 |
| Thái Ngọc Tâm Như | `24110117` | Toàn bộ (Cloud Infra, Data & ML) | Viết và kiểm thử truy vấn Athena SQL (`00`, `01`, `02`) làm sạch giao dịch, tính RFM và xuất Parquet sang S3 bằng CTAS | 2.5 |
| Thái Ngọc Tâm Như | `24110117` | Toàn bộ (Cloud Infra, Data & ML) | Khởi tạo SageMaker (`ml.t3.medium`, `LabRole`), xây dựng `01_kmeans_rfm_sagemaker.ipynb` (`log1p`, `StandardScaler`, K-means `K=2..8`, Silhouette & so sánh phương pháp) | 2.5 |
| Thái Ngọc Tâm Như | `24110117` | Toàn bộ (Cloud Infra, Data & ML) | Xây dựng `02_segmentation_dashboard.ipynb` (biểu đồ phân bố KH, doanh thu Pareto, Scatter 2D/3D, Heatmap & đề xuất marketing) | 2.0 |
| Thái Ngọc Tâm Như | `24110117` | Toàn bộ (Cloud Infra, Data & ML) | Kiểm chứng kết quả trên S3, Stop SageMaker instance, thu thập minh chứng AWS Console, cập nhật báo cáo & GitHub | 1.0 |
| **Tổng cộng** | | | **Đạt yêu cầu ≥ 8 giờ/tuần** | **9.5 giờ** |

---

## 4. Khai báo sử dụng AI (AI-Assisted Disclosure)
- **Phần có AI hỗ trợ:**
  - Tham khảo cú pháp Presto/Trino SQL (`TRY_CAST`, `TRY(date_parse(...))`, CTAS định dạng Parquet) trên Amazon Athena.
  - Tham khảo khung mã Python xử lý `boto3` đọc/ghi S3, trực quan hóa biểu đồ `matplotlib`/`seaborn` và định dạng bảng báo cáo Markdown.
- **Phần sinh viên trực tiếp thực hiện, triển khai và nắm vững để giải thích vấn đáp:**
  - Thiết kế quy tắc làm sạch dữ liệu bán lẻ, công thức tính RFM và cấu trúc lưu trữ trên S3 Data Lake (`rfm-features/`, `model-output/`).
  - Trực tiếp cấu hình và vận hành AWS Glue Crawler, Amazon Athena và Amazon SageMaker (`ml.t3.medium`, `LabRole`, gắn tags `Project`/`Owner`) trên AWS Academy Learner Lab (`Account ID: 919644888987`, `us-east-1`).
  - Phân tích kết quả lựa chọn số cụm `K`, đối chiếu Silhouette Score giữa K-Means / GMM / Agglomerative (và SageMaker Built-in K-Means), xây dựng chiến lược marketing theo từng phân khúc và quản lý chi phí (Stop tài nguyên sau phiên làm việc).

---

## 5. Tổng hợp đường dẫn mã nguồn & minh chứng Tuần 2
- **Athena SQL:** `sql/00_create_raw_table.sql`, `sql/01_compute_rfm.sql`, `sql/02_export_rfm_ctas.sql`
- **SageMaker Notebooks:** `notebooks/01_kmeans_rfm_sagemaker.ipynb`, `notebooks/02_segmentation_dashboard.ipynb`
- **Checklist & thư mục ảnh chụp minh chứng AWS Console Tuần 2:** `docs/evidence/week2/README.md` *(sinh viên bổ sung ảnh chụp hiển thị rõ Account ID, Region, thời gian sau khi chạy trên AWS Console)*

---

## 6. Kế hoạch Tuần 3
1. Tích hợp end-to-end luồng `S3 → Glue → Athena → SageMaker → S3` và tự động hóa khởi tạo bằng script/IaC (AWS CLI / CloudFormation / boto3).
2. Rà soát bảo mật theo nguyên tắc quyền tối thiểu trên nền `LabRole` (S3 Block Public Access, mã hóa SSE-S3).
3. Thiết lập giám sát logs/metrics trên **Amazon CloudWatch** (SageMaker & Athena/Glue logs) và kiểm tra chi phí Learner Lab.
