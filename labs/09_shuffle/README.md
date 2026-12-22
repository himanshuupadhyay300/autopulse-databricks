# Lab 09: Shuffle (wide transformations)

Notebook: `lab_09_shuffle` | Compute: serverless or `carsync_cluster` | Time: ~10 min | Week 2

## 1. Concept
A **shuffle** redistributes rows across tasks by key so that equal keys meet in one place. It is needed by wide transformations: `groupBy`, `join` (non-broadcast), `distinct`, `orderBy`, `repartition`, window functions. In the plan it appears as `Exchange` (Photon: `PhotonShuffleExchangeSink/Source`). Each shuffle ends a stage: map tasks write shuffle files, reduce tasks read them over the network.

## 2. Problem it solves / production symptoms
* Job slow with large *Shuffle Write / Shuffle Read* in the Spark UI Stages tab, or large *bytes shuffled* in Query Profile.
* Disk spill during shuffle (lab 26), one straggler task (skew, lab 04), thousands of tiny tasks (too many shuffle partitions).

## 3. Fix in one line
Shuffle less data: filter and project early, aggregate before joining when it shrinks rows, broadcast small tables, use approximate functions where exactness is not needed, let AQE size the partitions.

## 4. Why it happens (internals)
* Narrow operations (filter, select, withColumn) work inside a partition: 0 Exchange in the lab.
* `groupBy` does a **partial aggregate** before the shuffle (map-side combine) and a final one after it, so only one row per key per task is shuffled. In the lab plan: `hashpartitioning(vin, 36)` between two HashAggregates.
* `countDistinct` needs an extra aggregation level (4 Exchange in the lab plan vs 2 for `approx_count_distinct`, which merges small HyperLogLog sketches; error 3.05% in my run, default rsd 5%).
* A small table under the broadcast threshold is broadcast: no Exchange on the big side.
* `spark.sql.shuffle.partitions` sets the number of reduce partitions (default 200; `auto` on serverless). AQE coalesces small partitions after the map stage (lab 10).
* Exchange count in the plan is not the whole story: AQE plans can show extra Exchange nodes (stage boundaries / reused exchanges); what matters is rows and bytes shuffled.

## 5. Reproduce
1. Cell 2: narrow chain (0 Exchange) vs `groupBy(vin)` (2 Exchange nodes, one shuffle = sink + source).
2. Cell 3: join-then-aggregate vs aggregate-then-join; same answer.
3. Cell 4: exact vs approximate distinct.
4. Cell 5 Break it: `spark.sql.shuffle.partitions = 2000`.

## 6. Measure (my run on serverless, 600k rows)
| Experiment | Before | After | Comment |
| --- | --- | --- | --- |
| Join->agg vs agg->join | 1.07 s | 1.07 s | vehicles (13k rows) is broadcast, so no big shuffle to save at this size; on 100M rows pre-aggregation shrinks the join input 50x |
| countDistinct vs approx | 0.61 s | 0.52 s | fewer Exchanges, 3% error |
| shuffle partitions auto vs 2000 | 0.53 s | 0.54 s | AQE coalesced the 2000 partitions; on classic with AQE off you get 2000 tiny tasks |

Lesson: on small data the wall time barely moves. Learn to read *rows/bytes shuffled* in Query Profile; they scale with data, the seconds do not at this size.

## 7. Production checklist
* Look at the biggest Exchange in Query Profile / largest Shuffle Read stage first.
* Filter and select only needed columns before joins and groupBy.
* Broadcast small dimensions (lab 08); avoid `orderBy` on the full dataset unless needed.
* Keep AQE on; on classic set `spark.sql.shuffle.partitions` so each partition is ~100-200 MB of shuffle data.
* Use `approx_count_distinct` / `approx_percentile` for dashboards.

## 8. Common mistakes
* `distinct()` or `dropDuplicates()` "just in case" before every write.
* `repartition(n)` before a groupBy on another key (two shuffles).
* Judging shuffle cost by counting Exchange nodes instead of bytes.

## 9. Interview questions
1. **What is a shuffle and when does it happen?** Redistribution of data by key across the cluster for wide transformations (groupBy, join, distinct, orderBy, repartition, windows); it creates a stage boundary and writes/reads shuffle files.
2. **How do you reduce shuffle?** Filter/project early, pre-aggregate, broadcast small tables, bucket/cluster on join keys, AQE coalescing, avoid unnecessary repartition/distinct.
3. **Why does groupBy show two aggregates?** Partial aggregation on the map side reduces rows before the shuffle; the final aggregation after the shuffle combines partial results.

## 10. My notes
* My prediction:
* Exchange counts and seconds (my run):
* What I saw in Query Profile (rows/bytes shuffled):
* My 3-line interview answer:
