# Customer Clustering (RFM + K-means) and a Segmentation Dashboard

- **Môn học:** Cloud Computing đợt 2 — HK1 2026-2027 (Nhóm đề tài: AI/ML)
- **Giảng viên hướng dẫn (GVHD):** Huỳnh Xuân Phụng
- **Sinh viên thực hiện:** Thái Ngọc Tâm Như — MSSV: `24110117`
- **Môi trường:** AWS Academy Learner Lab (Region: `us-east-1`, Account ID: `919644888987`)

## Mục tiêu dự án (Phase 1 — 4 tuần)
Phân cụm khách hàng từ dữ liệu giao dịch bán lẻ (UCI Online Retail) bằng mô hình **RFM (Recency, Frequency, Monetary)** kết hợp **K-means Clustering** và đánh giá **Silhouette Score** trên AWS, lưu trữ kết quả phân khúc trên Amazon S3 và trực quan hóa qua **Segmentation Dashboard** (Notebook Charts / Apache Superset) để hỗ trợ chiến lược marketing.

### Định hướng phát triển chuyên đề quy mô lớn (Smart CRM System)
- **Phase 1 (Khóa học 4 tuần):** Phiên bản chạy thực tế end-to-end trên AWS Learner Lab kèm báo cáo, minh chứng và video demo.
- **Phase 2:** Dự đoán giá trị vòng đời khách hàng (Customer Lifetime Value — CLV).
- **Phase 3:** Gợi ý chiến dịch marketing tự động theo từng phân khúc khách hàng.
- **Hướng nghiên cứu:** Phân cụm động theo thời gian (*Dynamic time-based clustering*).

## Kiến trúc & Dịch vụ AWS sử dụng
- Sơ đồ kiến trúc (Mermaid & mô tả): https://github.com/NhuThai006/aws-kmeans-rfm-customer/blob/main/docs/architecture/architecture.md
- Sơ đồ kiến trúc (PNG): https://github.com/NhuThai006/aws-kmeans-rfm-customer/blob/main/docs/architecture/aws_architecture_phase1.png

- **Amazon S3 (`rfm-clustering-hk1-2026-24110117`):** Data Lake lưu trữ `raw/`, `athena-results/`, `rfm-features/`, `model-output/` (gắn tags `Project=Customer-Clustering-RFM`, `Owner=THAINGOCTAMNHU`).
- **AWS Glue:** Crawler & Data Catalog tạo schema cho dữ liệu thô trên S3.
- **Amazon Athena:** Truy vấn SQL trực tiếp trên S3 để làm sạch dữ liệu và tính toán đặc trưng RFM.
- **Amazon SageMaker:** Huấn luyện K-means, đánh giá Silhouette Score và trực quan hóa Segmentation Dashboard (chạy trong Default VPC, cỡ instance `nano`–`large`).
- **AWS IAM & Amazon CloudWatch:** Sử dụng sẵn `LabRole` / `LabInstanceProfile` (không tạo IAM User/Role mới) và giám sát logs/metrics qua CloudWatch (Tuần 3).

## Cấu trúc thư mục
```text
├── data/
│   ├── raw/               # File CSV gốc tải từ Kaggle (ignored in Git)
│   └── processed/         # Dữ liệu mẫu sau khi xử lý/kiểm thử
├── docs/
│   ├── architecture/      # Sơ đồ kiến trúc AWS (Mermaid & PNG)
│   ├── evidence/          # Minh chứng AWS Console / CLI (Account ID, Region, thời gian)
│   └── reports/           # Báo cáo tiến độ & Weekly Worklog hàng tuần
├── iac/                   # Template AWS CloudFormation đóng gói hạ tầng Phase 1 (Tuần 3)
├── notebooks/             # Notebook SageMaker (K-means, Silhouette & Dashboard)
├── scripts/               # Script AWS CLI / boto3 thiết lập & tự động hóa hạ tầng
├── sql/                   # Truy vấn Amazon Athena làm sạch & tính toán RFM
├── .gitignore
└── README.md
```

