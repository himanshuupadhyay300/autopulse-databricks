# Lab 15: MERGE INTO (upsert)

Notebook: `lab_15_merge_into` | Compute: serverless or carsync_cluster | Time: ~2 min | Week 1

## 1. Concept
* MERGE = join source to target on the key, then `WHEN MATCHED [AND cond] THEN UPDATE / DELETE`, `WHEN NOT MATCHED THEN INSERT`, `WHEN NOT MATCHED BY SOURCE THEN DELETE / UPDATE`.
* Phase 1 reads the target files that can match (data skipping on the ON / WHEN predicates); phase 2 writes changed rows to new files. With deletion vectors the old rows are only marked deleted (`numTargetRowsCopied = 0`); without them whole files are rewritten.
* Each target row may be matched by **at most one** source row, otherwise MERGE fails (`DELTA_MULTIPLE_SOURCE_ROW_MATCHING_TARGET_ROW_IN_MERGE`).
* `operationMetrics` in `DESCRIBE HISTORY` tells you exactly what a MERGE did.

## 2. Problem it solves / production symptoms
* Daily loads with changed + new rows (CDC, late corrections) without duplicates.
* Symptoms of a bad MERGE: job fails on duplicate keys; MERGE slow and rewrites many files although few rows changed; table grows every rerun.

## 3. Fix in one line
Dedupe the source to one row per key (latest wins), update only rows that changed, and add a pruning predicate (date / cluster key) to the ON clause.

## 4. Why it happens (internals) - my run
* Upsert of 3,000 source rows: 2,000 updated, 1,000 inserted, 2 files added, 1-2 deletion vectors, 0 rows copied.
* The **same** MERGE again: 0 inserted (idempotent) but **3,000 rows rewritten** (UPDATE SET * also matches unchanged rows).
* 500 keys re-sent in the same source: MERGE fails with `DELTA_MULTIPLE_SOURCE_ROW_MATCHING_TARGET_ROW_IN_MERGE`.
* Fixed MERGE (row_number latest per key + `WHEN MATCHED AND <changed>` + `AND t.event_date = DATE'2026-01-03'`): 500 updated; rerun: 0 updated, 0 files added.
* Target layout: with the date predicate the target scan opens 6 of 25 files (data skipping on `event_date`).
* Side finding: auto compaction ran an OPTIMIZE between the MERGEs (25 -> 2 files) - see lab 28.

## 5. Reproduce
Cells 2-6 in order. Step 5 catches the error and prints it.

## 6. Measure (serverless, 23 Dec 2026)
| Metric | Before | After |
| --- | --- | --- |
| rows rewritten by a rerun: `UPDATE SET *` vs `WHEN MATCHED AND changed` | 3,000 | 0 |
| target files to read: ON key vs ON key AND event_date | 25 | 6 |
| MERGE failures with 500 duplicate keys: raw vs deduped source | 1 | 0 |

## 7. Production checklist
* Dedupe the source in the MERGE (`row_number() OVER (PARTITION BY key ORDER BY ingest_ts DESC) = 1`); AutoPulse `pipeline/03_silver_transform/silver_common` dedupes with `row_number` before its MERGE.
* Condition updates on a change (`<=>` null-safe compare or a row hash column).
* Add partition / cluster-key predicates to ON when the batch covers known dates.
* Deletion vectors on (default for new UC tables) for cheap small updates; OPTIMIZE / predictive optimization later.
* Check `operationMetrics` in tests (rows inserted / updated per run).
* Schema changes: `WITH SCHEMA EVOLUTION` or `spark.databricks.delta.schema.autoMerge.enabled` (lab 18).

## 8. Common mistakes
* No dedupe -> random job failures when the source re-sends a key.
* `UPDATE SET *` every run -> huge rewrite and change data feed noise (lab 20).
* Non-deterministic source (e.g. `rand()`, reading a changing view) -> MERGE may read the source twice and give different results; materialize it.
* Joining on a nullable key: NULL keys never match -> inserted again every run.

## 9. Interview questions
1. **How does MERGE work internally?** Inner join to find matching target files, then rewrite / DV-mark matched rows and append new ones in one commit.
2. **Why does MERGE fail with "multiple source rows matched"?** Duplicate keys in the source; dedupe first.
3. **How do you make MERGE faster?** Prune target (partition / cluster key in ON), small source, update only changed rows, deletion vectors, liquid clustering on the key.
4. **Is MERGE idempotent?** Inserts yes (a rerun inserts nothing), but unconditional updates rewrite rows each time.
5. **Where do you see what a MERGE did?** `DESCRIBE HISTORY` -> `operationMetrics`.

## 10. My notes
* My prediction:
* operationMetrics of my upsert:
* My 3-line interview answer:
