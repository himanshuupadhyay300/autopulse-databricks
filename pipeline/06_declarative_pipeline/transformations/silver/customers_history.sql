-- AutoPulse module 06 | silver | SDP version of silver_scd2 for customers
-- ~80 lines of hand-written SCD2 MERGE (record_hash, close old row, insert new row)
-- become one AUTO CDC flow. History columns are __START_AT / __END_AT (NULL = current).

CREATE TEMPORARY VIEW customers_valid (
  CONSTRAINT customer_id_not_null EXPECT (customer_id IS NOT NULL) ON VIOLATION DROP ROW,
  CONSTRAINT email_format         EXPECT (email RLIKE '^[^@]+@[^@]+\\.[^@]+$')
)
AS SELECT
  customer_id, full_name, email, phone, city, state, customer_segment,
  created_at, updated_at, load_date, source_file
FROM STREAM(customers_raw);

CREATE OR REFRESH STREAMING TABLE customers_history
COMMENT 'Customer SCD Type 2 history built with AUTO CDC'
TBLPROPERTIES ('quality' = 'silver');

CREATE FLOW customers_history_cdc AS AUTO CDC INTO customers_history
FROM STREAM(customers_valid)
KEYS (customer_id)
SEQUENCE BY updated_at
STORED AS SCD TYPE 2
TRACK HISTORY ON full_name, email, phone, city, state, customer_segment;
