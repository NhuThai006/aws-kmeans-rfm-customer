# Báo cáo Tiến độ & Weekly Worklog — Tuần 1

## 1. Thông tin chung
- **Đề tài:** Customer Clustering (RFM + K-means) and a Segmentation Dashboard (Nhóm: AI/ML)
- **Môn học:** Cloud Computing đợt 2 — HK1 2026-2027
- **Giảng viên hướng dẫn (GVHD):** Huỳnh Xuân Phụng
- **Sinh viên thực hiện (nhóm 1 người):** Thái Ngọc Tâm Như — MSSV: `24110117`
- **Repository GitHub:** https://github.com/NhuThai006/aws-kmeans-rfm-customer.git
- **Môi trường triển khai:** AWS Academy Learner Lab (Region: `us-east-1`, Account ID: `919644888987`)

---

## 2. Mục tiêu Tuần 1 & Kết quả đạt được

Theo kế hoạch 4 tuần của Phase 1 (*study the services, design the architecture, draw the diagram, set up the foundation (VPC/IAM LabRole/S3...), and apply tags*), các hạng mục đã hoàn thành trong Tuần 1:

### 2.1. Nghiên cứu dịch vụ AWS & Thiết kế kiến trúc
- Nghiên cứu 4 dịch vụ cốt lõi: **Amazon S3**, **AWS Glue** (Crawler & Data Catalog), **Amazon Athena**, **Amazon SageMaker** (K-means & Silhouette Evaluation) cùng các dịch vụ hỗ trợ **VPC**, **IAM (`LabRole`)**, **CloudWatch**.
- Thiết kế và xuất bản sơ đồ kiến trúc luồng dữ liệu 8 bước + bảo mật/giám sát tại:
  - Tài liệu & mã nguồn Mermaid: https://github.com/NhuThai006/aws-kmeans-rfm-customer/blob/main/docs/architecture/architecture.md
  - Ảnh sơ đồ kiến trúc (PNG): https://github.com/NhuThai006/aws-kmeans-rfm-customer/blob/main/docs/architecture/aws_architecture_phase1.png
  - Commit sơ đồ kiến trúc: https://github.com/NhuThai006/aws-kmeans-rfm-customer/commit/e2ca736

### 2.2. Lựa chọn & Kiểm tra sơ bộ Dataset
- **Nguồn dữ liệu:** UCI Online Retail Dataset (`carrie1/ecommerce-data` trên Kaggle), lưu local tại `data/raw/online_retail_raw.csv` (đã loại trừ khỏi Git bằng `.gitignore`).
- **Kết quả kiểm tra nhanh:**
  - Số dòng: **541,909** | Số cột: **8** | Bảng mã: `ISO-8859-1` | Dung lượng: **43.5 MiB**.
  - Đầy đủ 5 cột phục vụ tính toán RFM: `CustomerID`, `InvoiceNo`, `InvoiceDate`, `Quantity`, `UnitPrice`.
  - Ghi nhận dữ liệu cần làm sạch ở Tuần 2 (Athena SQL): `CustomerID` có **135,080 giá trị null (24.93%)**, có đơn hàng hủy (`InvoiceNo` bắt đầu bằng `C`), và cần lọc `Quantity > 0`, `UnitPrice > 0`.

### 2.3. Thiết lập nền tảng hạ tầng AWS Learner Lab
Tuân thủ đầy đủ ràng buộc của AWS Learner Lab (chỉ dùng `us-east-1`, không tạo IAM User/Role mới, gắn đầy đủ 2 tag `Project` và `Owner`):

| Thành phần | Giá trị thực tế trên AWS Learner Lab | Trạng thái |
| :--- | :--- | :--- |
| **AWS Account ID** | `919644888987` | Đã xác minh (`sts get-caller-identity`) |
| **Region** | `us-east-1` | Đúng quy định (`us-east-1`/`us-west-2`) |
| **Default VPC** | `vpc-0f433b67d43a69fb2` (`172.31.0.0/16`, 6 subnets `us-east-1a`..`1f`) | Sẵn sàng cho SageMaker (Tuần 2) |
| **IAM Execution Role** | `LabRole` (`arn:aws:iam::919644888987:role/LabRole`) | Dùng sẵn, không tạo IAM User/Role mới |
| **S3 Data Lake Bucket** | `s3://rfm-clustering-hk1-2026-24110117` | Đã tạo qua `scripts/setup_s3.sh` |
| **Bucket Tags** | `Project=Customer-Clustering-RFM`, `Owner=THAINGOCTAMNHU` | Đã xác minh (`get-bucket-tagging`) |
| **S3 Prefixes & Raw Data** | `raw/online_retail_raw.csv` (43.5 MiB), `athena-results/`, `rfm-features/`, `model-output/` | Tổng 5 objects (43.5 MiB) |

- **Minh chứng CLI (có Account ID, Region, thời gian):** https://github.com/NhuThai006/aws-kmeans-rfm-customer/blob/main/docs/evidence/week1_cli_evidence.txt
- **Script tự động hóa S3:** https://github.com/NhuThai006/aws-kmeans-rfm-customer/blob/main/scripts/setup_s3.sh
- **Commit khởi tạo dự án & dataset:** https://github.com/NhuThai006/aws-kmeans-rfm-customer/commit/94d6161

---

## 3. Weekly Worklog — Tuần 1 (Yêu cầu ≥ 8 giờ/tuần/SV)

