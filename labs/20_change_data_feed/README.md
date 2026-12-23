# Lab 20: Change Data Feed (CDF)

Notebook: `lab_20_change_data_feed` | Compute: serverless or carsync_cluster | Time: ~5 min | Week 3 (Delta internals)

## 1. Concept
* CDF returns **row-level changes** between table versions: `SELECT * FROM table_changes('t', start_version [, end_version])` or `spark.read / readStream .option("readChangeFeed", "true").option("startingVersion", n)`.
* Extra columns: `_change_type` (`insert`, `update_preimage`, `update_postimage`, `delete`), `_commit_version`, `_commit_timestamp`.
* Two modes on Databricks:
  * **Legacy CDF**: `delta.enableChangeDataFeed = true`; UPDATE / DELETE / MERGE also write change files (`_change_data/`). Only versions after enabling are readable.
  * **Automatic CDF**: tables with **row tracking** (default on UC managed tables) compute changes at read time, no property needed and no extra write cost.
* Operations that do not change data (OPTIMIZE, SET TBLPROPERTIES) produce no change rows.

## 2. Problem it solves / production symptoms
* Gold / replica tables rebuilt from the full silver table every run although only a few rows changed.
* Syncing deletes and updates downstream (append-only incremental loads miss them).
* Audit: what exactly changed in a version?

## 3. Fix in one line
Read `table_changes(source, last_processed + 1)`, keep the **latest change per key** (drop `update_preimage`, `row_number()` by `_commit_version` desc), then MERGE (delete / update / insert) and store the last version processed.

## 4. Why it happens (internals) - my run
* `l20_vehicles` (15,400 vehicles, legacy CDF on) and a replica copy of version 0.
* Changes: v1 UPDATE 200 rows, v2 DELETE 50, v3 MERGE 100 updates (vehicles already updated in v1, status `RECALLED`) + 50 inserts.
* `table_changes(T, 1)` = **700** rows: v1 200 pre + 200 post, v2 50 delete, v3 100 pre + 100 post + 50 insert. One vehicle (`1APEE19P000001064`) shows msrp 42000 -> 44100 in v1 and status SOLD -> RECALLED in v3.
* Break: MERGE of all non-preimage rows -> `DELTA_MULTIPLE_SOURCE_ROW_MATCHING_TARGET_ROW_IN_MERGE`, because 100 vehicles have two post images.
* Fix: latest change per vin = **300 net** changes (200 update, 50 delete, 50 insert); MERGE affected 300 rows; replica vs source: 0 missing, 0 extra.
* Automatic CDF: a default table without the CDF property returned 100 pre + 100 post images for an UPDATE. A table created with `delta.enableRowTracking = false` failed with `DELTA_MISSING_ROW_TRACKING_FOR_CDC`. After enabling legacy CDF on it (version 2), reading from 0 failed with `DELTA_MISSING_CHANGE_DATA`; reading from version 2 worked.

## 5. Reproduce
1. Cell 2: source with CDF + replica.
2. Cell 3: UPDATE, DELETE, MERGE; history metrics.
3. Cell 4: change rows per version and type; one vehicle's story.
4. Cell 5 Break it: naive MERGE.
5. Cell 6 Fix: latest per key, MERGE, compare.
6. Cell 7: automatic vs legacy CDF.

## 6. Measure (serverless, 23 Dec 2026)
| Metric | Full refresh | CDF refresh |
| --- | --- | --- |
| rows read | 15,400 | 700 change rows |
| rows written by MERGE | 15,400 (rewrite) | 300 net changes |

## 7. Production checklist
* Store the last processed version per consumer (control table) or use Structured Streaming with `readChangeFeed` + checkpoint (lab 12), which tracks it for you.
* Always deduplicate per key by `_commit_version` before MERGE; drop `update_preimage` unless you need old values.
* Handle deletes explicitly (`WHEN MATCHED AND _change_type = 'delete' THEN DELETE`).
* Retention: change data is kept only as long as the versions (log retention) and, for legacy CDF, until VACUUM removes `_change_data/` files. A consumer that falls behind must fully reload.
* Schema changes (column rename / drop with column mapping) can stop batch / streaming CDF reads; plan a reload.
* Lakeflow SDP: `AUTO CDC` (APPLY CHANGES) consumes a change feed for SCD1 / SCD2 without writing this MERGE yourself.

## 8. Common mistakes
* MERGE of raw change rows (duplicate keys) -> multiple-match error or wrong last value.
* Forgetting deletes, or treating `update_preimage` as a new row.
* Starting at a version before CDF was enabled, or after it was vacuumed.
* Assuming CDF is off because the property is missing: on row-tracking tables automatic CDF is available.

## 9. Interview questions
1. **What is CDF and when do you use it?** Row-level change records per version, for incremental ETL, replication and audits.
2. **What does an UPDATE look like in CDF?** Two rows per updated row: `update_preimage` (old) and `update_postimage` (new).
3. **How do you apply CDF to a target?** Filter out preimages, keep the latest per key by `_commit_version`, MERGE with delete / update / insert branches, save the last version.
4. **CDF vs time travel diff?** Time travel compares two snapshots (you compute the diff); CDF gives the changes directly with their type and version.
5. **Legacy vs automatic CDF?** Legacy writes change files on every write (needs the property, only after enabling); automatic computes changes from row tracking at read time.

## 10. My notes
* My prediction:
* Change rows vs net changes (my run):
* My 3-line interview answer:
