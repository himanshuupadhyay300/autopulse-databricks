# Lab 03: VACUUM

Notebook: `lab_03_vacuum` | Compute: **carsync_cluster** (classic) | Time: ~8 min | Week 3 (Delta internals)

## 1. Concept
* Delta never changes a parquet file in place. UPDATE, DELETE, MERGE, overwrite and OPTIMIZE write **new** files and mark the old ones as `remove` in the transaction log. The old files stay on storage so older versions (time travel, CDF, slow streaming readers) can still read them.
* `VACUUM table [RETAIN n HOURS]` deletes files that **no version inside the retention window needs**, plus files that were never committed (failed writes).
* Default retention: `delta.deletedFileRetentionDuration = 7 days`. Log history is kept separately: `delta.logRetentionDuration = 30 days`.
* VACUUM only deletes data files. It does not touch the `_delta_log`, does not compact files and does not change the current version.

## 2. Problem it solves / production symptoms
* Storage cost grows much faster than the table: `DESCRIBE DETAIL sizeInBytes` says 50 GB but the cloud folder has 2 TB.
* Tables with frequent MERGE / UPDATE / OPTIMIZE (silver SCD2, gold facts) collect many dead files.
* The opposite incident: someone ran `VACUUM RETAIN 0 HOURS` to save money and now time-travel audits, `RESTORE`, CDF readers and lagging streams fail with `FileNotFoundException` / `DELTA_FILE_NOT_FOUND`.

## 3. Fix in one line
Run `VACUUM` regularly with the default 7-day retention (or let predictive optimization run it on UC managed tables). Never go below the longest time any reader needs to look back.

## 4. Why it happens (internals)
* My run: 1 write (4 files) + 3 UPDATEs. Deletion vectors were off, so each UPDATE rewrote whole files. Result: 2 files in the current version, **8 removed files still on storage (78.36 MB)**. That is 4x the live data.
* `VACUUM DRY RUN` with the default retention listed **0** files: the files were removed seconds ago, and retention counts from the time of the `remove`, not from file creation.
* `RETAIN 0 HOURS` is refused (`IllegalArgumentException: Are you sure you would like to vacuum files with such a low retention period?`) until `spark.databricks.delta.retentionDurationCheck.enabled = false`.
* VACUUM writes two history rows. `VACUUM START` has `numFilesToDelete = 8`, `sizeOfDataToDelete = 82169044`. `VACUUM END` has `numDeletedFiles = 8`, `status = COMPLETED`.
* After VACUUM the log still describes version 0, but its files are gone:
  * `SELECT count(*) ... VERSION AS OF 0` still returns 600,000. The count comes from file statistics in the log, and no parquet file is opened.
  * `SELECT sum(speed_kmph) ... VERSION AS OF 0` still worked with the **disk cache** on: the cluster's local SSD had copies of the deleted files.
  * With the disk cache off it fails: `[FAILED_READ_FILE.DBR_FILE_NOT_EXIST]`. This is what every other cluster or a restarted cluster sees.
* Deletion vectors (lab 24) change step 2. An UPDATE then marks rows as deleted instead of rewriting files, so files are only removed later by OPTIMIZE / `REORG ... APPLY (PURGE)`. VACUUM is still the step that frees the storage.
* Databricks extras: `VACUUM ... LITE` (DBR 16.1+) uses only the log to find files instead of listing the whole folder, which is faster on huge tables. Predictive optimization runs VACUUM automatically on UC managed tables.

## 5. Reproduce
1. Cell 2: write the table, run 3 UPDATEs, read the history (numRemovedFiles 4, 2, 2).
2. Cell 3: `VACUUM DRY RUN` (default) -> 0 files. Read version 0 with a real aggregation.
3. Cell 4: `RETAIN 0 HOURS DRY RUN` is refused; turn the check off; dry run lists 8 files.
4. Cell 5: VACUUM, then read VACUUM START / END.
5. Cell 6 Break it: time travel to version 0: count(*), sum with cache on, sum with cache off.

## 6. Measure (my run, carsync_cluster, 23 Dec 2026)
| Metric | Before VACUUM | After VACUUM |
| --- | --- | --- |
| Data files on storage | 10 (2 current + 8 removed) | 2 |
| Removed data on storage | 78.36 MB | 0 MB |
| Default `DRY RUN` (7 days) | 0 files | - |
| `RETAIN 0 HOURS DRY RUN` | 8 files | 0 files |
| VACUUM time | - | 18.6-19.8 s (it lists the folder) |
| `count(*) VERSION AS OF 0` | 600,000 | 600,000 (log only) |
| `sum(...) VERSION AS OF 0`, disk cache off | 36,510,690.6 | FAILED: DBR_FILE_NOT_EXIST |

## 7. Production checklist
* Schedule VACUUM (weekly is common) or enable predictive optimization; check `DESCRIBE HISTORY` for VACUUM END rows.
* Set retention per table from the readers' needs: `ALTER TABLE t SET TBLPROPERTIES ('delta.deletedFileRetentionDuration' = 'interval 14 days')` when audits need 14 days of time travel.
* Retention must be longer than the longest-running query, the slowest streaming consumer and the CDF consumer lag.
* Keep `retentionDurationCheck` on in all jobs. If you ever turn it off, do it only for one table that no one else is reading.
* Run `VACUUM ... DRY RUN` first and log the file count and size.
* Order: OPTIMIZE (creates dead files) first, VACUUM later after the retention window.

## 8. Common mistakes
* `VACUUM RETAIN 0 HOURS` to "clean up" and breaking time travel, RESTORE, CDF and streams.
* Testing whether old versions still work with `count(*)` (answered from metadata) or on the same cluster (disk cache). Test with a real column read from a fresh cluster.
* Thinking VACUUM makes queries faster: it removes files that queries no longer read. For speed use OPTIMIZE (lab 01).
* Expecting VACUUM to shrink `_delta_log` (log cleanup happens at checkpoints after `logRetentionDuration`).

## 9. Interview questions
1. **What does VACUUM do and what is the default retention?** It deletes data files that no table version within the retention period references, plus uncommitted files. The default is 7 days (`delta.deletedFileRetentionDuration`).
2. **What breaks if you VACUUM with a very short retention?** Time travel and RESTORE to older versions, CDF reads of old versions, streaming readers that are behind, and long-running queries that still read a removed file. They fail with file-not-found.
3. **The table is 50 GB but storage is 2 TB. Why, and what do you do?** Frequent MERGE / UPDATE / OPTIMIZE leave removed files on storage. Check `DESCRIBE HISTORY` for VACUUM. Schedule VACUUM with a retention that fits the readers, or enable predictive optimization, and use deletion vectors to cut rewrites.
4. **Does VACUUM change the current data?** No. The current version only references live files; VACUUM deletes only files the current version (and versions in the window) do not need.

## 10. My notes
* My prediction:
* Files removed / deleted and MB (my run):
* Error text I saw in the Spark UI for the failed time-travel read:
* My 3-line interview answer:
