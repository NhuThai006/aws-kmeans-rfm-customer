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

            subgraph SEC["Security & Monitoring"]
                direction LR
                IAM["AWS IAM<br/>(LabRole / LabInstanceProfile)"]
                CW["Amazon CloudWatch<br/>(Logs & Metrics - Week 3)"]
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

    %% Dashed security & monitoring arrows
    IAM -.->|"Execution Role"| GLUE
    IAM -.->|"Execution Role"| SAGEMAKER
    SAGEMAKER -.->|"Logs"| CW
```

## Mô tả luồng xử lý dữ liệu

| Bước | Kết nối | Mô tả |
| :--- | :--- | :--- |
| **1. Upload CSV** | `Student / Analyst` → `S3 /raw/` | Tải tập dữ liệu gốc `online_retail_raw.csv` lên S3 Data Lake (`rfm-clustering-hk1-2026-24110117`). |
| **2. Crawl** | `S3 /raw/` → `AWS Glue` | AWS Glue Crawler quét cấu trúc file CSV và tạo metadata bảng trong Glue Data Catalog. |
| **3. Metadata** | `AWS Glue` → `Amazon Athena` | Cung cấp schema bảng cho Amazon Athena để truy vấn trực tiếp trên S3. |
| **4. Query** | `S3 /raw/` → `Amazon Athena` | Amazon Athena chạy truy vấn SQL làm sạch dữ liệu và tính toán chỉ số Recency, Frequency, Monetary (RFM). |
| **Query Logs** | `Amazon Athena` → `S3 /athena-results/` | Lưu trữ kết quả tạm thời và lịch sử thực thi truy vấn Athena. |
| **5. Export RFM** | `Amazon Athena` → `S3 /rfm-features/` | Xuất bảng đặc trưng RFM đã tổng hợp theo `CustomerID` ra thư mục `/rfm-features/`. |
| **6. Load RFM** | `S3 /rfm-features/` → `Amazon SageMaker` | Đọc dữ liệu RFM vào SageMaker Notebook để chuẩn hóa, chọn số cụm tối ưu (Elbow / Silhouette) và huấn luyện K-means. |
| **7. Save Output** | `Amazon SageMaker` → `S3 /model-output/` | Lưu kết quả phân cụm khách hàng, tâm cụm và chỉ số đánh giá mô hình lên `/model-output/`. |
| **8. Visualize** | `S3 /model-output/` → `Segmentation Dashboard` | Trực quan hóa các phân khúc khách hàng qua Dashboard (Notebook / Apache Superset). |
| **Execution Role** *(nét đứt)* | `AWS IAM` → `AWS Glue`, `Amazon SageMaker` | Sử dụng sẵn `LabRole` / `LabInstanceProfile` của AWS Learner Lab để cấp quyền truy cập S3 (không tạo IAM User/Role mới). |
| **Logs** *(nét đứt)* | `Amazon SageMaker` → `Amazon CloudWatch` | Ghi nhận log huấn luyện và metrics giám sát hệ thống (triển khai ở Tuần 3). |
