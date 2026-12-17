-- =============================================================================
-- 02_export_rfm_ctas.sql  (Amazon Athena - CTAS)
-- Đồ án: Customer Clustering (RFM + K-means) and a Segmentation Dashboard
-- -----------------------------------------------------------------------------
-- CẤU HÌNH (đổi bằng Find & Replace nếu cần):
--   BUCKET_NAME    = rfm-clustering-hk1-2026-24110117
--   DATABASE_NAME  = retail_rfm_db
--   RAW_TABLE_NAME = online_retail_raw   (được dùng gián tiếp qua v_customer_rfm)
-- -----------------------------------------------------------------------------
-- MỤC ĐÍCH:
--   Xuất bảng đặc trưng RFM (từ VIEW v_customer_rfm) ra S3 bằng CTAS:
--       s3://rfm-clustering-hk1-2026-24110117/rfm-features/customer_rfm/
--
-- VÌ SAO CHỌN PARQUET?
--   * CTAS dạng TEXTFILE/CSV của Athena KHÔNG ghi dòng header.
--   * Parquet lưu kèm schema (tên cột + kiểu dữ liệu) -> Pandas/SageMaker đọc
--     trực tiếp bằng pd.read_parquet() mà vẫn có đầy đủ tên cột, file nhỏ hơn,
--     đọc nhanh hơn CSV. (Notebook 01 đọc được cả Parquet lẫn CSV.)
--   * Chỉ dùng 1 file đầu ra (bucketed 1 bucket) để dễ tải & kiểm tra.
--
-- VÌ SAO GHI VÀO SUB-PREFIX customer_rfm/?
--   CTAS yêu cầu external_location phải RỖNG. Prefix rfm-features/ đã có
--   object "thư mục" (tạo ở Tuần 1) nên ghi vào rfm-features/customer_rfm/.
--
-- CHẠY LẠI (re-run): phải
--   (a) DROP TABLE (câu 1) VÀ
--   (b) xoá dữ liệu cũ trong s3://.../rfm-features/customer_rfm/
--       (S3 Console -> chọn các object -> Delete), vì DROP TABLE của bảng
--       external KHÔNG xoá file trên S3.
--
-- LƯU Ý: Athena Console chỉ chạy 1 câu lệnh mỗi lần -> bôi đen từng câu rồi Run.
-- =============================================================================


-- (1) Xoá bảng CTAS cũ (nếu có) trong Glue Data Catalog
DROP TABLE IF EXISTS retail_rfm_db.customer_rfm_features;


-- (2) CTAS: xuất RFM ra S3 ở định dạng Parquet (nén SNAPPY)
CREATE TABLE retail_rfm_db.customer_rfm_features
WITH (
    format              = 'PARQUET',
    write_compression   = 'SNAPPY',
    external_location   = 's3://rfm-clustering-hk1-2026-24110117/rfm-features/customer_rfm/',
    bucketed_by         = ARRAY['customer_id'],
    bucket_count        = 1
) AS
SELECT
    customer_id,
    CAST(recency           AS INTEGER)  AS recency,
    CAST(frequency         AS INTEGER)  AS frequency,
    CAST(monetary          AS DOUBLE)   AS monetary,
    CAST(total_quantity    AS BIGINT)   AS total_quantity,
    CAST(distinct_products AS INTEGER)  AS distinct_products,
    country,
    CAST(first_purchase_date AS VARCHAR) AS first_purchase_date,
    CAST(last_purchase_date  AS VARCHAR) AS last_purchase_date,
    CAST(reference_date      AS VARCHAR) AS reference_date
FROM retail_rfm_db.v_customer_rfm
WHERE monetary > 0;


-- (3) Kiểm tra bảng vừa xuất (số KH phải khớp với truy vấn 3c ở file 01)
SELECT COUNT(*)                AS n_customers,
       ROUND(SUM(monetary), 2) AS total_revenue
FROM retail_rfm_db.customer_rfm_features;


-- (4) Xem thử dữ liệu đã xuất
SELECT *
FROM retail_rfm_db.customer_rfm_features
ORDER BY monetary DESC
LIMIT 10;


-- (5) [TUỲ CHỌN] Lấy đường dẫn file Parquet thực tế trên S3 (để chụp minh chứng)
SELECT DISTINCT "$path" AS s3_file
FROM retail_rfm_db.customer_rfm_features;
