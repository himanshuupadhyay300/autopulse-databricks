# Lab 10 AQE: saved results

Run: 23 Dec 2026, 04:42 UTC | Compute: carsync_cluster (classic, single node) | All checks: PASS
Timings change from run to run; partition counts and plan facts are stable. Concepts: `README.md` in this folder.

## What these results prove
| Result | Meaning |
| --- | --- |
| AdaptiveSparkPlan: AQE off 0, on 1; isFinalPlan=false | EXPLAIN shows the initial plan; the final plan exists only after the run (Spark UI SQL tab) |
| groupBy, 200 shuffle partitions: 2.52s / 200 partitions vs 0.62s / 1 partition | AQE feature 1: coalesce small shuffle partitions up to the 64 MB advisory size |
| join to a 2,610-row aggregate: 5.37s vs 1.60s; initial plan SortMergeJoin | AQE feature 2: after the aggregate ran, AQE saw the small size and switched the join (final plan in the Spark UI) |
| 2000 partitions: 33.28s AQE off vs 1.13s AQE on | with AQE, shuffle.partitions is only the starting number |
| (feature 3, skew join) | proven in lab 04 |

Why the lab turns off the static broadcast threshold: silver tables have column statistics, so the planner already broadcast the aggregate at planning time and AQE had nothing to switch. With `autoBroadcastJoinThreshold=-1` and `adaptive.autoBroadcastJoinThreshold=10m`, only AQE can broadcast.

## Cell outputs (exact)
### 2. AdaptiveSparkPlan in the plan
```
AdaptiveSparkPlan nodes: AQE off 0 | AQE on 1
['AdaptiveSparkPlan isFinalPlan=false']
isFinalPlan=false: EXPLAIN shows the INITIAL plan; the final one is only visible in the Spark UI SQL tab after the run.
```
### 3. Feature 1: coalesce shuffle partitions
```
groupBy vin, 200 shuffle partitions, AQE false: 2.52s
groupBy vin, 200 shuffle partitions, AQE true: 0.62s
partitions after the shuffle: AQE off 200 | AQE on 1
AQE merged partitions up to spark.sql.adaptive.advisoryPartitionSizeInBytes (64 MB default); 200 tiny tasks -> few tasks.
```
### 4. Feature 2: runtime join switch
```
small side rows: 2610
join, AQE off (SortMergeJoin): 5.37s
join, AQE on (switch at runtime): 1.60s
initial plan is SortMergeJoin: True
Spark UI -> SQL tab -> last query: final plan shows BroadcastHashJoin (or ShuffledHashJoin) and 'AQEShuffleRead'.
```
### 5. Break it: AQE off with huge shuffle.partitions
```
2000 partitions, AQE off: 33.28s
2000 partitions, AQE on: 1.13s
With AQE on, shuffle.partitions is only the starting number; AQE coalesces it down.
```
### 7. Check and log
```
PASS: AdaptiveSparkPlan only when AQE is on
PASS: AQE coalesced 200 -> 1 partitions
PASS: initial plan was a SortMergeJoin
PASS: AQE rescued 2000 partitions (1.13s vs 33.28s)
```

## All runs in autopulse_dev.ops.lab_metrics
| scenario | metric | before | after | unit | measured_at (UTC) |
| --- | --- | --- | --- | --- | --- |
| groupBy 200 partitions | query_seconds | 2.187 | 0.511 | seconds | 2026-12-23 04:01 |
| filtered aggregate join | query_seconds | 6.089 | 2.721 | seconds | 2026-12-23 04:01 |
| 2000 shuffle partitions | query_seconds | 28.618 | 1.374 | seconds | 2026-12-23 04:01 |
| groupBy 200 partitions | query_seconds | 3.07 | 1.014 | seconds | 2026-12-23 04:40 |
| filtered aggregate join | query_seconds | 6.695 | 1.6 | seconds | 2026-12-23 04:40 |
| 2000 shuffle partitions | query_seconds | 35.403 | 1.357 | seconds | 2026-12-23 04:40 |
| filtered aggregate join | query_seconds | 5.37 | 1.601 | seconds | 2026-12-23 04:42 |
| groupBy 200 partitions | query_seconds | 2.525 | 0.624 | seconds | 2026-12-23 04:42 |
| 2000 shuffle partitions | query_seconds | 33.283 | 1.133 | seconds | 2026-12-23 04:42 |

## Cross-links for revision
* Lab 09: the same 2000-partition test on serverless showed no damage, because AQE is always on there.
* Lab 04: AQE skew join (feature 3). Lab 08: static broadcast vs AQE runtime broadcast.

## My revision notes
* 
