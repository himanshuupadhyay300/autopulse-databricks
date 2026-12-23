# Lab 28: Predictive optimization (PO)

Notebook: `lab_28_predictive_optimization` | Compute: serverless or carsync_cluster | Time: ~3 min | Week 3 (Delta internals)

## 1. Concept
* **Predictive optimization** = a Databricks-managed background service for **UC managed tables**. It decides which tables benefit and runs `OPTIMIZE`, `VACUUM`, `ANALYZE` (statistics) and automatic liquid clustering (`CLUSTER BY AUTO`) on serverless compute billed to the account, under a Databricks service identity.
* Setting levels: metastore (account default) -> catalog -> schema, each `ENABLE` / `DISABLE` / `INHERIT`. Tables inherit; there is no per-table switch.
* It is **asynchronous**: it runs some time after your writes. **Auto compaction** is different: synchronous, right after a write, inside your job and as your user (`operationParameters.auto = true`).

## 2. Problem it solves / production symptoms
* Teams forgetting to schedule OPTIMIZE / VACUUM jobs -> small files, growing storage, stale statistics.
* Hand-written maintenance jobs on tables that do not need them (wasted compute).

## 3. Fix in one line
Leave PO on for UC managed tables, but run `OPTIMIZE` / `ANALYZE` inside the job when the next step needs the table compacted **now**.

## 4. Why it happens (internals) - my run
* `autopulse_dev` catalog, `lab` schema and `silver.telematics_events`: `ENABLE (inherited from METASTORE metastore_azure_centralindia)`. Nobody enabled it: it is the account default.
* History scan of 31 managed tables (bronze / silver / gold / ops):
  * predictive optimization (service identity `2e580b42-...`): **3 commits**, all on `silver.telematics_events` (v6 OPTIMIZE with clusterBy event_date, vin; v7 OPTIMIZE 3 -> 1 file; v8 LIQUID TAGGING), about 8 minutes after the MERGE at v5.
  * auto compaction (my user, `auto = true`): 8 commits on 6 tables.
  * manual: only 2 `CLUSTER BY` DDL commits.
* 40 small appends into `l28_small_files` (93,868 rows): auto compaction ran once, **9 files** remain; **0 PO commits** right after the job; `DESCRIBE TABLE EXTENDED` statistics said **91,542** rows (stale).
* Fix: `OPTIMIZE` -> 1 file; `ANALYZE TABLE ... COMPUTE STATISTICS` -> statistics 93,868 = real count.
* `ALTER SCHEMA lab DISABLE PREDICTIVE OPTIMIZATION` -> the table shows `DISABLE (inherited from SCHEMA lab)`; `INHERIT` restores `ENABLE (inherited from METASTORE ...)`.
* Schema `lab` also has `defaultClusterByAuto = true`, so new tables get `clusterByAuto = true` and PO may choose clustering keys.

## 5. Reproduce
1. Cell 2: PO setting at catalog / schema / table.
2. Cell 3: classify maintenance commits.
3. Cell 4: 40 small appends.
4. Cell 5 Break it: no PO commit, stale statistics.
5. Cell 6 Fix: OPTIMIZE + ANALYZE; DISABLE / INHERIT on the schema.

## 6. Measure (serverless, 23 Dec 2026)
| Metric | Before | After |
| --- | --- | --- |
| files in `l28_small_files` (manual OPTIMIZE) | 9 | 1 |
| statistics rows (ANALYZE) vs real 93,868 | 91,542 | 93,868 |
| maintenance commits in AutoPulse: auto compaction vs PO | 8 | 3 |

## 7. Production checklist
* Check the setting: `DESCRIBE CATALOG|SCHEMA EXTENDED` -> *Predictive Optimization*.
* Audit / cost: `system.storage.predictive_optimization_operations_history` (needs a grant; not available to this user).
* PO only works on UC **managed** tables: external tables and path tables (lab 13) still need your own OPTIMIZE / VACUUM jobs.
* Keep in-job OPTIMIZE only where an SLA needs it; remove redundant nightly maintenance jobs on PO tables.
* VACUUM by PO uses the table's `delta.deletedFileRetentionDuration`: set it before relying on time travel (lab 14).

## 8. Common mistakes
* Expecting PO to compact right after a job (it is asynchronous and benefit-based).
* Confusing auto compaction commits (your user, `auto = true`) with PO commits (service identity).
* Assuming PO covers external tables.
* Disabling PO at the catalog and forgetting the schemas that relied on it.

## 9. Interview questions
1. **What is predictive optimization?** A managed service that runs OPTIMIZE, VACUUM, ANALYZE and auto clustering on UC managed tables when it predicts a benefit.
2. **How do you tell PO from auto compaction in history?** PO commits are by a Databricks service identity; auto compaction is by the writer with `auto = true`.
3. **When do you still run OPTIMIZE yourself?** When the next step needs it now (SLA), and for external / path tables.
4. **Where do you enable it?** Metastore, catalog or schema: `ALTER CATALOG|SCHEMA x ENABLE|DISABLE|INHERIT PREDICTIVE OPTIMIZATION`.

## 10. My notes
* My prediction:
* PO commits I found in my workspace:
* My 3-line interview answer:
