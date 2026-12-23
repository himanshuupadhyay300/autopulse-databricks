# Lab 08 Broadcast join: saved results

Run: 23 Dec 2026, 04:44 UTC | Compute: carsync_cluster (classic, single node) | All checks: PASS
Timings change from run to run; plan facts are stable. Concepts: `README.md` in this folder.

## What these results prove
| Result | Meaning |
| --- | --- |
| telematics 22.89 MB, vehicles 0.24 MB, threshold 10 MB | vehicles is below `autoBroadcastJoinThreshold`, so Spark broadcasts it by default |
| broadcast disabled -> SortMergeJoin, 3 Exchange | both sides shuffled by vin + the groupBy shuffle |
| broadcast -> BroadcastHashJoin, 2 Exchange | BroadcastExchange of vehicles + groupBy; the 600k-row side is never shuffled |
| 1.44s -> 0.84s | no shuffle of the big side |
| broadcast the 600k side 2.90s vs the 13k side 1.32s | always broadcast the small side; broadcasting a big one is slow and can OOM the driver |

## Cell outputs (exact)
### 2. Sizes vs threshold
```
telematics: 22.89 MB on disk | vehicles: 0.24 MB on disk
default spark.sql.autoBroadcastJoinThreshold: 10485760b
default plan uses BroadcastHashJoin: True
```
### 3. Slow: shuffle both sides
```
join: SortMergeJoin | Exchange nodes: 3 (both join sides + the groupBy)
sort-merge join: 1.44s
```
### 4. Fix: broadcast the small side
```
join: BroadcastHashJoin | Exchange nodes: 2 (BroadcastExchange of vehicles + the groupBy, telematics never shuffled)
broadcast hash join: 0.84s
same answer: True
```
### 5. Break it: broadcast the big side
```
broadcast the 600k-row side: 2.90s
broadcast the 13k-row side: 1.32s
At 100M rows the first one fails with 'Cannot broadcast the table that is larger than 8GB' or driver OOM.
```
### 7. Check and log
```
PASS: broadcast disabled -> SortMergeJoin
PASS: broadcast hint -> BroadcastHashJoin
PASS: fewer Exchange nodes with broadcast (2 vs 3)
PASS: same answer
```

## All runs in autopulse_dev.ops.lab_metrics
| scenario | metric | before | after | unit | measured_at (UTC) |
| --- | --- | --- | --- | --- | --- |
| telematics x vehicles | query_seconds | 1.437 | 1.31 | seconds | 2026-12-23 03:49 |
| broadcast side | query_seconds | 3.2 | 1.303 | seconds | 2026-12-23 03:49 |
| telematics x vehicles | query_seconds | 1.964 | 0.993 | seconds | 2026-12-23 03:51 |
| broadcast side | query_seconds | 3.005 | 1.571 | seconds | 2026-12-23 03:51 |
| broadcast side | query_seconds | 2.897 | 1.325 | seconds | 2026-12-23 04:44 |
| telematics x vehicles | query_seconds | 1.437 | 0.841 | seconds | 2026-12-23 04:44 |

## Cross-links for revision
* Lab 10: AQE can switch SortMergeJoin to broadcast at runtime when one side turns out small.
* Lab 04: broadcasting the small side also removes join skew (no shuffle of the skewed side).

## My revision notes
* 
