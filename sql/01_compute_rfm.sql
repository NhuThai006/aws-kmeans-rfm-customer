-- =============================================================================
-- 01_compute_rfm.sql  (Amazon Athena - Presto/Trino SQL, Athena engine v3)
-- Đồ án: Customer Clustering (RFM + K-means) and a Segmentation Dashboard
-- -----------------------------------------------------------------------------
-- CẤU HÌNH (đổi bằng Find & Replace nếu cần):
--   BUCKET_NAME    = rfm-clustering-hk1-2026-24110117
--   DATABASE_NAME  = retail_rfm_db
--   RAW_TABLE_NAME = online_retail_raw
-- -----------------------------------------------------------------------------
-- NỘI DUNG:
--   (1) VIEW v_retail_clean   : làm sạch & ép kiểu an toàn dữ liệu giao dịch.
--   (2) VIEW v_customer_rfm   : tính Recency / Frequency / Monetary cho từng KH.
--   (3) Các truy vấn kiểm tra (data quality checks) để chụp minh chứng.
--
-- QUY TẮC LÀM SẠCH:
--   * Bỏ CustomerID NULL / rỗng.
--   * Bỏ đơn hủy: InvoiceNo bắt đầu bằng 'C'.
--   * Bỏ Quantity <= 0 và UnitPrice <= 0.
--   * Bỏ dòng có InvoiceDate không parse được.
--
-- VÌ SAO DÙNG CAST(... AS VARCHAR) + TRY_CAST?
--   Glue Crawler có thể suy luận kiểu khác nhau (string / bigint / double) cho
--   từng cột (vd: CustomerID có thể thành double -> "17850.0"). Đưa mọi cột về
--   VARCHAR rồi TRY_CAST giúp câu SQL chạy đúng với CẢ bảng do Crawler tạo
--   lẫn bảng tạo thủ công ở 00_create_raw_table.sql (toàn STRING).
--
-- PARSE NGÀY (UCI Online Retail): định dạng gốc là "12/1/2010 8:26"
--   (M/d/yyyy H:mm). Hỗ trợ thêm các biến thể thường gặp khi file bị
--   Excel/Pandas lưu lại: "12/1/2010 8:26:00", "2010-12-01 08:26:00",
--   "2010-12-01 08:26". Dùng TRY(date_parse(...)) để không làm hỏng truy vấn.
--
-- LƯU Ý: Athena Console chỉ chạy 1 câu lệnh mỗi lần -> bôi đen từng câu rồi Run.
--        Đặt "Query result location" = s3://rfm-clustering-hk1-2026-24110117/athena-results/
-- =============================================================================


-- -----------------------------------------------------------------------------
-- (1) VIEW làm sạch dữ liệu giao dịch
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW retail_rfm_db.v_retail_clean AS
WITH typed AS (
    SELECT
        TRIM(CAST(invoiceno   AS VARCHAR))                       AS invoice_no,
        TRIM(CAST(stockcode   AS VARCHAR))                       AS stock_code,
        TRIM(CAST(country     AS VARCHAR))                       AS country,
        -- CustomerID: "17850" hoặc "17850.0" -> 17850 ; "" -> NULL
        TRY_CAST(TRY_CAST(NULLIF(TRIM(CAST(customerid AS VARCHAR)), '') AS DOUBLE) AS BIGINT)
                                                                 AS customer_id,
        TRY_CAST(TRY_CAST(TRIM(CAST(quantity AS VARCHAR)) AS DOUBLE) AS BIGINT)
                                                                 AS quantity,
        TRY_CAST(TRIM(CAST(unitprice AS VARCHAR)) AS DOUBLE)     AS unit_price,
        COALESCE(
            TRY(date_parse(TRIM(CAST(invoicedate AS VARCHAR)), '%m/%d/%Y %H:%i')),
            TRY(date_parse(TRIM(CAST(invoicedate AS VARCHAR)), '%m/%d/%Y %H:%i:%s')),
            TRY(date_parse(TRIM(CAST(invoicedate AS VARCHAR)), '%Y-%m-%d %H:%i:%s')),
            TRY(date_parse(TRIM(CAST(invoicedate AS VARCHAR)), '%Y-%m-%d %H:%i')),
            TRY(date_parse(TRIM(CAST(invoicedate AS VARCHAR)), '%m/%d/%Y'))
        )                                                        AS invoice_ts
    FROM retail_rfm_db.online_retail_raw
)
SELECT
    invoice_no,
    stock_code,
    country,
    customer_id,
    quantity,
    unit_price,
    invoice_ts,
    CAST(invoice_ts AS DATE)                    AS invoice_date,
    CAST(quantity AS DOUBLE) * unit_price       AS line_amount
FROM typed
WHERE customer_id IS NOT NULL                       -- bỏ CustomerID null/rỗng
  AND invoice_no IS NOT NULL
  AND invoice_no <> ''
  AND NOT (UPPER(invoice_no) LIKE 'C%')              -- bỏ đơn hủy
  AND quantity   IS NOT NULL AND quantity   > 0      -- bỏ Quantity <= 0
  AND unit_price IS NOT NULL AND unit_price > 0      -- bỏ UnitPrice <= 0
  AND invoice_ts IS NOT NULL;                        -- bỏ ngày lỗi


-- -----------------------------------------------------------------------------
-- (2) VIEW tính RFM cho từng khách hàng
--   reference_date = MAX(invoice_date) toàn bộ dữ liệu + 1 ngày (snapshot date)
--   Recency   = date_diff('day', ngày mua gần nhất của KH, reference_date)
--   Frequency = COUNT(DISTINCT InvoiceNo)
--   Monetary  = SUM(Quantity * UnitPrice)
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW retail_rfm_db.v_customer_rfm AS
WITH ref AS (
    SELECT date_add('day', 1, MAX(invoice_date)) AS reference_date
    FROM retail_rfm_db.v_retail_clean
),
agg AS (
    SELECT
        customer_id,
        MIN(invoice_date)               AS first_purchase_date,
        MAX(invoice_date)               AS last_purchase_date,
        COUNT(DISTINCT invoice_no)      AS frequency,
        SUM(line_amount)                AS monetary,
        SUM(quantity)                   AS total_quantity,
        COUNT(DISTINCT stock_code)      AS distinct_products,
        -- quốc gia của dòng giao dịch giá trị lớn nhất (thông tin phụ cho dashboard)
        MAX_BY(country, line_amount)    AS country
    FROM retail_rfm_db.v_retail_clean
    GROUP BY customer_id
)
SELECT
    a.customer_id,
    date_diff('day', a.last_purchase_date, r.reference_date)   AS recency,
    a.frequency,
    ROUND(a.monetary, 2)                                       AS monetary,
    a.total_quantity,
    a.distinct_products,
    a.country,
    a.first_purchase_date,
    a.last_purchase_date,
    r.reference_date
FROM agg a
CROSS JOIN ref r;


-- =============================================================================
-- (3) KIỂM TRA CHẤT LƯỢNG DỮ LIỆU (chạy từng câu, chụp màn hình làm minh chứng)
-- =============================================================================

-- (3a) Thống kê số dòng trước/sau làm sạch & lý do bị loại
WITH typed AS (
    SELECT
        TRIM(CAST(invoiceno AS VARCHAR))                                                        AS invoice_no,
        TRY_CAST(TRY_CAST(NULLIF(TRIM(CAST(customerid AS VARCHAR)), '') AS DOUBLE) AS BIGINT)  AS customer_id,
        TRY_CAST(TRY_CAST(TRIM(CAST(quantity AS VARCHAR)) AS DOUBLE) AS BIGINT)                AS quantity,
        TRY_CAST(TRIM(CAST(unitprice AS VARCHAR)) AS DOUBLE)                                    AS unit_price
    FROM retail_rfm_db.online_retail_raw
)
SELECT
    COUNT(*)                                                        AS raw_rows,
    SUM(CASE WHEN customer_id IS NULL THEN 1 ELSE 0 END)            AS null_customer_rows,
    SUM(CASE WHEN UPPER(invoice_no) LIKE 'C%' THEN 1 ELSE 0 END)    AS cancelled_rows,
    SUM(CASE WHEN quantity   IS NULL OR quantity   <= 0 THEN 1 ELSE 0 END) AS bad_quantity_rows,
    SUM(CASE WHEN unit_price IS NULL OR unit_price <= 0 THEN 1 ELSE 0 END) AS bad_price_rows,
    (SELECT COUNT(*) FROM retail_rfm_db.v_retail_clean)            AS clean_rows
FROM typed;


-- (3b) Khoảng thời gian dữ liệu & ngày tham chiếu (reference_date)
SELECT
    MIN(invoice_date)                        AS min_date,
    MAX(invoice_date)                        AS max_date,
    date_add('day', 1, MAX(invoice_date))    AS reference_date,
    COUNT(DISTINCT customer_id)              AS n_customers,
    COUNT(DISTINCT invoice_no)               AS n_invoices
FROM retail_rfm_db.v_retail_clean;


-- (3c) Thống kê mô tả RFM (kỳ vọng ~4,338 khách hàng với bộ UCI Online Retail)
SELECT
    COUNT(*)                         AS n_customers,
    MIN(recency)                     AS r_min,
    ROUND(AVG(recency), 2)           AS r_avg,
    approx_percentile(recency, 0.5)  AS r_median,
    MAX(recency)                     AS r_max,
    MIN(frequency)                   AS f_min,
    ROUND(AVG(frequency), 2)         AS f_avg,
    approx_percentile(frequency, 0.5) AS f_median,
    MAX(frequency)                   AS f_max,
    ROUND(MIN(monetary), 2)          AS m_min,
    ROUND(AVG(monetary), 2)          AS m_avg,
    ROUND(approx_percentile(monetary, 0.5), 2) AS m_median,
    ROUND(MAX(monetary), 2)          AS m_max
FROM retail_rfm_db.v_customer_rfm;


-- (3d) Xem thử 20 khách hàng có Monetary cao nhất
SELECT *
FROM retail_rfm_db.v_customer_rfm
ORDER BY monetary DESC
LIMIT 20;
