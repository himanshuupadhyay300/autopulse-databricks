# Lab 17: Liquid clustering

Notebook: `lab_17_liquid_clustering` | Compute: serverless or carsync_cluster | Time: ~6 min | Week 3 (Delta internals)

## 1. Concept
* `CREATE TABLE ... CLUSTER BY (col1, col2)` (up to 4 keys) tells Delta to keep rows with close key values in the same files, so min / max stats can skip files (like ZORDER, lab 02).
* Differences from ZORDER and partitioning:
  * **Incremental**: `OPTIMIZE` only clusters files that are not clustered yet; ZORDER rewrites the whole table (or partition) each time.
  * **Clustering on write**: Databricks can cluster data while writing (history: `clusteringOnWriteStatus`).
  * **Keys can change**: `ALTER TABLE t CLUSTER BY (new_cols)` is metadata only; new data and later OPTIMIZE use the new keys; `OPTIMIZE t FULL` re-clusters everything.
  * No folder per value, so no small-file explosion from high-cardinality partition columns (lab 06).
* `CLUSTER BY AUTO` (UC managed tables, predictive optimization) lets Databricks choose keys from the query history.

## 2. Problem it solves / production symptoms
* Point lookups / filters read almost every file (random layout).
* Partitioned tables with too many small partitions, or the wrong partition column after query patterns changed.
* Nightly `OPTIMIZE ZORDER` jobs that rewrite the whole table and keep getting longer.

## 3. Fix in one line
For new Delta tables, use `CLUSTER BY (the columns you filter on)` (or `CLUSTER BY AUTO`) instead of `PARTITIONED BY` + ZORDER, and run `OPTIMIZE` regularly (or let predictive optimization do it).

## 4. Why it happens (internals) - my run
* Same 600,000 random rows: plain table 32 files; clustered table 16 files, history `late-stage clustering triggered` = clustered while writing.
* `WHERE vin = '1APEE19C000000001'`: plain **27 of 32** files, clustered **1 of 16**. Clustered files have narrow, ordered VIN ranges (`1APEE19C000000001`-`1APEE21P000008753`, then `1APEE21P000008944`-...).
* Append of 20,000 random rows (8 partitions): plain 40 files, clustered 17 (the new rows were clustered on write into 1 file); the lookup then scanned 22 vs 2 files.
* Maintenance: liquid `OPTIMIZE` rewrote **0** files (the new file is already clustered and too small to merge). `OPTIMIZE ZORDER BY (vin)` on the plain table rewrote **32** files into 13. (Before that, an automatic OPTIMIZE had already compacted the plain table's 16 smallest files into 8.)
* Key change: `ALTER TABLE CLUSTER BY (event_date)` kept 17 files (no rewrite); a date query scanned 16. After `OPTIMIZE`: removed 13, added 10, date query **5 of 14**; `OPTIMIZE FULL`: removed 3, added 2, date query 3.
* Rules: `OPTIMIZE ... ZORDER BY` on a clustered table -> `DELTA_CLUSTERING_WITH_ZORDER_BY`; `PARTITIONED BY` + `CLUSTER BY` -> `SPECIFY_CLUSTER_BY_WITH_PARTITIONED_BY_IS_NOT_ALLOWED`.

## 5. Reproduce
1. Cell 2: plain and clustered tables, history of the clustered write.
2. Cell 3: files scanned for one VIN, VIN ranges per file.
3. Cell 4: append, OPTIMIZE vs ZORDER.
4. Cell 5: change the key to `event_date`, OPTIMIZE, OPTIMIZE FULL.
5. Cell 6 Break it: ZORDER and PARTITIONED BY errors.

## 6. Measure (serverless, 23 Dec 2026)
| Metric | Plain / before | Liquid / after |
| --- | --- | --- |
| files scanned, VIN lookup | 27 of 32 | 1 of 16 |
| files scanned after append | 22 of 40 | 2 of 17 |
| files rewritten by maintenance | 32 (ZORDER) | 0 (OPTIMIZE) |
| date query after key change | 16 of 17 (before OPTIMIZE) | 5 of 14 (after OPTIMIZE), 3 after FULL |

## 7. Production checklist
* Pick 1-4 keys from the most common filters (`WHERE`, join keys); high cardinality is fine.
* Keys must have statistics (in the first 32 columns, or set `delta.dataSkippingStatsColumns`).
* Schedule `OPTIMIZE` (or enable predictive optimization); after changing keys on a large table plan an `OPTIMIZE FULL`.
* Prefer `CLUSTER BY AUTO` on UC managed tables when query patterns are not stable.
* Migrating a partitioned table: `CREATE OR REPLACE TABLE ... CLUSTER BY ... AS SELECT` (or `ALTER TABLE ... CLUSTER BY` on an unpartitioned table).
* Readers / writers need a recent DBR (liquid clustering is a table feature).

## 8. Common mistakes
* Running `OPTIMIZE ZORDER` on a clustered table (refused) or combining with partitions (refused).
* Expecting `ALTER CLUSTER BY` to re-cluster old data immediately.
* Choosing a key nobody filters on, or 4 keys when 1-2 are used (each extra key dilutes clustering).
* Judging clustering on a tiny table: with the default 1 GB-ish target size, small tables have 1 file and nothing to skip (this lab uses `targetFileSize = 2mb`).

## 9. Interview questions
1. **Liquid clustering vs ZORDER?** Both co-locate data for skipping; liquid is incremental, can cluster on write, allows key changes without rewrites, and replaces partitioning. ZORDER rewrites the whole table / partition every run and cannot change layout cheaply.
2. **Liquid clustering vs partitioning?** Partitioning creates folders per value (good only for low-cardinality, large partitions); liquid has no folders, works with high-cardinality keys and avoids small files.
3. **How do you change the clustering key?** `ALTER TABLE t CLUSTER BY (new)`; it is metadata only, then `OPTIMIZE` (incremental) or `OPTIMIZE FULL`.
4. **When does clustering happen?** On write when possible, otherwise on `OPTIMIZE` / predictive optimization.

## 10. My notes
* My prediction:
* Files scanned plain vs clustered (my run):
* My 3-line interview answer:
