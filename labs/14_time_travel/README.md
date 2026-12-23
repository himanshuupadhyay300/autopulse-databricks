# Lab 14: Time travel and RESTORE

Notebook: `lab_14_time_travel` | Compute: serverless or carsync_cluster | Time: ~5 min | Week 3 (Delta internals)

## 1. Concept
* Every Delta commit is a version. You can query an old one with `SELECT ... FROM t VERSION AS OF n` / `TIMESTAMP AS OF 'ts'` (or `spark.read.option("versionAsOf", n)`).
* `RESTORE TABLE t TO VERSION AS OF n` makes the current table look like version n. It writes a **new** version; history is not deleted, so you can restore forward again.
* `TIMESTAMP AS OF` picks the latest version committed at or before that time.
* How far back you can go: `delta.logRetentionDuration` (default 30 days, the log) and `delta.deletedFileRetentionDuration` (default 7 days, the data files VACUUM may delete, lab 03).

## 2. Problem it solves / production symptoms
* A buggy job wrote wrong values or deleted rows: you need to see the old data, find what changed and undo it.
* Audits: "what did this table look like at month-end?"
* Reproducing a model training set or a report from a past date.

## 3. Fix in one line
Use `RESTORE` only when you want to undo **everything** after a version; when good data arrived after the bug, repair just the damaged rows with `MERGE ... USING (t VERSION AS OF n)`.

## 4. Why it happens (internals) - my run
* v0 create (2 days, 240,000 rows), v1 bug `UPDATE speed_kmph = 0` for 2026-01-01 (numUpdatedRows 120,000), v2 good append of 2026-01-03 (120,000 rows).
* `VERSION AS OF 0` still showed the old speeds (sum 7,304,891.2 for the bad day), because v1 wrote new files and the log for v0 still points to the old ones.
* Diff v0 vs v1 joined on `event_id`: **104,277** rows really changed. The other 15,723 updated rows already had speed 0.
* `RESTORE TO VERSION AS OF 0` removed the bug **and** the 120,000 good rows of v2 (360,000 -> 240,000). It was version 4, not a deletion of history.
* `RESTORE TO VERSION AS OF 2` (forward) brought the append back, then `MERGE` from v0 repaired exactly 104,277 rows. Final: 360,000 rows, bad-day sum 7,304,891.2 again.
* RESTORE does not copy data: it re-adds the old files to the log (metrics `num_restored_files`, `num_removed_files`).
* Surprise: an `OPTIMIZE` with `auto = true` (auto compaction / predictive optimization) appeared as version 3 between my commits, and again after the MERGE. Version numbers are not only yours: look up the version you need in `DESCRIBE HISTORY` instead of counting your own writes.
* Out of range: `VERSION AS OF 99` -> `DELTA_VERSION_NOT_FOUND ... Available versions: [0, 6]`; `TIMESTAMP AS OF '2020-01-01'` -> `DELTA_TIMESTAMP_EARLIER_THAN_COMMIT_RETENTION`.

## 5. Reproduce
1. Cell 2: create, buggy UPDATE, good append; history.
2. Cell 3: state of versions 0, 1, 2 and `TIMESTAMP AS OF`.
3. Cell 4: join v0 with v1 to list damaged rows.
4. Cell 5 Break it: RESTORE to v0.
5. Cell 6 Fix: RESTORE to v2 + MERGE from v0.
6. Cell 7: out-of-range errors and retention settings.

## 6. Measure (serverless, 23 Dec 2026)
| Step | Rows | Bad-day speed sum |
| --- | --- | --- |
| v0 (before bug) | 240,000 | 7,304,891.2 |
| v1 (bug) | 240,000 | 0.0 |
| v2 (good append) | 360,000 | 0.0 |
| RESTORE to v0 (break) | 240,000 | 7,304,891.2 (append lost) |
| RESTORE to v2 + MERGE from v0 (fix) | 360,000 | 7,304,891.2 |

## 7. Production checklist
* Before any fix, record the bad version and the last good version from `DESCRIBE HISTORY`.
* Diff versions first (join on the key) to size the damage.
* Whole bad run, nothing good after it: `RESTORE`. Good data after the bug: MERGE from the old version.
* Downstream: a RESTORE is a change too. Streaming readers of the table fail or need `ignoreChanges` / `skipChangeCommits`; CDF readers see the restore as changes.
* Set retention per table to the audit need (for example `delta.logRetentionDuration = 'interval 90 days'` and the matching `deletedFileRetentionDuration`), and never VACUUM below it.
* Grants: RESTORE needs MODIFY on the table.

## 8. Common mistakes
* RESTORE to the last good version and silently losing every good write after it.
* Hard-coding version numbers: background OPTIMIZE commits change them.
* Thinking time travel is a backup: after VACUUM or after log retention, old versions are gone (lab 03). For real backups use DEEP CLONE.
* Using `TIMESTAMP AS OF` with a local time zone by mistake: commit timestamps are UTC.

## 9. Interview questions
1. **A job wrote bad data yesterday. How do you recover?** Find the versions in `DESCRIBE HISTORY`, diff the bad version with the one before, then RESTORE if nothing good came after, or MERGE the old values from `VERSION AS OF n` for just the affected keys.
2. **Does RESTORE delete history?** No. It is a new commit that re-adds the files of the old version; you can restore forward again.
3. **How long can you time travel?** Until the log entries expire (`logRetentionDuration`, 30 days) or VACUUM deletes the data files (`deletedFileRetentionDuration`, 7 days), whichever comes first for that version.
4. **Is time travel a backup?** No; it lives in the same table and storage. Use DEEP CLONE to another location for backups.

## 10. My notes
* My prediction:
* Rows lost by RESTORE to v0 / rows repaired by MERGE (my run):
* My 3-line interview answer:
