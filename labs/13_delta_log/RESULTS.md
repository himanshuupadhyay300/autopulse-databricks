# Lab 13 Delta log: results

Run: 23 Dec 2026, serverless, notebook `lab_13_delta_log` top to bottom: 9 checks PASS. Explanation: [README.md](README.md). Data files: [OUTPUTS.md](OUTPUTS.md).

## What the results prove
| Result | Proves |
| --- | --- |
| commit 0 = commitInfo + metaData + protocol + 2 add | the first commit defines schema and protocol |
| version 3 has only metaData | a property change is a full new metaData action |
| DELETE: 4 remove + 4 add of the same paths, DV rows 29,472 = numDeletedRows | deletion vectors mark rows instead of rewriting parquet |
| log stats 210,828 = count(*) | count(*) can be answered from the log |
| checkpoint 5: 1 checkpoint + 1 JSON instead of 7 JSON | checkpoints shorten snapshot reconstruction |
| 8 parquet in folder, 7 in table; copied file invisible | the log, not the folder, defines the table |
| read as parquet -> DELTA_INVALID_FORMAT | Databricks blocks the classic mistake |
| delete 6.json -> version 5, 100 rows gone, no error | the log is the single source of truth; damage is silent |

## Exact cell outputs

### 2. Build: 7 commits on a path table
```
00000000000000000000.crc                         7,763 bytes
00000000000000000000.json                        6,791 bytes
00000000000000000001.crc                        11,878 bytes
00000000000000000001.json                        4,835 bytes
00000000000000000002.crc                        12,401 bytes
00000000000000000002.json                       18,149 bytes
00000000000000000003.crc                        12,432 bytes
00000000000000000003.json                        2,429 bytes
00000000000000000004.crc                        14,449 bytes
00000000000000000004.json                        2,723 bytes
00000000000000000005.checkpoint.parquet         53,059 bytes
00000000000000000005.crc                        16,462 bytes
00000000000000000005.json                        2,723 bytes
00000000000000000006.crc                        18,475 bytes
00000000000000000006.json                        2,723 bytes
__tmp_path_dir/                                      0 bytes
_last_checkpoint                                 9,405 bytes
_last_metadata_cleanup                              42 bytes
_staged_commits/                                     0 bytes
latest version: 6 | rows: 210,828
```

### 3. Read the commits: actions per version
| version | operation | protocol | metaData | add | remove | commitInfo |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | WRITE | 1 | 1 | 2 | 0 | 1 |
| 1 | WRITE | 0 | 0 | 2 | 0 | 1 |
| 2 | DELETE | 0 | 0 | 4 | 4 | 1 |
| 3 | SET TBLPROPERTIES | 0 | 1 | 0 | 0 | 1 |
| 4 | WRITE | 0 | 0 | 1 | 0 | 1 |
| 5 | WRITE | 0 | 0 | 1 | 0 | 1 |
| 6 | WRITE | 0 | 0 | 1 | 0 | 1 |
```
{"commitInfo":{"timestamp":1798005649682,"userId":"143159167666875","userName":"shreekantmaharana30@gmail.com","operation":"WRITE","operationParameters":{"mode":"ErrorIfExists","statsOnLoad":false,"partitionBy":"[]"}, ...
{"metaData":{"id":"54b58e7a-aa16-466d-af94-aec0a8d6ff3a","format":{"provider":"parquet","options":{}},"schemaString":"{\"type\":\"struct\",\"fields\":[{\"name\":\"battery_soc_pct\", ...
{"protocol":{"minReaderVersion":3,"minWriterVersion":7,"readerFeatures":["deletionVectors"],"writerFeatures":["deletionVectors","appendOnly","invariants"]}}
```

