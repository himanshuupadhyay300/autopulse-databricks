# Lab 21: Idempotent batch writes

Notebook: `lab_21_idempotency` | Compute: serverless or carsync_cluster | Time: ~1 min | Week 5

## 1. Concept
* Idempotent = same input, run N times, same table. Required because of task retries, repair runs and backfills.
* Patterns: `replaceWhere` / `INSERT INTO ... REPLACE WHERE` (replace the slice you computed), `MERGE` on the business key, `txnAppId` + `txnVersion` (Delta records the last committed version per app id in the log and skips a write with a version <= it).
* `replaceWhere` checks that every written row matches the predicate (`DELTA_REPLACE_WHERE_MISMATCH`), so a bug cannot overwrite other days.

## 2. Problem it solves / production symptoms
* Numbers double for one day after a job retry or a repair run.
* Backfill of a date range creates duplicates.
* "It only happens sometimes" = only when the task failed after its write.

## 3. Fix in one line
Write each run's slice with `replaceWhere` (or MERGE / txnVersion), never a plain append.

## 4. Why it happens (internals) - my run
* `load_day` rows: 10,000 / 10,565 / 11,173 vins for 2026-01-01/02/03 (120,000 events each).
* Append day 2 + retry: 21,130 rows, **240,000 events** for day 2.
* `replaceWhere event_date = day 2` three times: back to 10,565 rows / 120,000 events, day 1 untouched (the overwrite also removed the earlier duplicates).
* `replaceWhere` with 10 rows of day 3 mixed in: `DELTA_REPLACE_WHERE_MISMATCH.INVARIANT_VIOLATION`, table unchanged.
* `INSERT INTO ... REPLACE WHERE` twice for day 3: 11,173 rows once.
* Two appends with the same `txnAppId` / `txnVersion`: 1 commit, 10,565 rows.

## 5. Reproduce
Cells 2-6 in order (cell 3 recreates the table).

## 6. Measure (serverless, 23 Dec 2026)
| Metric | Before | After |
| --- | --- | --- |
| day 2 events after a retry: append vs replaceWhere | 240,000 | 120,000 |
| commits for the same batch sent twice: plain vs txnVersion | 2 | 1 |

## 7. Production checklist
* Parameterize tasks by run date (`{{job.start_time.iso_date}}` or a job parameter) and write only that slice with replaceWhere.
* Silver upserts with MERGE + deduped source (lab 15); SCD2 with hash (lab 19).
* `foreachBatch`: use `txnAppId` = stable query name and `txnVersion = batchId`.
* Side effects outside Delta (API calls, emails, files) need their own idempotency key.
* Test: run every task twice in CI and compare row counts (pipeline/11_cicd).

## 8. Common mistakes
* `mode("overwrite")` without replaceWhere -> wipes the whole table.
* replaceWhere predicate on a different column than the data you write.
* Using `current_date()` inside the job instead of the run date -> a retry after midnight writes the wrong day.
* Changing `txnAppId` between runs (e.g. including a run id) -> no protection.

## 9. Interview questions
1. **What is idempotency in a data pipeline?** Rerun-safe: same input, same output.
2. **How do you make a daily load idempotent?** replaceWhere on the run date or MERGE on keys.
3. **What protects replaceWhere from overwriting other partitions?** The invariant check: rows outside the predicate fail the write.
4. **How do you make foreachBatch exactly-once?** txnAppId + txnVersion = batchId, or MERGE.
5. **When is a repair run safe?** Only when every rerun task writes idempotently (MERGE / replaceWhere); check each AutoPulse task's write pattern (pipeline/03-05).

## 10. My notes
* My prediction:
* Day 2 events after retry:
* My 3-line interview answer:
