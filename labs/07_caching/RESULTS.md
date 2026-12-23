# Lab 07 Caching: saved results

Run: 23 Dec 2026, 04:43 UTC | Compute: carsync_cluster (classic, single node) | All checks: PASS
Timings change from run to run. Concepts: `README.md` in this folder.

## What these results prove
| Result | Meaning |
| --- | --- |
| 5 reports no cache 5.45s vs cached 3.53s | reusing a cached DataFrame avoids re-reading and re-computing it 5 times |
| fill cache 4.67s | the first action pays the cost of computing + storing; cache only pays off with 2+ reuses |
| storage level Disk Memory Deserialized 1x; InMemoryTableScan in plan | `df.cache()` = MEMORY_AND_DISK; the plan proves the cache is used |
| single report 0.49s vs cache+unpersist 0.48s | for one use, caching gives nothing |
| after unpersist is_cached False | always release memory when done |
| disk cache scan 0.87s -> 0.46s on repeat | Databricks disk cache keeps file blocks on local SSD, automatically |
| disk-cache conf not readable | `spark.databricks.io.cache.enabled` could not be read on this cluster (IllegalArgumentException); the speed-up may also come from OS/file caching |

## Cell outputs (exact)
### 2. Slow: 5 reports, no cache
```
5 reports, no cache: 5.45s
```
### 3. Fix: cache once, reuse
```
fill cache (count): 4.67s
5 reports, cached: 3.53s
storage level: Disk Memory Deserialized 1x Replicated | InMemoryRelation/TableScan in plan: True
no cache 5.45s vs fill 4.67s + cached 3.53s
Spark UI -> Storage tab: the cached DataFrame, % cached, size in memory.
```
### 4. Break it
```
single report, no cache: 0.49s
single report, cache + unpersist: 0.48s
after unpersist: is_cached = False
Rule: cache only when the same DataFrame is used 2+ times in the same job AND it fits in memory; unpersist when done.
```
### 5. Databricks disk cache
```
spark.databricks.io.cache.enabled: not readable (IllegalArgumentException)
scan, first read: 0.87s
scan, repeated read: 0.46s
| | Spark cache (df.cache) | Disk cache |
| what | computed DataFrame | raw file blocks |
| where | executor memory (+disk) | local SSD |
| trigger | explicit + action | automatic on read |
| stale data | yes, if source changed by another job | no, Delta file versions |
```
### 7. Check and log
```
PASS: cached DataFrame read through InMemoryTableScan
PASS: unpersist() released the cache
PASS: 5 cached reports faster (3.53s vs 5.45s)
```

## All runs in autopulse_dev.ops.lab_metrics
| scenario | metric | before | after | unit | measured_at (UTC) |
| --- | --- | --- | --- | --- | --- |
| 5 reports | query_seconds | 6.044 | 3.941 | seconds | 2026-12-23 03:53 |
| single report | query_seconds | 0.665 | 0.485 | seconds | 2026-12-23 03:53 |
| disk cache scan | query_seconds | 0.798 | 0.497 | seconds | 2026-12-23 03:53 |
| 5 reports | query_seconds | 5.448 | 3.529 | seconds | 2026-12-23 04:43 |
| disk cache scan | query_seconds | 0.869 | 0.457 | seconds | 2026-12-23 04:43 |
| single report | query_seconds | 0.49 | 0.478 | seconds | 2026-12-23 04:43 |

Note the 03:53 run: single report 0.665 -> 0.485 looked like a gain, the 04:43 run shows ~0. Run-to-run noise; trust the repeated pattern, not one number.

## Cross-links for revision
* Lab 05: every action re-runs the plan; caching is the classic-cluster fix, writing a table is the serverless fix.
* Lab 26: cache uses the same unified memory as execution; a big cache can cause spill.

## My revision notes
* 
