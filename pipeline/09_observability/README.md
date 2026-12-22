# 09_observability

## 1. Concept
Observability = can you answer "did every row arrive, is it fresh, is it correct, what failed" from tables, not from memory. AutoPulse logs every task into `ops` tables and reconciles counts layer by layer.

## 2. Problem
A job can be green while data is wrong: a file skipped, rows dropped by a bad join, a key lost in MERGE.

## 3. Fix in one line
After each run, reconcile landing -> bronze -> silver by load_date and expose health views for dashboards and alerts.

## 4. How it works
Notebook `reconcile_and_health` (widgets catalog, run_id, load_date):
* source = `ops.file_ingestion_log` (files, rows per entity/load_date); bronze = row count; silver = distinct bronze keys found in silver; quarantine = distinct keys in `bronze.quarantine_<entity>` if it exists.
* PASS when source_rows = bronze_rows and silver keys + quarantined keys cover all bronze keys. Keys, not rows, because MERGE/SCD2 keep one row or version per key.
* Appends to `ops.reconciliation`; gold totals are reconciled inside `build_gold` (13 checks).
* Views: `ops.v_pipeline_health` (latest run per layer/entity + failure count), `ops.v_freshness` (last load_date, hours since success), `ops.v_dq_summary` (failed % per rule), `ops.v_reconciliation_latest`.

## 5. Reproduce
Run the notebook with empty load_date (all days) or one day, then `SELECT * FROM autopulse_dev.ops.v_reconciliation_latest WHERE status <> 'PASS'`.

## 6. Measure
| Check (days 1-3) | Result |
| --- | --- |
| entity x load_date rows checked | 18 |
| PASS | 18 (e.g. telematics 120,000 = 120,000 = 120,000 per day; vehicles 14,200 day 3) |
| independent cross-check (bronze keys EXCEPT silver keys) | 0 missing for sales_orders, vehicles, telematics |
| health views | v_pipeline_health 13 rows, all SUCCESS |

## 7. Production checklist
- [ ] Reconcile task at the end of the daily job (fails the run on FAIL).
- [ ] SQL alert on `v_freshness.hours_since_success > 26` and `v_reconciliation_latest.status = 'FAIL'`.
- [ ] Dashboard on the 4 views.
- [ ] System tables for cost and job history (`system.lakeflow.job_run_timeline`, `system.billing.usage`).

## 8. Common mistakes
* Comparing row counts for MERGE tables (updates make counts differ legitimately).
* Reconciling only totals, not per load_date (errors cancel out).
* Logging only failures; you need successes to measure freshness.
* Counting quarantine rows that fail several DQ rules more than once.

## 9. Interview questions
1. How do you prove no records were lost between bronze and gold?
2. How do you detect a stale table when the job still succeeds?
3. Where do you store run metadata and why Delta tables?
4. Which system tables help with job monitoring and cost?
5. How do you alert on data issues in Databricks?

## 10. My notes
