-- AutoPulse module 06 | bronze | SDP version of bronze_ingest for sales_orders
-- Streaming table + read_files = Auto Loader: each CSV file is processed exactly once,
-- checkpoint and schema location are managed by the pipeline.
CREATE OR REFRESH STREAMING TABLE sales_orders_raw
COMMENT 'Raw DMS sales order lines from ADLS landing/autopulse/dms/sales_orders (append-only, one row per file line)'
TBLPROPERTIES ('quality' = 'bronze')
AS SELECT
  *,
  _metadata.file_path AS source_file,
  current_timestamp() AS ingest_ts
FROM STREAM read_files(
  'abfss://landing@carsynstorageaccount.dfs.core.windows.net/autopulse/dms/sales_orders',
  format => 'csv',
  header => true,
  schemaHints => 'order_line_no INT, order_ts TIMESTAMP, order_date DATE, quantity INT, unit_price DOUBLE, discount_pct DOUBLE, net_price DOUBLE, updated_at TIMESTAMP'
);
