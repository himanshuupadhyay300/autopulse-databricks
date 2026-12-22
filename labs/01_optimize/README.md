# Lab 01: OPTIMIZE (small-file compaction)

Notebook: `lab_01_optimize` | Compute: serverless or `carsync_cluster` | Time: ~10 min | Week 3 of `docs/learning_plan.md`

## 1. Concept
`OPTIMIZE` rewrites many small Parquet files of a Delta table into fewer large files (target ~1 GB, smaller on small tables) in one atomic commit. Data does not change, only the physical layout.

## 2. Problem it solves (production symptom)
* A simple `SELECT ... GROUP BY` on a modest table is slow, and the Spark UI shows **hundreds or thousands of tasks** each reading a few KB.
* Query Profile *Scan* node: **files read** is very high compared with **bytes read**.
* Typical causes in AutoPulse: telematics stream with a short trigger, 24 hourly sales files per day, `repartition(1000)` before a write, many small MERGE commits.

## 3. Fix in one line
`OPTIMIZE autopulse_dev.lab.l01_telematics` (plus auto compaction / optimized writes or predictive optimization so it stays fixed).

## 4. Why it happens (internals)
* Every write adds at least one file per writing task. 40 appends x 8 tasks = 320 files.
* Each file costs: one object-store LIST/GET, one Parquet footer read, one task (or a slice of one), one entry in the Delta log.
* `OPTIMIZE` = bin-packing: it reads small files, writes large ones, and commits `remove` actions for old files plus `add` actions for new ones. Old files stay on storage until `VACUUM` (lab 03), which is why time travel still works.
* It is **idempotent**: files already near the target size are skipped, so a second OPTIMIZE rewrites nothing.
* Auto compaction (`delta.autoOptimize.autoCompact`) runs a small OPTIMIZE after a write when a partition has many small files. Optimized writes (`delta.autoOptimize.optimizeWrite`) shuffle before the write so fewer files are created. Unity Catalog managed tables can get both through predictive optimization (lab 28).

## 5. Reproduce (on AutoPulse data)
1. Run cell *2. Build the problem*: 600k telematics rows written as 40 appends x 8 files.
2. Cell *3*: time a group-by and count the files the query must open.
3. Cell *4*: `OPTIMIZE`, read `numRemovedFiles` / `numAddedFiles` from `DESCRIBE HISTORY`.
4. Cell *5*: same query again, plus time-travel proof that the row count did not change.
5. Cell *7 Break it*: second OPTIMIZE (0 files rewritten); 10 appends with `repartition(8)` vs `coalesce(1)` (prevention at the source); turn on auto compaction and read history. Auto compaction is threshold based (about 50 small files) so it may not fire in a short lab: append 60 small batches as an exercise and look for an OPTIMIZE row with `auto = true`.

## 6. Measure (where to look)
| Metric | Where | Before | After |
| --- | --- | --- | --- |
| Files in table | `DESCRIBE DETAIL` -> `numFiles` | ~320 | 1-2 |
| Avg file size | `sizeInBytes / numFiles` | ~75 KB | ~24 MB |
| Files read by the query | Query Profile -> Scan node -> *files read* (Spark UI: SQL tab -> Scan -> *number of files read*) | ~320 | 1-2 |
| Tasks in scan stage | Spark UI -> Stages | many | few |
| Query seconds | cell output / `ops.lab_metrics` | slow | faster |

Note: with only 24 MB the time gain is modest (often 1.5-3x). The file count is the real signal; at 100 GB the same pattern costs minutes.

## 7. Production checklist
* Turn on predictive optimization for UC managed tables, or schedule `OPTIMIZE` daily for big tables written often.
* Streaming / frequent MERGE targets: enable auto compaction and optimized writes.
* Do not `repartition(n)` with a large n before writing small data.
* Run OPTIMIZE when no heavy writer runs on the same files to avoid conflicts (lab 25).
* Combine with clustering: `OPTIMIZE t` on a liquid-clustered table also clusters (lab 17); `OPTIMIZE t ZORDER BY (c)` on non-clustered tables (lab 02).
* `VACUUM` later to actually delete the replaced files (lab 03).

## 8. Common mistakes
* Thinking OPTIMIZE deletes old files (it does not; VACUUM does).
* Running OPTIMIZE after every micro-batch (expensive; use auto compaction instead).
* Judging by query time on a tiny table instead of files read / tasks.
* Forgetting that OPTIMIZE creates a new table version (it appears in history, can be time-traveled).

## 9. Interview questions
1. **Why are small files bad?** Each file adds metadata and open/read overhead and usually one task, so scans spend more time on overhead than on reading data; the Delta log also grows.
2. **What does OPTIMIZE do in the Delta log?** One commit with `remove` actions for the small files and `add` actions for the compacted files (`dataChange=false`), so readers and streams do not see new data.
3. **How do you prevent small files instead of fixing them?** Optimized writes, auto compaction, predictive optimization, sensible streaming trigger intervals, avoiding large `repartition` before writes.

## 10. My notes
* My prediction:
* Files before/after, seconds before/after (from my run):
* What I saw in Query Profile / Spark UI:
* My 3-line interview answer:
