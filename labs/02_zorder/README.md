# Lab 02: ZORDER (data skipping)

Notebook: `lab_02_zorder` | Compute: serverless or `carsync_cluster` | Time: ~8 min | Week 3

## 1. Concept
`OPTIMIZE t ZORDER BY (col)` rewrites files so rows with similar values of `col` sit in the same files. Delta stores min/max per column per file in the log, so a filter on `col` can skip every file whose range does not contain the value (**data skipping**).

## 2. Problem it solves
* Point lookups (`WHERE vin = '...'`) or narrow ranges are slow on a big table, and Query Profile shows **files pruned = 0** (almost all files read).
* Typical AutoPulse case: support team looks up one vehicle's telematics; data arrives ordered by time, so every file contains almost every VIN.

## 3. Fix in one line
`OPTIMIZE autopulse_dev.lab.l02_telematics ZORDER BY (vin)` (on new tables prefer liquid clustering, lab 17).

## 4. Why it happens (internals)
* Delta collects min/max/null-count statistics for the first 32 columns (`delta.dataSkippingNumIndexedCols`) of each file at write time.
* Random or time-ordered layout -> every file's [min, max] of `vin` spans almost the whole VIN range -> no file can be skipped.
* ZORDER sorts data along a Z-order (Morton) curve on the chosen columns, then splits it into files, so each file covers a narrow range. With one column it is effectively a sort; with 2-4 columns it keeps locality on all of them (each one less than a single-column sort).
* Skipping only works when the filter is on the **raw column**: `upper(vin) = X` or `cast(vin as int)` cannot use the stats.
* ZORDER is not incremental: each run rewrites the files it touches; new appended data is not z-ordered until the next run.

## 5. Reproduce
1. Cell 2: copy 600k telematics rows into 32 random files (`repartition(32)`), target file size 2 MB.
2. Cell 3: files scanned for one VIN (expect ~27-32 of 32) and the per-file min/max table.
3. Cell 4: `OPTIMIZE ZORDER BY (vin)`; read `numFilesRemoved`, `numFilesAdded`, `zOrderStats`.
4. Cell 5: files scanned again (expect 1) and the new narrow min/max ranges.
5. Cell 7 Break it: `upper(vin)` (skipping lost), `fault_code` filter (no skipping), range on `vin` (still skips).

## 6. Measure
| Metric | Where | Before | After (my run) |
| --- | --- | --- | --- |
| Files scanned for one VIN | `df.inputFiles()` / Query Profile *files read*, *files pruned* | 27 of 32 | 1 of 13 |
| Per-file VIN range | min/max table in cells 3 and 5 | whole range | narrow, ordered |
| Lookup seconds | `ops.lab_metrics` | 0.51 s | 0.46 s |

Time gain is small on 26 MB; files scanned is the number to quote. On a 1 TB table, 1 file instead of 30,000 is minutes vs seconds.

## 7. Production checklist
* Z-order on 1-3 high-cardinality columns that appear in `WHERE`/join filters (vin, customer_id), not on low-cardinality ones (use partitioning or nothing).
* Keep the column within the first 32 columns, or raise `delta.dataSkippingNumIndexedCols`.
* Schedule ZORDER after big loads; it is expensive (full rewrite of the touched files).
* New tables: use liquid clustering (`CLUSTER BY`), which is incremental and lets you change keys (lab 17). Liquid clustering and ZORDER cannot be combined.
* Teach analysts to filter on raw columns (lab RCA case 06).

## 8. Common mistakes
* ZORDER on a partition column (pointless; partitions already prune).
* Too many ZORDER columns: locality on each one becomes weak.
* Expecting time gains on tiny tables; measure files and bytes read instead.
* Wrapping the column in a function in the filter.

## 9. Interview questions
1. **How does data skipping work in Delta?** Each file has min/max stats in the Delta log; the planner compares the filter with those ranges and reads only files that can contain matches.
2. **ZORDER vs partitioning?** Partitioning = separate folders on a low-cardinality column, pruned by folder; ZORDER = ordering inside files on high-cardinality columns, pruned by stats. They can be combined (ZORDER within partitions).
3. **ZORDER vs liquid clustering?** ZORDER is a full rewrite each time and keys are fixed per run; liquid clustering is incremental, keys are table metadata and can change without rewriting all data. Use liquid clustering on new tables.

## 10. My notes
* My prediction:
* Files scanned before/after (my run):
* What I saw in Query Profile (files read / pruned):
* My 3-line interview answer:
