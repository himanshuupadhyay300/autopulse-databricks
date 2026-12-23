# Lab 01 OPTIMIZE: saved results

Run: 23 Dec 2026, 04:45 UTC | Compute: serverless | All checks: PASS
Timings change from run to run; file counts and plan facts are stable. Concepts and explanations: `README.md` in this folder.

## What these results prove
| Result | Meaning |
| --- | --- |
| 40 small appends -> 320 files, avg 104 KB | small-files problem reproduced (target file size is ~128 MB-1 GB) |
| OPTIMIZE: 320 files removed, 1 added; 32.5 -> 23.38 MB | compaction rewrote the data into one file; smaller because of better compression of one big file |
| query 0.69s -> 0.57s (1.2x) | fewer files to open; small here because the table is only 24 MB. At TB scale the gain is much bigger |
| same row count before/after | OPTIMIZE never changes data, only layout |
| second OPTIMIZE: 0 added, 0 removed | OPTIMIZE is idempotent |
| repartition(8) -> 80 files vs coalesce(1) -> 10 files over 10 appends | fix the cause at the writer, not only with OPTIMIZE |

## Cell outputs (exact)
### 2. Build the problem: 40 small appends
```
rows 600,000 | files 320 | size 32.5 MB | avg 104 KB per file
```
### 3. Measure the slow state
```
query on small files: 0.69s
files the query must open: 320
```
### 4. Fix: OPTIMIZE
```
OPTIMIZE metrics (shortened): numFilesAdded=1, numFilesRemoved=320,
  filesAdded totalSize=24511828, filesRemoved min=102971 max=110832 avg=106491 totalSize=34077124,
  totalConsideredFiles=320, totalFilesSkipped=0, numTableColumnsWithStats=19
operation: OPTIMIZE
{'numRemovedFiles': '320', 'numAddedFiles': '1', 'numRemovedBytes': '34077124', 'numAddedBytes': '24511828'}
files 320 -> 1 | size 32.5 -> 23.38 MB
```
### 5. Measure the fast state
```
query after OPTIMIZE: 0.57s
speed-up: 1.2x
same row count before/after OPTIMIZE: True
```
### 7. Break it
```
second OPTIMIZE metrics: 0 added, 0 removed  (idempotent: already compacted)
files added: repartition(8) -> 80, coalesce(1) -> 10
DESCRIBE HISTORY (top): v62 SET TBLPROPERTIES | v61..v58 WRITE numFiles=1 numOutputRows=2000 (~109 KB each)
Exercise: append 60 small batches and look for an OPTIMIZE row with operationParameters.auto = true
```
### 8. Check and log
```
PASS: problem reproduced: 320 small files
PASS: OPTIMIZE compacted 320 -> 1 files
PASS: OPTIMIZE did not change the data
PASS: second OPTIMIZE rewrote nothing (idempotent)
PASS: writing fewer, larger files at the source: 10 vs 80 files added
```

## All runs in autopulse_dev.ops.lab_metrics
| scenario | metric | before | after | unit | measured_at (UTC) |
| --- | --- | --- | --- | --- | --- |
| small files | num_files | 320 | 1 | files | 2026-12-22 14:47 |
| small files | query_seconds | 0.718 | 0.616 | seconds | 2026-12-22 14:47 |
| small files | num_files | 320 | 1 | files | 2026-12-23 04:45 |
| small files | query_seconds | 0.694 | 0.569 | seconds | 2026-12-23 04:45 |

## Cross-links for revision
* Auto compaction really happened in lab 27 (`RESULTS.md` there): Databricks compacted 50 files to 2 by itself.
* ZORDER (lab 02) = OPTIMIZE + sort by column, for data skipping.

## My revision notes
* 
