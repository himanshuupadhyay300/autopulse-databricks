# Lab 06 Partitioning: saved results

Run: 23 Dec 2026, 04:47 UTC | Compute: serverless | All checks: PASS
Timings change from run to run; file counts are stable. Concepts: `README.md` in this folder.

## What these results prove
| Result | Meaning |
| --- | --- |
| one day: flat 20 of 20 files vs partitioned 1 of 5 | partition pruning: Spark reads only the `event_date=...` folder (PartitionFilters in the plan) |
| 0.43s vs 0.40s | 24 MB table, so time gain is tiny; files scanned is the metric that scales |
| partition by vin: 2000 files, avg 7 KB, write 27.2s vs 1 file 3.3s | over-partitioning on a high-cardinality column = small-files disaster |
| aggregate on vin-partitioned 0.58s vs single file 0.37s | many tiny files are slower to read, too |
| `to_date(event_ts) = ...` -> 1 of 5 files but PartitionFilters False | min/max stats skipping helped, not partition pruning |
| `date_format(event_ts) = ...` -> 5 of 5 | a string function on a non-partition column reads everything |

## Cell outputs (exact)
### 2. Build: unpartitioned vs partitioned by event_date
```
flat: 20 files | partitioned: 5 files, partitionColumns = ['event_date']
```
### 3. Measure: partition pruning
```
flat table, one day: 0.43s
partitioned table, one day: 0.40s
files scanned: flat 20 of 20 | partitioned 1 of 5
['PartitionFilters: [isnotnull(event_date#77441), (event_date#77441 = 2026-01-03)]']
```
### 4. Break it: over-partitioning by vin
```
partitioned by vin: 2000 files, avg 7 KB, write 27.2s
single file:        1 file,  0.95 MB, write 3.3s
aggregate over vin-partitioned table: 0.58s
aggregate over single-file table: 0.37s
```
### 5. Break it: filter not on the partition column
```
WHERE to_date(event_ts) = '2026-01-03' -> 1 of 5 files, PartitionFilters used: False
WHERE date_format(event_ts) = '2026-01-03' -> 5 of 5 files read
Fix: filter on event_date, or define event_date as a generated column GENERATED ALWAYS AS (CAST(event_ts AS DATE))
```
### 7. Check and log
```
PASS: partition pruning: 1 file vs 20 files
PASS: over-partitioning reproduced: 2000 files for one day
PASS: filter on event_ts is not partition pruning (only stats skipping)
PASS: string function on a non-partition column reads every partition (5)
```

## All runs in autopulse_dev.ops.lab_metrics
| scenario | metric | before | after | unit | measured_at (UTC) |
| --- | --- | --- | --- | --- | --- |
| one-day query | files_scanned | 20 | 1 | files | 2026-12-22 15:03 |
| over-partition by vin | query_seconds | 0.643 | 0.391 | seconds | 2026-12-22 15:03 |
| one-day query | files_scanned | 20 | 1 | files | 2026-12-23 04:47 |
| over-partition by vin | query_seconds | 0.583 | 0.366 | seconds | 2026-12-23 04:47 |

## Cross-links for revision
* Lab 02 ZORDER: skipping inside files with stats, the right tool for high-cardinality columns like vin.
* Lab 27: `repartition('event_date')` before a write controls files per partition folder.

## My revision notes
* 