### 4. Stats in the log (live files)
| version | size | num_records | min_date | max_date | min_speed | max_speed | dv_deleted_rows | removed_in |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | 3,995,032 | 60,000 | 2026-01-02 | 2026-01-02 | 0.0 | 140.0 | 7,402 | 2 |
| 2 | 4,012,754 | 60,000 | 2026-01-01 | 2026-01-01 | 0.0 | 140.0 | 7,345 | 2 |
| 2 | 3,989,632 | 60,000 | 2026-01-01 | 2026-01-01 | 0.0 | 140.0 | 7,345 | 2 |
| 2 | 3,997,490 | 60,000 | 2026-01-02 | 2026-01-02 | 0.0 | 140.0 | 7,380 | 2 |
| 4 | 14,902 | 100 | 2026-01-03 | 2026-01-03 | 0.0 | 135.7 | | |
| 5 | 14,902 | 100 | 2026-01-03 | 2026-01-03 | 0.0 | 135.7 | | |
| 6 | 14,902 | 100 | 2026-01-03 | 2026-01-03 | 0.0 | 135.7 | | |
```
live files from the log: 7 | rows from log stats: 210,828 | count(*): 210,828
rows hidden by deletion vectors: 29,472 | DELETE numDeletedRows: 29,472
```
(`max_speed` 140.0 is the stat of the physical file; the 29,472 rows > 120 are hidden by the deletion vectors, so the stats are no longer tight. The log records this with `tightBounds = false`.)

### 5. Checkpoint
```
checkpoint files: ['00000000000000000005.checkpoint.parquet', '_last_checkpoint']
_last_checkpoint -> {'version': 5, 'size': 12}
actions inside checkpoint 5: {'protocol': 1, 'metaData': 1, 'add': 6, 'remove': 4}
to rebuild version 6: without checkpoint read 7 JSON files; with it read 1 checkpoint + 1 JSON = 2 files
```

### 6. Files in the folder vs files in the table
```
parquet files in folder: 8 | files in the table (log): 7 | deletion-vector files: 1
after copying a file: parquet in folder 9 | table files 7 | count(*) 210,828
read as parquet -> [DELTA_INVALID_FORMAT] Incompatible format detected.
```
The 8th file (`part-00000-48b6ffe8-...parquet`, 13,798,038 bytes) was written during the appends (06:00:53) and is in no commit. Same size in both runs. Most likely an aborted background write such as auto compaction (the size fits all 210k rows in one file); not confirmed. `VACUUM DRY RUN` does not list it yet because it is younger than 7 days.

### 7. Break it: delete the newest commit file
```
after deleting 00000000000000000006.json: latest version 5, rows 210,728 (was 210,828); no error raised
Wrote 2723 bytes.
after putting the file back: latest version 6, rows 210,828
```

### 8. Check and log
```
PASS: commit 0 = commitInfo + protocol + metaData + 2 add
PASS: SET TBLPROPERTIES commit has no add/remove, only metaData
PASS: count(*) 210,828 = sum(numRecords) - deletion-vector rows from the log
PASS: DELETE wrote deletion vectors instead of new parquet files
PASS: checkpoint at version 5 shortens the snapshot rebuild
PASS: a parquet file that is not in the log is invisible
PASS: reading the Delta folder as parquet is refused
PASS: deleting the newest JSON silently rolls the table back
PASS: putting the JSON back repairs the table
logged 13_delta_log | log stats | row_count: 210828 -> 210828 rows
logged 13_delta_log | checkpoint | log_files_to_read: 7 -> 2 files
logged 13_delta_log | deleted commit json | visible_rows: 210828 -> 210728 rows
```

## Findings while building the lab
* With the default checkpoint setting, 13 commits on serverless produced no checkpoint, so the notebook sets `delta.checkpointInterval = 5`.
* Databricks refuses `spark.read.parquet` on a Delta folder, a glob (`/*.parquet`) and even a single data file inside it (`DELTA_INVALID_FORMAT`).

## Related labs
* [Lab 02 Z-ORDER](../02_zorder/README.md): uses the min / max stats shown here for data skipping.
* [Lab 03 VACUUM](../03_vacuum/README.md): deletes files that the log has removed.
* [Lab 14 time travel](../14_time_travel/README.md): replaying the log to an older version.
* [Lab 24 deletion vectors](../24_deletion_vectors/README.md) and [Lab 25 concurrency](../25_concurrency_conflicts/README.md).

## Revision notes
* 
