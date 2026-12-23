# Lab 04: Data skew

Notebook: `lab_04_skew` | Compute: **carsync_cluster** (classic; serverless blocks the confs and the notebook exits politely) | Time: ~12 min | Week 2

## 1. Concept
**Skew** = one or a few keys hold far more rows than the rest. In a shuffle (join, groupBy, window) all rows of a key go to one task, so one task runs long while the others sit idle; the stage time equals the slowest task.

## 2. Problem it solves / production symptoms
* Stage stuck at "199/200 tasks" for minutes.
* Spark UI Summary Metrics: task Duration and Shuffle Read Records **Max >> Median**.
* Disk spill or OOM on a single executor (lab 26) while others are fine.
* AutoPulse case: a test-fleet VIN streams telematics every second, or NULL / 'UNKNOWN' keys pile up.

## 3. Fix in one line
Keep AQE skew join on (default on Databricks); for skewed aggregations or when AQE cannot help, salt the hot key or handle it separately; filter NULL keys before joining.

## 4. Why it happens (internals)
* Hash partitioning: `partition = hash(vin) % shuffle.partitions`. 3,000,053 rows of one VIN -> one partition.
* AQE skew join: after the map stage, AQE knows each partition's size. If a partition is > `skewedPartitionFactor` (5) x median **and** > `skewedPartitionThresholdInBytes` (default 256 MB; lab sets 16 MB because the data is small), it splits that partition into several tasks and replicates the matching rows of the other side.
* AQE skew handling applies to sort-merge joins, not to groupBy; for aggregations use two-stage aggregation (salt, partial agg, drop salt, final agg).
* Salting: add a random `salt` 0..N-1 to the big side, cross-join the small side with all N salts, join on (key, salt). Costs: small side N times bigger, extra column; hash collisions mean the spread is not exactly 1/N.

## 5. Reproduce
1. Cell 2: 600k normal events + 3M events for one VIN = 3.6M rows.
2. Cell 3: detect: top keys, rows per shuffle partition.
3. Cell 4: shuffle join (broadcast disabled), AQE off.
4. Cell 5: AQE skew join on. Cell 6: salting with 16 salts.

## 6. Measure (my run, carsync_cluster single node, 4 cores)
| Metric | Skewed | AQE skew join | Salting (16) |
| --- | --- | --- | --- |
| Biggest / median partition rows | 3,037,500 / 37,572 (81x) | split by AQE | 786,849 max |
| Join seconds | 3.06 | 1.51 | 3.85 |
| Same answer | baseline | yes | yes |

Honest note: salting reduced the biggest partition 3.9x but was *slower* here: with 4 cores there is little parallelism to gain and the 16x copy of the small side plus the extra column costs more. On a real cluster with 100+ cores and a 300 GB hot key, salting is what makes the job finish. AQE gave 2x with zero code change.

## 7. Production checklist
* First query when one task is slow: `GROUP BY key ORDER BY count DESC LIMIT 10`.
* Check for NULL / default keys ('', 'UNKNOWN', -1); filter them out or handle separately.
* Keep `spark.sql.adaptive.enabled` and `skewJoin.enabled` on; lower the byte threshold only if your skewed partitions are smaller than 256 MB but still slow.
* Broadcast the small side if it fits (lab 08): no shuffle, no skew.
* For skewed aggregations: two-stage aggregation with a salt.

## 8. Common mistakes
* Increasing `shuffle.partitions`: the hot key still goes to one partition.
* Adding executors: the single hot task is not faster.
* Salting both sides randomly (wrong answer); the small side must be replicated across all salts.

## 9. Interview questions
1. **How do you detect skew?** Spark UI stage Summary Metrics (max vs median duration / shuffle read), event timeline with one long task, then count rows per key.
2. **How does AQE handle skew joins?** It uses runtime shuffle statistics to find partitions much larger than the median and splits them into multiple tasks, duplicating the other side's matching partition.
3. **Explain salting.** Add a random salt to the skewed side, replicate the other side for every salt value, join on key + salt; for aggregations aggregate by key + salt first, then by key.

## 10. My notes
* My prediction:
* Biggest vs median partition (my run):
* Spark UI: max vs median task duration in cell 4:
* My 3-line interview answer:
