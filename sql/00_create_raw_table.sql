-- =============================================================================
-- 00_create_raw_table.sql  (Amazon Athena - Presto/Trino SQL)
-- Đồ án: Customer Clustering (RFM + K-means) and a Segmentation Dashboard
-- -----------------------------------------------------------------------------
-- CẤU HÌNH (đổi bằng Find & Replace nếu cần):
--   BUCKET_NAME    = rfm-clustering-hk1-2026-24110117
--   DATABASE_NAME  = retail_rfm_db
--   RAW_TABLE_NAME = online_retail_raw
-- -----------------------------------------------------------------------------
-- MỤC ĐÍCH:
--   * Cách CHÍNH: dùng AWS Glue Crawler quét s3://<BUCKET_NAME>/raw/ với
--     "Table name prefix" = online_retail_  =>  Glue tạo bảng `online_retail_raw`.
--   * File này là PHƯƠNG ÁN DỰ PHÒNG (fallback) nếu Crawler suy luận sai schema
--     (vd: không nhận header, cột Description chứa dấu phẩy làm lệch cột).
--     Bảng tạo bằng DDL bên dưới vẫn được đăng ký vào AWS Glue Data Catalog.
--   * Mọi cột để kiểu STRING -> việc ép kiểu được thực hiện an toàn (TRY_CAST)
--     ở file 01_compute_rfm.sql.
--
-- LƯU Ý: Athena Console chỉ chạy 1 câu lệnh mỗi lần -> bôi đen từng câu rồi Run.
-- =============================================================================

-- (1) Tạo database trong Glue Data Catalog (bỏ qua nếu đã tạo bằng Glue Console)
CREATE DATABASE IF NOT EXISTS retail_rfm_db
COMMENT 'Customer Clustering RFM - UCI Online Retail'
LOCATION 's3://rfm-clustering-hk1-2026-24110117/raw/';


-- (2) [FALLBACK] Tạo bảng raw thủ công (chỉ chạy khi KHÔNG dùng Crawler,
--     hoặc đã DROP bảng do Crawler tạo ra).
CREATE EXTERNAL TABLE IF NOT EXISTS retail_rfm_db.online_retail_raw (
    invoiceno    STRING,
    stockcode    STRING,
    description  STRING,
    quantity     STRING,
    invoicedate  STRING,
    unitprice    STRING,
    customerid   STRING,
    country      STRING
)
ROW FORMAT SERDE 'org.apache.hadoop.hive.serde2.OpenCSVSerde'
WITH SERDEPROPERTIES (
    'separatorChar' = ',',
    'quoteChar'     = '"',
    'escapeChar'    = '\\'
)
STORED AS TEXTFILE
LOCATION 's3://rfm-clustering-hk1-2026-24110117/raw/'
TBLPROPERTIES (
    'skip.header.line.count' = '1',
    'classification'         = 'csv',
    'Project'                = 'Customer-Clustering-RFM',
    'Owner'                  = 'THAINGOCTAMNHU'
);


-- (3) Kiểm tra nhanh: kỳ vọng 541,909 dòng (khớp kết quả kiểm tra Tuần 1)
SELECT COUNT(*) AS total_rows
FROM retail_rfm_db.online_retail_raw;


-- (4) Xem thử 10 dòng đầu để xác nhận header đã được bỏ qua & cột không bị lệch
SELECT *
FROM retail_rfm_db.online_retail_raw
LIMIT 10;
