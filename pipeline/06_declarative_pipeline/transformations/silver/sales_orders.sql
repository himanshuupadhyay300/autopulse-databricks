-- AutoPulse module 06 | silver | SDP version of silver_merge for sales_orders
-- Notebook version: DQ split + quarantine table + hand-written MERGE + watermark table.
-- SDP version: expectations (DROP ROW, metrics in the event log) + AUTO CDC (SCD1 upsert,
-- out-of-order safe because it keeps the row with the highest updated_at per key).

CREATE TEMPORARY VIEW sales_orders_valid (
  CONSTRAINT order_id_not_null      EXPECT (order_id IS NOT NULL)  ON VIOLATION DROP ROW,
  CONSTRAINT quantity_positive      EXPECT (quantity > 0)          ON VIOLATION DROP ROW,
  CONSTRAINT net_price_non_negative EXPECT (net_price >= 0)        ON VIOLATION DROP ROW,
  CONSTRAINT known_status           EXPECT (order_status IN ('CREATED', 'CONFIRMED', 'CANCELLED', 'DELIVERED'))
)
AS SELECT
  order_id, order_line_no, order_ts, order_date, dealer_id, customer_id, vin,
  product_type, product_code, quantity, unit_price, discount_pct, net_price,
  currency, order_status, updated_at, load_date, source_file, ingest_ts
FROM STREAM(sales_orders_raw);

CREATE OR REFRESH STREAMING TABLE sales_orders
COMMENT 'Latest version of each order line (SCD1) built with AUTO CDC'
TBLPROPERTIES ('quality' = 'silver')
CLUSTER BY (order_date);

CREATE FLOW sales_orders_cdc AS AUTO CDC INTO sales_orders
FROM STREAM(sales_orders_valid)
KEYS (order_id, order_line_no)
SEQUENCE BY updated_at
STORED AS SCD TYPE 1;