## Tiến độ thực hiện & Minh chứng
- **Tuần 1:** Hoàn tất nghiên cứu dịch vụ, thiết kế kiến trúc, tải & kiểm tra dataset, thiết lập nền tảng AWS Learner Lab (S3, Tags, xác minh Default VPC & `LabRole`).
  - Báo cáo & Weekly Worklog Tuần 1: https://github.com/NhuThai006/aws-kmeans-rfm-customer/blob/main/docs/reports/week1_report_worklog.md
  - Minh chứng CLI nền tảng AWS: https://github.com/NhuThai006/aws-kmeans-rfm-customer/blob/main/docs/evidence/week1_cli_evidence.txt
  - Thư mục minh chứng (`docs/evidence/`): https://github.com/NhuThai006/aws-kmeans-rfm-customer/tree/main/docs/evidence
- **Tuần 2:** Triển khai các tính năng cốt lõi (Core Features) — Glue/Athena RFM SQL + CTAS, SageMaker K-means + Silhouette + so sánh phương pháp phân cụm (GMM, Agglomerative & tuỳ chọn SageMaker Built-in K-Means Training Job) và Segmentation Dashboard.
  - Truy vấn Athena SQL (`sql/`):
    - Khởi tạo database & DDL dự phòng: `sql/00_create_raw_table.sql`
    - Làm sạch dữ liệu & tính đặc trưng RFM: `sql/01_compute_rfm.sql`
    - Xuất bảng RFM dạng Parquet sang S3 bằng CTAS: `sql/02_export_rfm_ctas.sql`
  - Notebooks Amazon SageMaker (`notebooks/`):
    - Huấn luyện K-means, đánh giá Silhouette & so sánh phương pháp: `notebooks/01_kmeans_rfm_sagemaker.ipynb`
    - Segmentation Dashboard & đề xuất chiến dịch marketing: `notebooks/02_segmentation_dashboard.ipynb`
  - Báo cáo & Weekly Worklog Tuần 2: `docs/reports/week2_report_worklog.md`
  - Minh chứng Tuần 2 (Evidence Checklist & ảnh AWS Console): `docs/evidence/week2/README.md`
- **Tuần 3:** Bảo mật S3, CloudFormation IaC, tích hợp pipeline end-to-end & giám sát CloudWatch (nhánh `week-3`):
  - Bảo mật S3 (Block Public Access, SSE-S3, HTTPS Policy, Lifecycle 7 ngày): `scripts/secure_s3.sh` (tích hợp trong `scripts/setup_s3.sh`)
  - Hạ tầng IaC AWS CloudFormation (`integrate-existing` & `full-greenfield`, dùng `LabRole`): `iac/cloudformation_rfm_pipeline.yaml`
  - Tự động hóa end-to-end (Glue → Athena idempotent CTAS → K-means → S3): `scripts/run_e2e_pipeline.py`
  - Giám sát CloudWatch (Log Group, Custom Metrics, Dashboard, Alarms): `scripts/setup_cloudwatch.py`
  - Báo cáo & Weekly Worklog Tuần 3: `docs/reports/week3_report_worklog.md`
  - Checklist minh chứng Tuần 3: `docs/evidence/week3/README.md`

## Hướng dẫn khởi tạo S3 trên AWS Learner Lab
1. Khởi động AWS Learner Lab, copy AWS CLI credentials vào `~/.aws/credentials` và cấu hình `region = us-east-1` trong `~/.aws/config`.
2. Chạy script khởi tạo S3 và upload dữ liệu gốc:
   ```bash
   bash scripts/setup_s3.sh
   ```

## Khai báo sử dụng AI (AI-Assisted Disclosure)
Dự án có sử dụng công cụ AI để hỗ trợ tạo khung thư mục, viết script tự động hóa AWS CLI (`scripts/setup_s3.sh`), tham khảo cú pháp Athena SQL (`sql/`), khung mã trực quan hóa trong Jupyter Notebook (`notebooks/`) và định dạng tài liệu Markdown. Toàn bộ tài nguyên AWS đều được sinh viên trực tiếp triển khai, kiểm chứng trên AWS Learner Lab và nắm rõ để giải trình khi vấn đáp.
