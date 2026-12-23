# Lab 27: repartition vs coalesce

Notebook: `lab_27_repartition_coalesce` | Compute: serverless or `carsync_cluster` | Time: ~8 min | Week 2

## 1. Concept
* `repartition(n)` / `repartition(n, col)`: full shuffle; gives n partitions, evenly sized (round robin) or grouped by key (hash).
* `coalesce(n)`: merges existing partitions on the same executors, **no shuffle**; can only reduce the count; partitions may be uneven.

## 2. Problem it solves / production symptoms
* Too many small output files (one per task) -> use `coalesce` or `repartition` before the write.
* A job got slow after someone added `coalesce(1)` to "get one file": the whole upstream calculation now runs in one task.
* `repartition(col)` used to "balance" data but one partition holds a huge key (skew, lab 04).

## 3. Fix in one line
Use `coalesce(n)` only at the end of a cheap plan to reduce files; use `repartition(n)` when the work before it is heavy or when you need even partitions; on Delta tables prefer optimized writes / OPTIMIZE over manual file control.

## 4. Why it happens (internals)
* `repartition(50)` plan: `ShuffleExchange RoundRobinPartitioning(50)` (lab: 2 Exchange nodes = sink + source). `coalesce(2)` plan: no Exchange.
* coalesce has no stage boundary, so Spark runs the *upstream* operators with the reduced parallelism. `heavy(df.coalesce(1))` hashes 600k rows in one task.
* Hash partitioning by a column sends all rows of a key to one partition: 5 dates into 8 partitions -> at most 5 non-empty (my run: 4 non-empty, 4 empty, one partition with 2 dates = 240k rows).
* Round robin `repartition(8)`: exactly 75,000 rows in each of 8 partitions.
* `repartition(col)` without n uses `spark.sql.shuffle.partitions` and AQE may coalesce the result: on serverless all 600k rows ended in 1 partition.

## 5. Reproduce
1. Cell 2: plans and file counts for `repartition(50)` and `coalesce(2)`.
2. Cell 3: rows per partition (`spark_partition_id()`) for hash vs round robin.
3. Cell 4 Break it: `coalesce(1)` before 20 chained `sha2` per row vs heavy work then `repartition(1)`.

## 6. Measure (my run, serverless)
| Metric | repartition | coalesce |
| --- | --- | --- |
| Exchange nodes | 2 | 0 |
| Files written | 50 (`repartition(50)`) | 1 (`coalesce(2)`; input had fewer partitions) |
| Write seconds | 13.1 | 5.0 |
| Heavy work + 1 output partition | 2.57 s (`repartition(1)` late) | 5.24 s (`coalesce(1)` early) |

Note `coalesce(2)` wrote 1 file: coalesce is an upper bound and can only merge the partitions the scan produced (the source table is only 3 files / 24 MB). Exercise: print `tel.rdd.getNumPartitions()` on classic to see the input partition count.

### Surprise on the 23 Dec re-run: auto compaction
`DESCRIBE DETAIL` showed **2** files for `repartition(50)` instead of 50. Delta history explained it: right after the write Databricks ran `OPTIMIZE` with `auto = true` (auto compaction) and merged the 50 small files. The notebook now (a) writes with `.option("optimizeWrite", "false")` and (b) reads the file count of the write itself from `DESCRIBE HISTORY ... operationMetrics.numFiles` (50), and prints the count left after auto compaction (2). Lesson: on Databricks the platform may fix small files for you; check the history before you conclude what a write produced.

## 7. Production checklist
* Do not hand-tune output files on Delta: optimized writes + auto compaction / OPTIMIZE / predictive optimization do it.
* If you must produce one file (export CSV for a partner), do the heavy work first and `repartition(1)` at the end, or write normally and merge.
* Target ~128 MB-1 GB per output file; 50 files of 0.5 MB is a small-file problem (lab 01).
* Use `repartition(col)` before `partitionBy(col)` writes to get one file per partition (lab 06).

## 8. Common mistakes
* `coalesce(1)` at the start of a notebook "to be safe".
* Expecting `coalesce(n)` to increase partitions (it cannot).
* Expecting `repartition(n, col)` to give equal partitions.

## 9. Interview questions
1. **Difference between repartition and coalesce?** repartition = full shuffle, any number, even sizes; coalesce = no shuffle, only decreases, may be uneven and reduces upstream parallelism.
2. **When would coalesce make a job slower?** When placed before expensive work: without a shuffle boundary, the upstream stage runs with the reduced number of tasks.
3. **How do you control the number of output files?** repartition/coalesce before write, `maxRecordsPerFile`, optimized writes and OPTIMIZE on Delta.

## 10. My notes
* My prediction:
* Files and seconds (my run):
* What I saw in Spark UI / Query Profile (task counts):
* My 3-line interview answer:
