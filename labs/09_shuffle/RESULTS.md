# Lab 09 Shuffle: saved results

Run: 23 Dec 2026, 04:47 UTC | Compute: serverless (Photon) | All checks: PASS
Timings change from run to run; Exchange counts are stable. Concepts: `README.md` in this folder.

## What these results prove
| Result | Meaning |
| --- | --- |
| narrow chain 0 Exchange, groupBy(vin) 2 Exchange | filter/select/withColumn never shuffle; groupBy does (hashpartitioning(vin, 64)) |
| two HashAggregates | partial aggregate before the shuffle (map-side combine), final after |
| join-then-aggregate 4 Exchange vs aggregate-then-join 6 Exchange, times 0.60s vs 0.64s | pre-aggregating did NOT help here: vehicles is broadcast, so the join is cheap already; more Exchange nodes in Photon plans also count source+sink pairs |
| countDistinct 4 Exchange vs approx 2; 0.42s vs 0.37s; error 3.05% | approx_count_distinct (HyperLogLog) avoids the extra shuffle, at a small, bounded error |
| shuffle.partitions auto 0.40s vs 2000 0.41s | serverless AQE coalesces 2000 partitions; the damage is visible only with AQE off on classic (lab 10: 28-35s) |

## Cell outputs (exact)
### 2. Narrow vs wide
```
narrow chain: 0 Exchange | groupBy(vin): 2 Exchange
         +- PhotonShuffleExchangeSource false
               +- PhotonShuffleExchangeSink hashpartitioning(vin#82144, 64)
Note the two HashAggregates: partial aggregate BEFORE the shuffle (map-side combine), final aggregate AFTER it.
```
### 3. Shrink before the shuffle
```
join then aggregate: 4 Exchange, 1 BroadcastHashJoin
aggregate then join: 6 Exchange, 1 BroadcastHashJoin
join then aggregate: 0.60s
aggregate then join: 0.64s
same answer: True
```
### 4. Exact vs approximate distinct
```
exact distinct: 4 Exchange | approx: 2 Exchange
countDistinct: 0.42s
approx_count_distinct: 0.37s
max relative error of approx: 3.05% (default rsd 5%)
```
### 5. Break it: too many shuffle partitions
```
shuffle.partitions = auto: 0.40s
shuffle.partitions = 2000: 0.41s
On classic with AQE off you would see 2000 tiny tasks in the Spark UI; AQE coalesces them (lab 10),
so the damage here is smaller. Look at the Exchange node in Query Profile: partitions before/after coalescing.
```
### 7. Check and log
```
PASS: narrow transformations need no shuffle
PASS: groupBy adds a shuffle (2 Exchange)
PASS: aggregate-then-join gives the same answer as join-then-aggregate
PASS: approx_count_distinct within 10% (3.05%)
```

## All runs in autopulse_dev.ops.lab_metrics
| scenario | metric | before | after | unit | measured_at (UTC) |
| --- | --- | --- | --- | --- | --- |
| distinct | query_seconds | 0.608 | 0.516 | seconds | 2026-12-22 15:06 |
| shuffle partitions | query_seconds | 0.534 | 0.536 | seconds | 2026-12-22 15:06 |
| pre-aggregate before join | query_seconds | 1.075 | 1.07 | seconds | 2026-12-22 15:06 |
| distinct | query_seconds | 0.418 | 0.373 | seconds | 2026-12-23 04:47 |
| pre-aggregate before join | query_seconds | 0.598 | 0.644 | seconds | 2026-12-23 04:47 |
| shuffle partitions | query_seconds | 0.398 | 0.405 | seconds | 2026-12-23 04:47 |

## Cross-links for revision
* Lab 10 AQE: the same 2000-partition test on classic, AQE off 28-35s vs on ~1.1-1.4s.
* Lab 08: broadcast removes the join shuffle entirely.
* Lab 27: repartition adds a shuffle (Exchange), coalesce does not.

## My revision notes
* 
