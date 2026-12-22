# 06_declarative_pipeline

## 1. Concept
Lakeflow Spark Declarative Pipelines (SDP): you declare datasets (streaming tables, materialized views) in SQL; the engine works out dependency order, checkpoints, retries, incremental refresh and data quality metrics.

## 2. Problem
Modules 02-03 hand-code Auto Loader options, checkpoints, quarantine tables, MERGE statements, SCD2 logic and watermark bookkeeping. That is a lot of code to own and test.

## 3. Fix in one line
Re-implement the sales_orders and customers flows as an SDP pipeline: `read_files` streaming tables, expectations, AUTO CDC (SCD1 and SCD2) and a materialized view.

## 4. How it works
Pipeline `autopulse_sdp_dev` (serverless, triggered) publishes to `autopulse_dev.sdp`. Root = this folder, sources = `transformations/**`.

| File | Dataset | Type | Replaces (notebook track) |
| --- | --- | --- | --- |
| bronze/sales_orders_raw.sql | sales_orders_raw | streaming table, `read_files` csv | bronze_ingest |
| bronze/customers_raw.sql | customers_raw | streaming table | bronze_ingest |
| silver/sales_orders.sql | sales_orders_valid (temp view, expectations) + sales_orders | AUTO CDC SCD1 on (order_id, order_line_no) | silver_merge |
| silver/customers_history.sql | customers_valid + customers_history | AUTO CDC SCD2, TRACK HISTORY ON 6 columns | silver_scd2 |
| gold/daily_dealer_sales.sql | daily_dealer_sales | materialized view | part of build_gold |

* Expectations: `DROP ROW` for keys/quantity/price (= quarantine rule), warn-only for status and email format. Counts appear in the pipeline UI and event log.
* SCD2 columns are `__START_AT` / `__END_AT` (NULL = current).

## 5. Reproduce
Open the pipeline, Dry run (validates the graph without data), then Start. Run Start again: no new files, 0 rows processed.

## 6. Measure (after days 1-3)
| Check | SDP | Notebook track |
| --- | --- | --- |
| sales order lines | 2,885 | silver.sales_orders 2,885 |
| lines per load_date 01/02/03 | 926 / 986 / 973 | same |
| customer history rows / current | 20,300 / 20,200 | customers_scd2 20,300 / 20,200 |
| net amount, non-cancelled | 56,972,462 | 56,972,462 |

Both tracks produce identical results from the same files.

## 7. Production checklist
- [ ] Dry run in CI before deploying changes.
- [ ] Expectation actions agreed with data owners (warn / drop / fail).
- [ ] Production mode (no development mode) and a job or trigger for cadence.
- [ ] Event log monitored for expectation failure rates.
- [ ] Full refresh restricted: it re-reads all files and rebuilds history.

## 8. Common mistakes
* Converting a streaming table to a materialized view in place (create a new name instead).
* Using `STREAM(...)` on a subquery; it takes only a table or view name.
* Expecting `DROP ROW` rows to be kept somewhere: they are counted, not stored. Keep a quarantine table if you must replay them.
* Writing to an SDP-owned table from a notebook.

## 9. Interview questions
1. Streaming table vs materialized view: when do you choose each?
2. How does AUTO CDC handle out-of-order events?
3. Warn vs drop vs fail expectations?
4. What does a full refresh do to a streaming table fed by files?
5. When would you still write a notebook MERGE instead of SDP?

## 10. My notes
