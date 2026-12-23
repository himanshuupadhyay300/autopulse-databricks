# Lab 26: Spill and memory

Notebook: `lab_26_spill_memory` | Compute: **carsync_cluster** (classic, Spark UI needed) | Time: ~10 min | Week 2
**Type: Spark UI exercise** (the notebook cannot read spill metrics on this setup; you read them in the UI)

## 1. Concept
* Each task gets a share of **execution memory** (unified memory = `spark.memory.fraction` 0.6 of the JVM heap minus 300 MB, shared by execution and storage/cache) for sort buffers, hash tables (joins, aggregations) and window buffers.
* **Spill**: when a buffer is full, Spark sorts what it has, writes it to local disk as a temporary file, frees memory, continues, and at the end merges the files from disk. The job survives, but disk I/O + serialization make it slow.
* **OOM**: memory runs out where spilling is not possible (one giant row or group, `collect()` / `toPandas()` to the driver, a broadcast too big, Python UDF memory). The executor or the driver dies.

### Example in AutoPulse terms
A task with ~2 GB execution memory must sort 10 GB of telematics for one partition:
1. It fills 2 GB, sorts it, writes it to disk (spill #1), repeats about 5 times.
2. It reads the 5 sorted files back and merges them.
3. The stage takes 10 min instead of 1. Spark UI: `Spill (Memory) 20 GB`, `Spill (Disk) 6 GB` (memory size is bigger: deserialized objects vs compressed bytes on disk).
Fix: more partitions (each task gets 10 GB / N), remove skew (lab 04), filter/select columns earlier, or a node type with more memory per core.

## 2. Problem it solves / production symptoms
* Stage much slower than its input size suggests; Summary Metrics show non-zero `Spill (Memory)` / `Spill (Disk)`.
* Spill only in a few tasks -> skew (lab 04). Spill in all tasks -> too few partitions or too little memory per core.
* `ExecutorLostFailure ... exceeding memory limits`, `java.lang.OutOfMemoryError`, `The spark driver has been killed unexpectedly`.

## 3. Fix in one line
Give each task less data (more shuffle partitions / AQE advisory size, fix skew, prune columns early) before you give the cluster more memory; never `collect()` big data to the driver.

## 4. Why it happens (internals)
* Sort (`UnsafeExternalSorter`), aggregation (`UnsafeFixedWidthAggregationMap` falls back to sort-based) and window buffers all spill when execution memory is exhausted.
* Data per task = shuffle data / number of partitions. 1 partition = all data in one task = maximum memory pressure, 1 core busy.
* Memory per task ~= executor execution memory / cores. More cores per executor with the same RAM = less memory per task.
* Single-node cluster (`carsync_cluster`, Standard_D4ds_v5: 4 vCPU, 16 GB, `local[*, 4]`): driver and executor are the same JVM. An executor-side memory problem kills the **driver**, restarts the cluster and wipes the state of every attached notebook.

## 5. Reproduce
1. Cell 2: build `lab.l26_wide`: 600k events x 8 copies + a 128-char hash = 4,800,000 rows, 334 MB on disk.
2. Cell 3: AQE off, sort in 1 partition. Open the Spark UI stage page.
3. Cell 4: same sort in 32 partitions. Compare.
4. Cell 6 (read only): the window query that killed the driver while building this lab.

## 6. Measure (my runs, carsync_cluster, Standard runtime, no Photon)
| Run | Sort in 1 partition | Sort in 32 partitions |
| --- | --- | --- |
| Prototype run | 15.81 s | 10.43 s |
| Notebook run | 8.30 s | 8.44 s |
| Earlier test: 19.2M rows with 2 hash columns (sort + hashing) | 110.1 s | 106.2 s (16 partitions) |

Spill (Memory/Disk): **not measured by code**, read it yourself in the Spark UI and write it in section 10.
Reading: the timings are not consistent between runs, and the 19.2M-row test showed almost no difference. That is the evidence that this node has enough memory for these sizes, so there is probably little or no spill. The lab still teaches where to look and how to reason; real spill needs option 3 below.

### Incident while building this lab (real)
A window over `partitionBy("event_date")` (5 dates -> ~960k wide rows per window partition) with `lag` plus a 1000-row sliding `sum` on `l26_wide` killed the driver: *"The spark driver has been killed unexpectedly and is restarting. This is likely because it ran out of memory"*. The cluster restarted and all notebooks attached to it lost their variables. Not proven which expression was the trigger. Lesson: low-cardinality window partitions + big frames are an OOM risk, and single-node clusters turn an executor problem into a driver crash.

## 7. How this lab can be run: the 3 options and the decision

### Option 1: Spark UI exercise (chosen)
* **What**: the notebook creates memory pressure (1 partition) and the fix (32 partitions); you read Spill (Memory), Spill (Disk), Peak Execution Memory in the Spark UI; checks only confirm row counts.
* **Pros**: no new cost; teaches the skill interviews ask about ("where do you see spill?"); same notebook works on any cluster.
* **Cons**: on carsync_cluster you will probably see 0 or very little spill, and the notebook cannot prove it either way.
* **Example**: you open Stages -> sort stage of cell 3 -> Summary Metrics; Spill columns show 0 -> conclusion "no spill, 16 GB node is enough for 4.8M rows".

### Option 2: Skip the lab
* **What**: move on to Delta labs, come back later.
* **Pros**: no time spent on a lab that cannot show its main effect.
* **Cons**: spill/OOM is a top interview topic; no notes for it. Not chosen.

### Option 3: Small-memory cluster (later, to see real spill)
* **What**: create a temporary cluster with little memory per core, run this same notebook, read the UI.
* **Suggested config**: single node, smallest memory-per-core type available (e.g. an `F`-series compute-optimized node: 2 GB per core), Standard runtime (Photon off, so classic Spark spill metrics show), auto-termination 15-20 min. Optional: increase the copies in cell 2 from 8 to 32.
* **Pros**: real `Spill (Memory)` / `Spill (Disk)` numbers and a visible slowdown; best evidence for interviews ("I saw X GB spill and fixed it by...").
* **Cons**: extra cost (small, minutes of a small VM); creating clusters may need permission; still must be read in the UI.
* **Example of what you would expect**: 1 partition -> Spill (Disk) in GBs and a slower stage; 32 partitions -> 0 spill.

### Conclusion / my suggestion
Use **option 1 now** (done), and do **option 3 once** later when you want hard numbers, ideally together with lab 04 (skew) because skew is the most common real cause of spill. Do not use carsync_cluster for heavy memory experiments: it is single node, so any OOM restarts it for every notebook attached.

## 8. Production checklist
* Stage page Summary Metrics: Spill columns, Peak Execution Memory, max vs median duration.
* All tasks spill -> more partitions / AQE advisory size / bigger memory-per-core nodes. Few tasks spill -> skew fix.
* Select only needed columns before wide shuffles; avoid huge strings/arrays in shuffles.
* Window functions: partition by high-cardinality keys, keep frames bounded and small.
* No `collect()`/`toPandas()` on big data; increase driver memory only for legitimate driver work.
* Use multi-node or job clusters for heavy work; single-node clusters only for development.

## 9. Interview questions
1. **What is spill and where do you see it?** Execution memory overflow written to local disk; Spark UI stage Summary Metrics `Spill (Memory)` / `Spill (Disk)`, Query Profile on Databricks SQL/serverless.
2. **How do you fix spill?** Less data per task (more partitions, fix skew, prune columns/rows early), then more memory per core (node type), AQE on.
3. **Spill vs OOM?** Spill is the graceful fallback (slow but succeeds); OOM happens when data cannot be spilled (one giant group/row, driver collect, oversized broadcast, Python memory) and kills an executor or the driver.

## 10. My notes
| Metric | Cell 3 (1 partition) | Cell 4 (32 partitions) |
| --- | --- | --- |
| Spill (Memory) | | |
| Spill (Disk) | | |
| Peak Execution Memory | | |
| Duration max / median | | |

* My prediction:
* What I saw:
* If I did option 3: node type, spill numbers:
* My 3-line interview answer:
