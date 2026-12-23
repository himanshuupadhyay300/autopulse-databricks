# Lab 04 Skew: saved results

Run: 23 Dec 2026, 04:43 UTC | Compute: carsync_cluster (classic, single node, 4 cores) | All checks: PASS
Timings change from run to run; row counts are stable. Concepts: `README.md` in this folder.

## What these results prove
| Result | Meaning |
| --- | --- |
| hot VIN 1APEE19C000000001 = 3,000,053 rows; next VIN 85 rows | one key holds 83% of 3.6M rows: classic data skew |
| biggest partition 3,037,500 vs median 37,572 = 81x | one task does 81x the work of a normal task; the stage waits for it |
| AQE off 2.50s -> AQE skew join 1.46s | AQE split the skewed partition into smaller pieces at runtime |
| salting 16 -> 4.21s (slower here), max partition 786,849 | salting spreads the hot key, but copies the small side 16x; on 4 cores the extra cost wins. On a big cluster salting pays off |
| not 1/16 (786,849 not 187,500) | hash(vin, salt) collisions: several salts land in the same partition |
| same answer: True (both fixes) | fixes change speed, never results |

## Cell outputs (exact)
### 2. Build: one hot VIN
```
autopulse_dev.lab.l04_skewed_events: 3,600,000 rows
```
### 3. Detect the skew
```
| vin | count |
| 1APEE19C000000001 | 3000053 |
| 1APME22S000006718 | 85 |
| 1APEE22P000001981 | 84 |
| 1APTG21P000006396 | 83 |
| 1APTG21C000001875 | 83 |
hot VIN rows: 3,000,053 | biggest partition: 3,037,500 | median partition: 37,572 | ratio 81x
```
### 4. Slow: sort-merge join with AQE off
```
join type: SortMergeJoin
skewed join, AQE off: 2.50s
```
### 5. Fix A: AQE skew join
```
skewed join, AQE skew join on: 1.46s
same answer: True
Spark UI -> SQL tab -> SortMergeJoin node shows 'skew join: true' / number of skewed partitions split.
```
### 6. Fix B: salting
```
salted join, AQE off: 4.21s
same answer: True | biggest partition after salting: 786,849 (was 3,037,500)
Cost of salting: the small side is copied N times (13k x 16 rows here).
Not a perfect 1/16: hash(vin, salt) of 16 salts into 16 partitions collides; use more partitions than salts.
```
### 8. Check and log
```
PASS: skew reproduced: biggest partition 81x the median
PASS: both fixes give the same answer
PASS: salting spread the hot key (786,849 vs 3,037,500 rows max)
```
(Also printed: a warning that `spark.sql.adaptive.skewJoin.skewedPartitionThresholdInBytes` is deprecated in Spark 4.0 in favour of `advisoryPartitionSizeInBytes`.)

## All runs in autopulse_dev.ops.lab_metrics
| scenario | metric | before | after | unit | measured_at (UTC) |
| --- | --- | --- | --- | --- | --- |
| hot vin join (AQE skew) | query_seconds | 3.058 | 1.506 | seconds | 2026-12-23 03:47 |
| hot vin join (salting) | query_seconds | 3.058 | 3.852 | seconds | 2026-12-23 03:47 |
| hot vin partition | rows | 3,037,500 | 786,849 | rows | 2026-12-23 03:47 |
| hot vin join (salting) | query_seconds | 2.504 | 4.207 | seconds | 2026-12-23 04:43 |
| hot vin join (AQE skew) | query_seconds | 2.504 | 1.463 | seconds | 2026-12-23 04:43 |
| hot vin partition | rows | 3,037,500 | 786,849 | rows | 2026-12-23 04:43 |

## Cross-links for revision
* Lab 10 AQE: skew join is one of the 3 AQE features.
* Lab 26 spill: skew is the most common real cause of spill (one task gets too much data).
* Lab 08: if the other side is small, broadcast avoids the skewed shuffle completely.

## My revision notes
* 
