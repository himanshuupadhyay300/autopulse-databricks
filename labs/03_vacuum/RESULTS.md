# Lab 03 VACUUM: results

Run: 23 Dec 2026, carsync_cluster (DBR 17.3, single node), notebook `lab_03_vacuum` top to bottom: 7 checks PASS. Explanation: [README.md](README.md). Data files (input and step outputs): [OUTPUTS.md](OUTPUTS.md).

## What the results prove
| Result | Proves |
| --- | --- |
| 2 current files, 8 removed files (78.36 MB) | UPDATE without deletion vectors rewrites files; the old ones stay on storage (4x the live data here) |
| Default `DRY RUN` = 0 files | 7-day retention counts from the time the file was removed; fresh dead files are protected |
| `RETAIN 0 HOURS` refused | Delta's safety check; it must be turned off on purpose |
| DRY RUN 8 = VACUUM START 8 = VACUUM END 8 | VACUUM deletes exactly the unreferenced files, nothing in the current version |
| `count(*) VERSION AS OF 0` = 600,000 after VACUUM | count is answered from log statistics; it does not prove the files exist |
| `sum` at version 0 OK with disk cache on, FAILED with cache off | the local SSD cache hid the deletion; other clusters get `DBR_FILE_NOT_EXIST` |
| current sum 36,510,690.6 unchanged | VACUUM never changes the current version |

## Exact cell outputs (final run, disk cache on)

### 2. Build the problem: 1 write + 3 UPDATEs
| version | operation | numFiles | numAddedFiles | numRemovedFiles | numUpdatedRows |
| --- | --- | --- | --- | --- | --- |
| 0 | CREATE TABLE AS SELECT | 4 | | | |
| 1 | SET TBLPROPERTIES | | | | |
| 2 | UPDATE | | 2 | 4 | 120000 |
| 3 | UPDATE | | 2 | 2 | 120000 |
| 4 | UPDATE | | 2 | 2 | 120000 |
```
files in current version: 2 | files removed by the UPDATEs (still on storage): 8
```

### 3. Measure: what VACUUM would delete
```
VACUUM DRY RUN with default 7-day retention lists: 0 files
sum(speed_kmph) at version 0 before VACUUM: 36,510,690.6
```

### 4. Safety check: RETAIN 0 HOURS is refused
```
refused: IllegalArgumentException - requirement failed: Are you sure you would like to vacuum files with such a low retention period? If you have
Only for this lab: turn the check off (never do this on a table other jobs are using)
VACUUM DRY RUN with 0 hours lists: 8 files
```
First 3 paths: `abfss://unity-catalog-storage@dbstoragetobbr5qhqg5hg.dfs.core.windows.net/7405614160444153/__unitystorage/catalogs/<catalog-id>/tables/<table-id>/part-0000N-<uuid>-c000.zstd.parquet` (UC managed storage, one folder per table id).

### 5. Fix: VACUUM
```
VACUUM RETAIN 0 HOURS: 18.64s
5 VACUUM START {'retentionCheckEnabled': 'false', 'defaultRetentionMillis': '604800000', 'specifiedRetentionMillis': '0'} {'numFilesToDelete': '8', 'sizeOfDataToDelete': '82169044'}
6 VACUUM END {'status': 'COMPLETED'} {'numDeletedFiles': '8', 'numVacuumedDirectories': '1'}
deleted 8 files (78.36 MB) | current version still has 2 files, 600,000 rows
```

### 6. Break it: time travel after VACUUM
```
count(*) at version 0 after VACUUM: 600,000 (metadata only, proves nothing)
sum at version 0, disk cache on : read OK (served from cache)
sum at version 0, disk cache off: FAILED -> [FAILED_READ_FILE.DBR_FILE_NOT_EXIST] Error while reading file abfss://REDACTED_CREDENTIALS(686ca54d)@dbstoragetobbr5qhqg5hg.dfs.core.windows.net/7405
current version still reads fine: 36,510,690.6
```

### 7. Check and log
```
PASS: problem reproduced: 8 unreferenced files vs 2 current files
PASS: default 7-day retention protects files removed seconds ago
PASS: RETAIN 0 HOURS refused while the safety check is on
PASS: VACUUM deleted exactly the 8 unreferenced files listed by DRY RUN
PASS: count(*) on version 0 still answers from the log (trap)
PASS: time travel to version 0 fails once the files are gone
logged 03_vacuum | unreferenced files | files_on_storage: 10 -> 2 files
logged 03_vacuum | unreferenced files | mb_deleted: 78.36 -> 0 MB
logged 03_vacuum | time travel | version0_readable: 1 -> 0 bool
```

## ops.lab_metrics history (lab = 03_vacuum)
| scenario | metric | before | after | unit | measured_at |
| --- | --- | --- | --- | --- | --- |
| unreferenced files | files_on_storage | 10 | 2 | files | 2026-12-23 05:44:56 |
| unreferenced files | mb_deleted | 78.36 | 0 | MB | 2026-12-23 05:44:57 |
| time travel | version0_readable | 1 | 0 | bool | 2026-12-23 05:44:58 |
| unreferenced files | files_on_storage | 10 | 2 | files | 2026-12-23 05:46:37 |
| unreferenced files | mb_deleted | 78.36 | 0 | MB | 2026-12-23 05:46:38 |
| time travel | version0_readable | 1 | 0 | bool | 2026-12-23 05:46:39 |

Both runs gave identical numbers. VACUUM took 19.81 s and 18.64 s.

## Surprise found while building the lab: the disk cache
On the first test run, time travel to version 0 still **worked** after VACUUM had deleted its files. The reason: Databricks disk cache (`spark.databricks.io.cache.enabled`, on by default on Dsv5 / Ddsv5 nodes with local SSD) still had copies of the parquet files on the cluster's local disk. With the cache off, the same read failed. In the first harness run the cache was already off from that test, so both reads failed. The final run (cache on) shows the difference. Lesson: verify destructive maintenance from a fresh cluster or with the cache off.

## Related labs
* [Lab 01 OPTIMIZE](../01_optimize/README.md): OPTIMIZE creates the dead files VACUUM later removes.
* [Lab 14 time travel](../14_time_travel/README.md) and [Lab 20 CDF](../20_change_data_feed/README.md): the readers VACUUM can break.
* [Lab 24 deletion vectors](../24_deletion_vectors/README.md): UPDATE without rewriting files.
* [Lab 28 predictive optimization](../28_predictive_optimization/README.md): automatic VACUUM on UC managed tables.

## Revision notes
* 