| Thành viên | MSSV | Vai trò | Hạng mục công việc thực hiện trong Tuần 1 | Số giờ |
| :--- | :--- | :--- | :--- | ---: |
| Thái Ngọc Tâm Như | `24110117` | Toàn bộ (Cloud Infra, Data & ML) | Nghiên cứu tài liệu AWS (S3, Glue, Athena, SageMaker, VPC, IAM LabRole) & ràng buộc AWS Learner Lab | 2.5 |
| Thái Ngọc Tâm Như | `24110117` | Toàn bộ (Cloud Infra, Data & ML) | Thiết kế kiến trúc Phase 1, vẽ sơ đồ kiến trúc (Mermaid + PNG) & tài liệu hóa luồng dữ liệu 8 bước | 2.0 |
| Thái Ngọc Tâm Như | `24110117` | Toàn bộ (Cloud Infra, Data & ML) | Khởi tạo cấu trúc repo GitHub, `.gitignore`, tải & kiểm tra sơ bộ dataset UCI Online Retail (541,909 dòng) | 1.5 |
| Thái Ngọc Tâm Như | `24110117` | Toàn bộ (Cloud Infra, Data & ML) | Cấu hình AWS CLI trên Learner Lab, chạy `scripts/setup_s3.sh`, gắn tags `Project`/`Owner`, upload CSV lên S3 & kiểm tra VPC/`LabRole` | 2.0 |
| Thái Ngọc Tâm Như | `24110117` | Toàn bộ (Cloud Infra, Data & ML) | Lưu minh chứng CLI/Console, tổng hợp báo cáo & Worklog Tuần 1, đẩy code lên GitHub | 1.0 |
| **Tổng cộng** | | | **Đạt yêu cầu ≥ 8 giờ/tuần** | **9.0 giờ** |

*(Sinh viên rà soát và điều chỉnh lại số giờ thực tế nếu cần trước khi nộp.)*

---

## 4. Khai báo sử dụng AI (AI-Assisted Disclosure)
Theo quy định của môn học, các phần có sử dụng trợ lý AI hỗ trợ và phần sinh viên tự thực hiện/kiểm chứng được ghi rõ như sau:
- **Phần có AI hỗ trợ:**
  - Gợi ý cấu trúc thư mục dự án, nội dung `.gitignore` và mẫu `README.md`.
  - Hỗ trợ viết script shell `scripts/setup_s3.sh` (AWS CLI tạo S3 bucket, gắn tags, tạo prefix và upload CSV) và script Python kiểm tra nhanh schema/null của dataset.
  - Hỗ trợ định dạng tài liệu Markdown (`architecture.md`, `week1_report_worklog.md`).
- **Phần sinh viên trực tiếp thực hiện, triển khai và nắm vững để giải thích vấn đáp:**
  - Trực tiếp khởi động phiên AWS Academy Learner Lab, lấy và cấu hình AWS CLI credentials, thực thi triển khai thực tế trên AWS Account `919644888987` (`us-east-1`).
  - Trực tiếp lựa chọn dataset, thiết kế sơ đồ kiến trúc Phase 1, kiểm tra từng kết quả trên AWS Console/CLI và quản lý mã nguồn trên GitHub.

---

## 5. Tổng hợp đường dẫn minh chứng trên GitHub
- **Repository chính:** https://github.com/NhuThai006/aws-kmeans-rfm-customer
- **Sơ đồ kiến trúc (PNG):** https://github.com/NhuThai006/aws-kmeans-rfm-customer/blob/main/docs/architecture/aws_architecture_phase1.png
- **Sơ đồ kiến trúc (Mermaid & mô tả luồng dữ liệu):** https://github.com/NhuThai006/aws-kmeans-rfm-customer/blob/main/docs/architecture/architecture.md
- **Minh chứng CLI nền tảng AWS (Account ID `919644888987`, Region `us-east-1`, thời gian, VPC, `LabRole`, S3 Tags & Objects):** https://github.com/NhuThai006/aws-kmeans-rfm-customer/blob/main/docs/evidence/week1_cli_evidence.txt
- **Thư mục chứa minh chứng (`docs/evidence/`):** https://github.com/NhuThai006/aws-kmeans-rfm-customer/tree/main/docs/evidence
- **Script thiết lập hạ tầng S3:** https://github.com/NhuThai006/aws-kmeans-rfm-customer/blob/main/scripts/setup_s3.sh
- **Commit khởi tạo cấu trúc & chọn dataset:** https://github.com/NhuThai006/aws-kmeans-rfm-customer/commit/94d6161
- **Commit thêm sơ đồ kiến trúc AWS:** https://github.com/NhuThai006/aws-kmeans-rfm-customer/commit/e2ca736

---

## 6. Kế hoạch Tuần 2
1. Tạo AWS Glue Database & Glue Crawler quét `s3://rfm-clustering-hk1-2026-24110117/raw/` bằng `LabRole`.
2. Viết và chạy truy vấn Amazon Athena (`sql/`) làm sạch dữ liệu, tính toán RFM (Recency, Frequency, Monetary) và xuất kết quả sang `s3://rfm-clustering-hk1-2026-24110117/rfm-features/`.
3. Triển khai Amazon SageMaker (`ml.t3.medium`, `LabRole`, gắn tags `Project`/`Owner`), huấn luyện K-means, đánh giá Silhouette Score, lưu kết quả vào `s3://rfm-clustering-hk1-2026-24110117/model-output/` và xây dựng Segmentation Dashboard.
