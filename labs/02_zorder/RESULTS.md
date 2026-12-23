# Lab 02 ZORDER: saved results

Run: 23 Dec 2026, 04:45 UTC | Compute: serverless | All checks: PASS
Timings change from run to run; file counts are stable. Concepts: `README.md` in this folder.

## What these results prove
| Result | Meaning |
| --- | --- |
| lookup for 1 VIN scans 27 of 32 files | random layout: every file's min/max vin range covers almost everything, so stats cannot skip |
| after ZORDER BY vin: 1 of 13 files | rows are co-located by vin, each file holds a narrow vin range -> data skipping works |
| 0.32s -> 0.28s | small table, so time gain is small; files scanned is the real metric |
| `upper(vin) = X` -> 13 files | a function on the column defeats skipping |
| `fault_code = ...` -> 13 files | ZORDER helps only the columns you ordered by |
| `vin BETWEEN ...` -> 1 file | range filters also benefit |

Look at the min_vin/max_vin tables: before, almost every file has min 1APEE19C000000001 and max 1APXH26S...; after, ranges do not overlap.

## Cell outputs (exact, file tables shortened to 3 rows)
### 2. Build: random layout
```
files 32 | size 26.67 MB | lookup vin 1APEE19C000000001
```
### 3. Before: files scanned
```
point lookup before: 0.32s
files scanned for one VIN: 27 of 32
| file | min_vin | max_vin | rows |
| part-00000-... | 1APEE19C000000215 | 1APXH26S000012279 | 18750 |
| part-00001-... | 1APEE19C000000001 | 1APXH26S000012336 | 18750 |
| part-00002-... | 1APEE19C000000001 | 1APXH26S000012372 | 18750 |
```
### 4. Fix: OPTIMIZE ZORDER BY (vin)
```
removed 32 files, added 13; zOrderStats: strategyName='minCubeSize(107374182400)', inputOtherFiles num=32 size=27961089, numOutputCubes=1
```
### 5. After: files scanned
```
point lookup after: 0.28s
files scanned for one VIN: 1 of 13
| file | min_vin | max_vin | rows |
| part-00000-... | 1APEE19C000000001 | 1APEE22C000001763 | 47003 |
| part-00001-... | 1APEE22C000001895 | 1APEE24S000003969 | 44560 |
| part-00002-... | 1APEE24S000003969 | 1APME20P000000769 | 50514 |
```
### 7. Break it
```
WHERE upper(vin) = X  -> 13 files (skipping lost)
WHERE fault_code = 'P0301' -> 13 files (no co-location on fault_code)
WHERE vin BETWEEN ... -> 1 files
```
### 8. Check and log
```
PASS: problem reproduced: lookup scanned 27 of 32 files
PASS: ZORDER skipping: lookup scans 1 file(s)
PASS: function on column defeats skipping (13 files)
```

## All runs in autopulse_dev.ops.lab_metrics
| scenario | metric | before | after | unit | measured_at (UTC) |
| --- | --- | --- | --- | --- | --- |
| vin point lookup | files_scanned | 27 | 1 | files | 2026-12-22 14:55 |
| vin point lookup | query_seconds | 0.515 | 0.457 | seconds | 2026-12-22 14:55 |
| vin point lookup | files_scanned | 27 | 1 | files | 2026-12-23 04:45 |
| vin point lookup | query_seconds | 0.322 | 0.284 | seconds | 2026-12-23 04:45 |

## Cross-links for revision
* Lab 06: partition pruning skips whole folders; ZORDER skips files inside the table using min/max stats.
* Lab 17 (to build): liquid clustering is the modern replacement for ZORDER + partitioning.

## My revision notes
* 
