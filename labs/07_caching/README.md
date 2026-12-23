# Lab 07: Caching

Notebook: `lab_07_caching` | Compute: **carsync_cluster** (serverless does not support `cache()`/`persist()`) | Time: ~8 min | Week 2

## 1. Concept
* **Spark cache** (`df.cache()` = `persist(MEMORY_AND_DISK)`): stores the *computed* DataFrame in executor memory (spills to disk). Lazy: filled by the first action.
* **Databricks disk cache**: automatically copies remote Parquet/Delta file blocks to the worker's local SSD on read; no code; Delta-aware so it never serves stale files.

## 2. Problem it solves / production symptoms
* The same expensive DataFrame (joins, UDFs, parsing) feeds several outputs and the job recomputes it each time (lab 05: lineage is replayed per action).
* Opposite symptom: executors short on memory, spill, or evictions because many DataFrames were cached and never released.

## 3. Fix in one line
Cache only a DataFrame that is reused 2+ times in the same job and fits in memory, trigger it with one action, `unpersist()` when done; for cross-job reuse write a Delta table instead.

## 4. Why it happens (internals)
* `df.cache()` only marks the plan (my run: `is_cached = True` before any action, but nothing stored yet). The first action (`count`) builds the cache.
* Afterwards plans read through `InMemoryRelation` / `InMemoryTableScan`: the scan + join + sha2 are skipped.
* Storage level in my run: `Disk Memory Deserialized 1x Replicated` (MEMORY_AND_DISK).
* Eviction is LRU per executor; `unpersist()` releases it immediately (my run: `is_cached = False`).
* The Spark cache does not see changes made to the source table by another job: cached results can be stale. The disk cache caches immutable Delta files, so it cannot be stale.

## 5. Reproduce
1. Cell 2: 5 reports on telematics x vehicles + derived columns, no cache.
2. Cell 3: `cache()` + `count()` + same 5 reports; Spark UI Storage tab.
3. Cell 4 Break it: cache for a single use; `unpersist()`.
4. Cell 5: first vs repeated plain scan (disk cache / OS cache).

## 6. Measure (my run, carsync_cluster single node)
| Experiment | Before | After |
| --- | --- | --- |
| 5 reports | 6.04 s no cache | 3.94 s cached (+ 4.27 s to fill the cache) |
| Single report | 0.66 s no cache | 0.48 s cache + unpersist |
| Plain scan | 0.80 s first read | 0.50 s repeated read |

Honest reading of these numbers:
* The 5 cached reports were faster (3.94 vs 6.04 s), but **fill + reports = 8.21 s > 6.04 s**. With a 24 MB source the recompute is cheap and caching did not pay off end to end. It pays off when the cached DataFrame is expensive (big joins, UDFs, JSON parsing) and reused many times.
* The "single use" case was not slower in my run: earlier cells had already warmed the file and disk caches, so the comparison is not clean. Re-run cell 4 first in a fresh session to see the overhead.
* `spark.databricks.io.cache.enabled` could not be read on this standard-access cluster (IllegalArgumentException), so the cell 5 speed-up cannot be attributed to the disk cache alone.

## 7. Production checklist
* Before adding `cache()`: is the DataFrame used 2+ times? Is it expensive? Does it fit (Storage tab)?
* Always pair with `unpersist()`; do not cache inside loops.
* Prefer writing an intermediate Delta table when reuse spans jobs/tasks or when correctness on fresh data matters.
* Use disk-cache-capable instance types (local SSD) for repeated BI-style scans.

## 8. Common mistakes
* Calling `cache()` and assuming it is already filled.
* Caching the raw table read (no benefit over the disk cache) instead of the expensive derived result.
* Caching everything "to be safe" -> memory pressure, spill, GC.

## 9. Interview questions
1. **cache() vs persist()?** `cache()` = `persist()` with the default level (MEMORY_AND_DISK for DataFrames); `persist(level)` lets you choose memory only, disk only, serialized, replicated.
2. **Spark cache vs Databricks disk cache?** Spark cache stores computed DataFrames in executor memory on request; disk cache stores raw file blocks on local SSD automatically and stays consistent with Delta.
3. **When does caching hurt?** Single use, data that does not fit (eviction/spill), stale results when the source changes, and on serverless where it is not supported.

## 10. My notes
* My prediction:
* Seconds no cache / fill / cached (my run):
* Storage tab size in memory:
* My 3-line interview answer:
