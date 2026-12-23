# Lab 13: the Delta transaction log

Notebook: `lab_13_delta_log` | Compute: serverless or carsync_cluster | Time: ~5 min | Week 3 (Delta internals)

## 1. Concept
* A Delta table = parquet data files + `_delta_log/`. Every commit writes one file `NNNNNNNNNNNNNNNNNNNN.json` (20-digit version). Each line is one **action**:
  * `commitInfo`: who, when, which operation, operationMetrics (what `DESCRIBE HISTORY` shows)
  * `protocol`: min reader / writer version and table features (e.g. `deletionVectors`)
  * `metaData`: table id, schema, partition columns, table properties
  * `add` / `remove`: a data file enters / leaves the table. `add` carries `stats` (numRecords, min, max, nullCount per column) and optional `deletionVector`
* The current table (snapshot) = replay all actions in order. A **checkpoint** (`N.checkpoint.parquet`, every `delta.checkpointInterval` commits) stores the whole state at version N, so readers start there. `_last_checkpoint` points to it.
* `.crc` files hold table size, file count and stats after each commit, used to validate the snapshot.
* Atomicity: a commit exists only if `N.json` was written. Two writers racing for the same N: one wins, the other retries or fails with a conflict (lab 25).

## 2. Problem it solves / production symptoms
* Explains ACID on object storage: readers never see half a write, because files not in the log are invisible.
* Explains why `count(*)` and `min`/`max` can be instant (log stats) and how data skipping works (min / max per file, lab 02).
* Symptoms when people ignore it: someone reads a Delta folder as parquet (Databricks refuses with `DELTA_INVALID_FORMAT`; open-source Spark silently returns removed and duplicate rows); someone "cleans" `_delta_log` by hand and data disappears without an error.

## 3. Fix in one line
Always go through Delta (`format("delta")`, table names, `DESCRIBE HISTORY`, `RESTORE`); read the log only to learn and debug, never edit it.

## 4. Why it happens (internals) - my run
| version | operation | protocol | metaData | add | remove |
| --- | --- | --- | --- | --- | --- |
| 0 | WRITE (create) | 1 | 1 | 2 | 0 |
| 1 | WRITE (append) | 0 | 0 | 2 | 0 |
| 2 | DELETE | 0 | 0 | 4 | 4 |
| 3 | SET TBLPROPERTIES | 0 | 1 | 0 | 0 |
| 4, 5, 6 | WRITE (append 100 rows) | 0 | 0 | 1 | 0 |
* **DELETE with deletion vectors**: 4 `remove` + 4 `add` of the *same* paths. The new `add` has a `deletionVector` (cardinality 7,345 / 7,402 / 7,345 / 7,380 = 29,472 rows) stored in 1 `.bin` file. No parquet was rewritten.
* **SET TBLPROPERTIES** writes only `metaData` (a complete new copy, not a diff).
* **Stats**: sum(numRecords) - sum(dv cardinality) over the 7 live files = 210,828 = `count(*)`. Each v0 file has min = max `event_date` = 2026-01-01, so a filter on 2026-01-02 skips it without opening it.
* **Checkpoint**: with `checkpointInterval = 5`, version 5 wrote `00000000000000000005.checkpoint.parquet` (protocol 1, metaData 1, add 6, remove 4 tombstones kept for VACUUM). Rebuilding version 6 reads 1 checkpoint + 1 JSON instead of 7 JSON files. On this serverless run no checkpoint appeared after 13 commits with the default setting, so I set the interval explicitly to make the lab repeatable.
* **Folder vs log**: 8 parquet files in the folder, 7 in the table. The extra 13.8 MB file was written at the time of the appends but is in no commit, most likely an aborted background write (for example auto compaction); it appeared in both runs. A copied parquet file is invisible too: count stays 210,828. VACUUM cleans such files after the retention period.
* **Break it**: deleting `00000000000000000006.json` (+ `.crc`) made the table silently go back to version 5 with 210,728 rows (100 rows lost), with no error. Putting the file back restored version 6.

## 5. Reproduce
1. Cell 2: 7 commits on `abfss://landing@.../autopulse/_labs/l13_delta_log` and the `_delta_log` listing.
2. Cell 3: `spark.read.json(_delta_log/*.json)` + `_metadata.file_name` -> actions per version, raw text of commit 0.
3. Cell 4: snapshot from `add` / `remove`, stats, deletion vectors.
4. Cell 5: checkpoint and `_last_checkpoint`.
5. Cell 6: folder vs table files, copied file, read-as-parquet refused.
6. Cell 7: delete the newest JSON, then repair.

## 6. Measure (serverless, 23 Dec 2026)
| Metric | Value |
| --- | --- |
| count(*) vs rows from log stats | 210,828 = 210,828 |
| rows hidden by deletion vectors vs DELETE numDeletedRows | 29,472 = 29,472 |
| log files to read for version 6 | 7 JSON without checkpoint, 2 files with it |
| parquet in folder vs in table | 8 vs 7 (+1 copied file: 9 vs 7) |
| visible rows after deleting 6.json | 210,828 -> 210,728, no error |

## 7. Production checklist
* Never delete, edit or copy files inside `_delta_log` or the table folder; use `RESTORE`, `DELETE`, `VACUUM`.
* Use `DESCRIBE HISTORY` / `DESCRIBE DETAIL` for audits; read the JSON only for debugging.
* Very frequent small commits (streaming every few seconds) grow the log: keep checkpoints on (default), `delta.logRetentionDuration` (30 days) controls old log cleanup.
* Protect storage: only Databricks (UC) should have write access to table paths; managed tables prevent direct path access.
* Upgrading `protocol` (enabling features like deletion vectors, liquid clustering) can lock out old readers: check client versions first.

## 8. Common mistakes
* Reading the table folder with `spark.read.parquet` (returns removed files and orphans on non-Databricks engines).
* Thinking `count(*)` scanned the data: it came from log stats.
* Expecting an error when the log is damaged: a missing newest commit just looks like an older table.
* Believing every UPDATE / DELETE rewrites files: with deletion vectors it adds a DV and re-adds the same path.

## 9. Interview questions
1. **How does Delta give ACID on cloud storage?** The `_delta_log`: each commit is one atomically written JSON file with add / remove actions. Readers build the snapshot from the log, so uncommitted files are invisible and concurrent writers are resolved by optimistic concurrency on the next version number.
2. **What is a checkpoint?** A parquet file with the full table state at a version, written every N commits (`delta.checkpointInterval`), so readers do not replay thousands of JSON files. `_last_checkpoint` points to the newest one.
3. **What is inside an add action?** Path, size, partition values, modification time, `dataChange`, stats (numRecords, min, max, nullCount) and optionally a deletion vector.
4. **How does time travel work?** Replay the log up to version N (or timestamp). It works as long as the JSON / checkpoint and the data files of N still exist (log retention 30 days, VACUUM retention 7 days, lab 03).
5. **Why is `SELECT count(*)` on a 1 TB Delta table instant?** It is computed from numRecords in the log (minus deletion-vector cardinality).

## 10. My notes
* My prediction:
* What surprised me in the raw JSON:
* My 3-line interview answer:
