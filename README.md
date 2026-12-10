# Customer Clustering (RFM + K-means) and a Segmentation Dashboard

Đồ án môn Điện toán đám mây (Cloud Computing) triển khai trên môi trường **AWS Learner Lab**.

## Mục tiêu dự án
Phân cụm khách hàng bán lẻ dựa trên mô hình **RFM (Recency, Frequency, Monetary)** kết hợp thuật toán **K-means Clustering** trên AWS, đồng thời xây dựng Dashboard trực quan hóa các phân khúc khách hàng.

## Kiến trúc & Công nghệ sử dụng
- **Amazon S3**: Lưu trữ dữ liệu thô (`raw/`), kết quả truy vấn Athena (`athena-results/`), đặc trưng RFM (`rfm-features/`) và kết quả mô hình (`model-output/`).
- **AWS Glue / Amazon Athena**: Truy vấn SQL trực tiếp trên S3 để làm sạch dữ liệu và tổng hợp các chỉ số R, F, M theo từng `CustomerID`.
- **Amazon SageMaker**: Huấn luyện mô hình phân cụm K-means và xây dựng Segmentation Dashboard.

## Cấu trúc thư mục
```text
├── data/
│   ├── raw/               # File CSV gốc tải từ Kaggle (ignored in Git)
│   └── processed/         # Dữ liệu mẫu sau khi xử lý/kiểm thử
├── docs/
│   ├── architecture/      # Sơ đồ kiến trúc hệ thống (Mermaid/PNG)
│   ├── evidence/          # Ảnh chụp minh chứng triển khai trên AWS Console/CLI
│   └── reports/           # Báo cáo tiến độ các tuần
├── notebooks/             # Notebook SageMaker (K-means & Dashboard)
├── scripts/               # Script AWS CLI / boto3 thiết lập hạ tầng
├── sql/                   # Truy vấn Amazon Athena tính toán chỉ số RFM
├── .gitignore
└── README.md
```

## Hướng dẫn khởi tạo S3 trên AWS Learner Lab
1. Mở AWS Learner Lab, lấy thông tin AWS CLI credentials (`aws_access_key_id`, `aws_secret_access_key`, `aws_session_token`) và cấu hình vào `~/.aws/credentials`.
2. Kiểm tra thông tin cấu hình đầu file `scripts/setup_s3.sh` (`BUCKET_NAME`, `REGION`, `OWNER`).
3. Chạy script khởi tạo S3 và tải dữ liệu gốc lên cloud:
   ```bash
   bash scripts/setup_s3.sh
   ```
