# Lab 26 Spill and memory: saved results

Run: 23 Dec 2026, 04:44 UTC | Compute: carsync_cluster (Standard_D4ds_v5: 4 vCPU, 16 GB, single node, Standard runtime) | All checks: PASS
This lab is a Spark UI exercise: spill numbers are NOT in these results, read them in the Spark UI (README section 10). Concepts and the 3 options: `README.md`.

## What these results prove
| Result | Meaning |
| --- | --- |
| l26_wide: 4,800,000 rows, 334 MB on disk | input for the sort test |
| 1 partition 8.67s vs 32 partitions 10.44s (this run) | 32 partitions was slower this time |
| earlier runs 8.30 vs 8.44s and 15.81 vs 10.43s | no stable difference -> evidence that the 16 GB node holds this sort in memory with little or no spill; extra tasks only add overhead on 4 cores |
| rows after sort 4,800,000 | the sort lost nothing |
| driver killed by a window on partitionBy(event_date) | the real memory incident of this lab (README section 6), not re-run |

Conclusion for revision: "more partitions" fixes spill only when there IS spill. If the data fits in memory, more partitions just add scheduling overhead. Always check the Spill columns before tuning.

## Cell outputs (exact)
### 2. Build the wide table
```
autopulse_dev.lab.l26_wide: 4,800,000 rows, 334.39 MB on disk
```
### 3. Memory pressure: sort in 1 partition
```
sort 4.8M rows in 1 partition: 8.67s
NOW open Spark UI -> Jobs -> last job -> the sort stage -> Summary Metrics. Note: Spill (Memory), Spill (Disk), Peak Execution Memory.
```
### 4. Fix: spread over 32 partitions
```
sort 4.8M rows in 32 partitions: 10.44s
1 partition 8.67s vs 32 partitions 10.44s | rows after sort: 4,800,000
Each task now holds 1/32 of the data: less memory per task, so less (or no) spill, and 4 cores work in parallel.
```
### 7. Check and log
```
PASS: sort kept all 4,800,000 rows
PASS: both sorts completed (spill, if any, slowed them down but did not fail them)
```

## All runs in autopulse_dev.ops.lab_metrics
| scenario | metric | before (1 partition) | after (32 partitions) | unit | measured_at (UTC) |
| --- | --- | --- | --- | --- | --- |
| sort 4.8M wide rows | query_seconds | 8.304 | 8.444 | seconds | 2026-12-23 04:24 |
| sort 4.8M wide rows | query_seconds | 8.67 | 10.442 | seconds | 2026-12-23 04:44 |

Not in lab_metrics (prototype runs while building): 15.81s vs 10.43s on the same table; 19.2M rows 110.1s vs 106.2s (16 partitions).

## Cross-links for revision
* Lab 04 skew: one huge partition = the usual real-world cause of spill.
* Lab 07 caching: cached data uses the same unified memory.
* Lab 10 AQE: advisory partition size controls data per task after shuffles.

## My revision notes (fill from the Spark UI)
| Metric | 1 partition | 32 partitions |
| --- | --- | --- |
| Spill (Memory) | | |
| Spill (Disk) | | |
| Peak Execution Memory | | |
