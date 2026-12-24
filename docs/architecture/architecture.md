# Customer Clustering (RFM + K-means) - AWS Architecture (Phase 1)

## Sơ đồ kiến trúc (PNG)

![AWS Cloud Architecture - Phase 1](./aws_architecture_phase1.png)

## Sơ đồ kiến trúc (Mermaid)

```mermaid
flowchart LR
    USER["Student / Analyst<br/>(Retail Dataset CSV)"]

    subgraph AWS["AWS Cloud (Learner Lab)"]
        direction TB
        subgraph REGION["Region: us-east-1 / us-west-2 (Tags: Project, Owner)"]
            direction TB

            subgraph MAIN["Core Data & ML Pipeline"]
                direction LR

                subgraph S3["Amazon S3 Data Lake"]
                    direction TB
                    RAW["/raw/"]
                    ATHENA_RES["/athena-results/"]
                    RFM_FEAT["/rfm-features/"]
                    MODEL_OUT["/model-output/"]
                end

                subgraph CATALOG["Catalog & Feature Engineering"]
                    direction TB
                    GLUE["AWS Glue<br/>(Crawler & Data Catalog)"]
                    ATHENA["Amazon Athena<br/>(SQL Compute RFM)"]
                end

                subgraph VPC["VPC: ML & Visualization"]
                    direction TB
                    SAGEMAKER["Amazon SageMaker<br/>(K-means & Silhouette)"]
                    DASHBOARD["Segmentation Dashboard<br/>(Notebook / Superset)"]
                end
            end

            subgraph SEC["Security, IaC & Monitoring (Week 3)"]
                direction LR
                IAM["AWS IAM<br/>(LabRole / LabInstanceProfile)"]
                S3SEC["S3 Security<br/>(Block Public, SSE-S3, TLS, Lifecycle)"]
                IAC["AWS CloudFormation<br/>(IaC Template + Athena WG)"]
                CW["Amazon CloudWatch<br/>(Logs, Metrics, Dashboard, Alarms)"]
            end
        end
    end

    %% Solid numbered data-flow arrows
    USER -->|"1. Upload CSV"| RAW
    RAW -->|"2. Crawl"| GLUE
    GLUE -->|"3. Metadata"| ATHENA
    RAW -->|"4. Query"| ATHENA
    ATHENA -->|"Query Logs"| ATHENA_RES
    ATHENA -->|"5. Export RFM"| RFM_FEAT
    RFM_FEAT -->|"6. Load RFM"| SAGEMAKER
    SAGEMAKER -->|"7. Save Output"| MODEL_OUT
    MODEL_OUT -->|"8. Visualize"| DASHBOARD

    %% Dashed security, IaC & monitoring arrows
    IAM -.->|"Execution Role"| GLUE
    IAM -.->|"Execution Role"| SAGEMAKER
    S3SEC -.->|"Enforce Policy"| S3
    IAC -.->|"Provision Stack"| S3
    IAC -.->|"Provision Stack"| ATHENA
    SAGEMAKER -.->|"Logs"| CW
    ATHENA -.->|"Metrics"| CW
    S3 -.->|"Storage Metrics"| CW
```

## Mô tả luồng xử lý dữ liệu

| Bước | Kết nối | Mô tả |
| :--- | :--- | :--- |
| **1. Upload CSV** | `Student / Analyst` → `S3 /raw/` | Tải tập dữ liệu gốc `online_retail_raw.csv` lên S3 Data Lake (`rfm-clustering-hk1-2026-24110117`). |
| **2. Crawl** | `S3 /raw/` → `AWS Glue` | AWS Glue Crawler quét cấu trúc file CSV và tạo metadata bảng trong Glue Data Catalog. |
| **3. Metadata** | `AWS Glue` → `Amazon Athena` | Cung cấp schema bảng cho Amazon Athena để truy vấn trực tiếp trên S3. |
| **4. Query** | `S3 /raw/` → `Amazon Athena` | Amazon Athena chạy truy vấn SQL làm sạch dữ liệu và tính toán chỉ số Recency, Frequency, Monetary (RFM). |
| **Query Logs** | `Amazon Athena` → `S3 /athena-results/` | Lưu trữ kết quả tạm thời và lịch sử thực thi truy vấn Athena (tự động xóa sau 7 ngày qua Lifecycle Rule). |
| **5. Export RFM** | `Amazon Athena` → `S3 /rfm-features/` | Xuất bảng đặc trưng RFM đã tổng hợp theo `CustomerID` ra thư mục `/rfm-features/` dạng Parquet nén SNAPPY. |
| **6. Load RFM** | `S3 /rfm-features/` → `Amazon SageMaker` | Đọc dữ liệu RFM vào SageMaker Notebook (hoặc script E2E `scripts/run_e2e_pipeline.py`) để chuẩn hóa, chọn `K=3` và huấn luyện K-means. |
| **7. Save Output** | `Amazon SageMaker` → `S3 /model-output/` | Lưu kết quả phân cụm khách hàng, tâm cụm và chỉ số đánh giá mô hình lên `/model-output/` (mã hóa SSE-S3). |
| **8. Visualize** | `S3 /model-output/` → `Segmentation Dashboard` | Trực quan hóa các phân khúc khách hàng qua Dashboard (Notebook / Apache Superset). |
| **Execution Role** *(nét đứt)* | `AWS IAM` → `AWS Glue`, `Amazon SageMaker` | Sử dụng sẵn `LabRole` / `LabInstanceProfile` của AWS Learner Lab để cấp quyền truy cập S3 (không tạo IAM User/Role mới). |
| **S3 Security** *(nét đứt)* | `S3 Security` → `Amazon S3` | Bật Block Public Access (4 cờ), SSE-S3 (`AES256`), Bucket Policy chặn HTTP (`aws:SecureTransport=false`) và Lifecycle 7 ngày qua `scripts/secure_s3.sh`. |
| **IaC** *(nét đứt)* | `CloudFormation` → `S3`, `Glue`, `Athena` | Đóng gói hạ tầng Phase 1 bằng `iac/cloudformation_rfm_pipeline.yaml` (hỗ trợ `integrate-existing` & `full-greenfield`, tái sử dụng `LabRole`). |
| **Monitoring** *(nét đứt)* | `S3`, `Athena`, `Pipeline` → `Amazon CloudWatch` | Thu thập Log Group `/aws/rfm-pipeline/e2e-execution`, Custom Metrics (`RFMClustering/Pipeline`), Dashboard `RFM-Clustering-Monitoring` và 2 Alarms qua `scripts/setup_cloudwatch.py`. |
