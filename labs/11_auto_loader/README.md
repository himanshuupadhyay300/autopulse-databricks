# Lab 11: Auto Loader (cloudFiles)

Notebook: `lab_11_auto_loader` | Compute: serverless or carsync_cluster | Time: ~2 min | Week 4 (ingestion patterns)

## 1. Concept
* `spark.readStream.format("cloudFiles")` discovers new files in a folder and loads each file **exactly once**.
* **Checkpoint** (`checkpointLocation`): offsets, commits and a RocksDB list of loaded files. It is the memory of the stream: same checkpoint = incremental, new checkpoint = start from zero.
* **Schema location** (`cloudFiles.schemaLocation`): the inferred schema (`_schemas/0`, `1`, ...). `inferColumnTypes = true` gives real types instead of strings for JSON / CSV.
* `_rescued_data`: fields that do not fit the schema (unknown field, wrong type) are kept as JSON with the file path, instead of being dropped.
* `schemaEvolutionMode`: `addNewColumns` (default: stream stops on a new column, the retry adds it, lab 18), `rescue` (never change the schema, new fields go to `_rescued_data`), `failOnNewColumns`, `none`.
* `trigger(availableNow=True)`: process everything new, then stop (batch-like jobs on a schedule).

## 2. Problem it solves / production symptoms
* Listing thousands of files and keeping your own "already loaded" table by hand.
* Reloading the whole folder each run (slow, duplicates).
* Silent data loss when a source adds a field or sends a bad value.

## 3. Fix in one line
One Auto Loader stream per source folder, with its own **permanent** checkpoint and schema location; never "reset" by changing the checkpoint path.

## 4. Why it happens (internals) - my run
* Batch 1 = 5 JSON files x 1,000 rows -> run 1 loaded **5,000** rows; `cloud_files_state()` lists 5 files `INGESTED`.
* Batch 2 = 3 files -> run 2 loaded **3,000** (only the new files); run 3 with nothing new loaded **0**.
* Batch 3 (500 rows with extra `tire_pressure_kpa`) + batch 4 (1 row with `speed_kmph = "fast"`): 501 rows loaded, all 501 with `_rescued_data` (e.g. `{"tire_pressure_kpa":200.5,"_file_path":...}`), table columns unchanged (rescue mode).
* Break: new checkpoint `checkpoint_v2` on the same table -> loaded all **8,501** rows again: 17,002 rows, 8,501 duplicates.
* Fix: `INSERT OVERWRITE ... SELECT DISTINCT` -> 8,501 rows; a new checkpoint with `cloudFiles.includeExistingFiles = false` loaded 0 old rows.
* Second break found while building: a new checkpoint **and** a new schema location re-infer the schema from all files (now incl. `tire_pressure_kpa`), and the write fails with `DELTA_METADATA_MISMATCH` (UC tables do not auto-merge schema from a stream unless `mergeSchema` is set).

## 5. Reproduce
1. Cell 2: paths, `ingest()`, batch 1.
2. Cells 3-4: run 1, batch 2, rerun.
3. Cell 5: bad data.
4. Cell 6 Break it: new checkpoint.
5. Cell 7 Fix.

## 6. Measure (serverless, 23 Dec 2026)
| Metric | Before | After |
| --- | --- | --- |
| rows loaded: new checkpoint vs rerun with checkpoint | 8,501 | 0 |
| duplicate rows: after new checkpoint vs after dedupe | 8,501 | 0 |
| rows kept in `_rescued_data` (500 extra field + 1 bad type) | 501 | 501 (none lost) |

## 7. Production checklist
* Checkpoint + schema location in a governed volume / path per source (AutoPulse: `/Volumes/autopulse_dev/ops/checkpoints/bronze/<entity>` and `_schemas/<entity>`).
* Never delete or rename a checkpoint in prod; if you must, use `includeExistingFiles = false` or make the sink idempotent (MERGE on a key, lab 15 / 21).
* Alert on `_rescued_data IS NOT NULL` (lab 22 quarantine).
* Use `schemaHints` for important types, `inferColumnTypes = true` for JSON / CSV.
* Many files: file notification mode (`cloudFiles.useNotifications` / managed file events) instead of directory listing.
* `trigger(availableNow=True)` on a job schedule for batch-like ingestion; continuous trigger only when latency matters.

## 8. Common mistakes
* "Clean start" by pointing to a new checkpoint -> full reload and duplicates.
* Two streams sharing one checkpoint.
* Overwriting or renaming files in place (Auto Loader sees a new file -> duplicates, or ignores the change).
* Ignoring `_rescued_data` (bad data is kept but nobody looks at it).
* Expecting a new column to appear automatically in a UC table when the writer has no `mergeSchema`.

## 9. Interview questions
1. **How does Auto Loader know which files are new?** The checkpoint stores the discovered file list (RocksDB); `cloud_files_state(checkpoint)` shows it.
2. **What is `_rescued_data`?** A column with fields that did not match the schema (unknown, wrong type), plus the file path.
3. **What happens if you change the checkpoint location?** Every existing file is loaded again unless `includeExistingFiles = false`.
4. **availableNow vs continuous?** availableNow processes the backlog and stops (cheap, scheduled); continuous keeps the cluster running for low latency.
5. **Directory listing vs file notification?** Listing scans the folder each run; notifications use queue events and scale to millions of files.

## 10. My notes
* My prediction:
* Files tracked in my checkpoint:
* My 3-line interview answer:
