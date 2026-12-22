-- AutoPulse module 06 | bronze | customer change files (day 1 = full load, later days = changes)
CREATE OR REFRESH STREAMING TABLE customers_raw
COMMENT 'Raw DMS customer change records from ADLS landing/autopulse/dms/customers'
TBLPROPERTIES ('quality' = 'bronze')
AS SELECT
  *,
  _metadata.file_path AS source_file,
  current_timestamp() AS ingest_ts
FROM STREAM read_files(
  'abfss://landing@carsynstorageaccount.dfs.core.windows.net/autopulse/dms/customers',
  format => 'csv',
  header => true,
  schemaHints => 'phone STRING, created_at TIMESTAMP, updated_at TIMESTAMP'
);
