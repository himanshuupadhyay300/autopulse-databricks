# Lab 10: Adaptive Query Execution (AQE)

Notebook: `lab_10_aqe` | Compute: **carsync_cluster** (classic) | Time: ~8 min | Week 2

## 1. Concept
AQE re-optimizes a query **while it runs**, at each shuffle boundary, using real statistics of the finished map stage. Three features:
1. **Coalesce shuffle partitions**: merge many tiny partitions into fewer of ~`advisoryPartitionSizeInBytes` (64 MB).
2. **Switch join strategy**: SortMergeJoin -> broadcast (or shuffled hash) join when one side turns out small.
3. **Skew join**: split oversized partitions (lab 04).
On by default since Spark 3.2 / all current DBR; always on for serverless.

## 2. Problem it solves / production symptoms
* Thousands of tiny tasks of a few KB each in a reduce stage (`shuffle.partitions` too high for the data).
* A SortMergeJoin with one side that is tiny after filters, because the planner's estimate was wrong.
* Skewed stages with one long task.

## 3. Fix in one line
Keep `spark.sql.adaptive.enabled = true` (and coalescePartitions / skewJoin); treat `spark.sql.shuffle.partitions` as a starting point, not something to tune per job.

## 4. Why it happens (internals)
* Plan root becomes `AdaptiveSparkPlan isFinalPlan=false` (my run: 1 node with AQE on, 0 with AQE off). EXPLAIN shows only the initial plan; the final plan is in the Spark UI SQL tab after execution.
* Query stages are cut at shuffles/broadcasts; after each stage finishes, AQE reads its `MapOutputStatistics` (bytes per partition) and re-plans the rest.
* Coalescing shows as `AQEShuffleRead coalesced` in the final plan.
* Static vs runtime broadcast: `spark.sql.autoBroadcastJoinThreshold` is used at planning time with estimates; `spark.sql.adaptive.autoBroadcastJoinThreshold` at runtime with real sizes.
* Lab detail: silver tables have **column statistics**, so the planner already estimated the P0300 aggregate as small and broadcast it statically. Cell 4 disables only the static threshold to make the runtime switch visible.

## 5. Reproduce
1. Cell 2: `AdaptiveSparkPlan` on vs off.
2. Cell 3: `groupBy(vin)` with 200 shuffle partitions, count output partitions with `spark_partition_id()`.
3. Cell 4: telematics joined to a 2,610-row aggregate; initial plan SortMergeJoin; AQE off vs on.
4. Cell 5 Break it: `shuffle.partitions = 2000`, AQE off vs on.

## 6. Measure (my run, carsync_cluster single node)
| Experiment | AQE off | AQE on |
| --- | --- | --- |
| groupBy, 200 shuffle partitions | 2.19 s, 200 partitions | 0.51 s, 1 partition |
| join to 2,610-row aggregate | 6.09 s | 2.72 s |
| groupBy, 2000 shuffle partitions | 28.62 s | 1.37 s |

Not verified by the notebook: that the final plan in cell 4 is a broadcast join. The notebook only proves the initial plan is a SortMergeJoin and that AQE on is faster; confirm the final join node in the Spark UI SQL tab.

## 7. Production checklist
* AQE on; do not copy big `shuffle.partitions` values between jobs; if you set one, AQE will coalesce down but cannot split up beyond it (except skew).
* Check the *final* plan in the Spark UI / Query Profile, not EXPLAIN, when diagnosing.
* Keep table statistics current so the initial plan is already good (ANALYZE TABLE, predictive optimization).
* For very large shuffles set a high initial number (`auto` on Databricks: `spark.sql.shuffle.partitions = auto`).

## 8. Common mistakes
* Turning AQE off to "get a stable plan".
* Reading EXPLAIN output and assuming it is what ran.
* Expecting AQE to fix skew in groupBy (it handles skewed joins).

## 9. Interview questions
1. **What does AQE do?** Re-plans at shuffle boundaries with runtime stats: coalesces partitions, switches join strategy, splits skewed partitions.
2. **Why is EXPLAIN different from what ran?** With AQE the root is `AdaptiveSparkPlan isFinalPlan=false`; the final plan is decided during execution and shown in the Spark UI.
3. **How should you set spark.sql.shuffle.partitions with AQE?** As an upper starting point (or `auto` on Databricks); AQE coalesces to the advisory size, so over-setting is cheap with AQE and very expensive without it (28.6 s vs 1.4 s here).

## 10. My notes
* My prediction:
* Partitions and seconds (my run):
* Final join node I saw in the Spark UI for cell 4:
* My 3-line interview answer:
