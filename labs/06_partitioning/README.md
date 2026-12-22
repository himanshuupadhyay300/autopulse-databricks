# Lab 06: Partitioning (right and wrong)

Notebook: `lab_06_partitioning` | Compute: serverless or `carsync_cluster` | Time: ~10 min | Week 3

## 1. Concept
`PARTITIONED BY (col)` stores each value of `col` in its own folder. A filter on that column reads only the matching folders (**partition pruning**), decided at planning time from the Delta log, before any file is opened.

## 2. Problem it solves
* Daily jobs and dashboards that always filter one date read the whole table.
* Opposite problem (over-partitioning): a table partitioned by `vin`, `customer_id` or a timestamp has thousands of folders with KB-sized files; writes, OPTIMIZE and every query get slower.

## 3. Fix in one line
Partition only by a low-cardinality column that is almost always filtered (date), keep at least ~1 GB per partition, otherwise do not partition and use liquid clustering (lab 17).

## 4. Why it happens (internals)
* Partition values live in the Delta log `add` actions (`partitionValues`), so the planner drops files of other partitions without reading them: plan shows `PartitionFilters: [... event_date = 2026-01-03]`.
* Data skipping (lab 02) is a second, independent mechanism: min/max stats per file. In the lab `to_date(event_ts)` still read 1 file, because each file happened to hold one day - but the plan had no PartitionFilters. With a different layout it would read everything.
* A function that breaks both (`date_format(event_ts, ...)`) reads all partitions.
* Every partition gets at least one file per write; `partitionBy("vin")` on one day of 2,000 VINs = 2,000 files of ~7 KB.
* OPTIMIZE compacts only within a partition, so over-partitioned tables can never be fixed by OPTIMIZE.

## 5. Reproduce
1. Cell 2: same 600k rows as a flat table (20 random files) and partitioned by `event_date` (5 files).
2. Cell 3: one-day query: 20 of 20 files vs 1 of 5; `PartitionFilters` in the plan.
3. Cell 4 Break it: one day partitioned by `vin` -> 2,000 files; write 27.9 s vs 3.9 s for one file; aggregate 0.64 s vs 0.39 s.
4. Cell 5 Break it: filter on `event_ts` instead of `event_date`.

## 6. Measure (my run)
| Metric | Where | Bad | Good |
| --- | --- | --- | --- |
| Files scanned, one day | `inputFiles()` / Query Profile | 20 (flat) | 1 (partitioned) |
| Files for one day by vin | `DESCRIBE DETAIL` | 2,000 x 7 KB | 1 x 0.95 MB |
| Write seconds | cell 4 | 27.9 | 3.9 |
| Aggregate seconds | `ops.lab_metrics` | 0.64 | 0.39 |

## 7. Production checklist
* Partition column: low cardinality (< ~10k values total), present in most filters, at least ~1 GB data per partition.
* Tables under ~1 TB usually do not need partitioning at all on Databricks; prefer liquid clustering.
* Use generated columns (`event_date GENERATED ALWAYS AS (CAST(event_ts AS DATE))`) so filters on `event_ts` also prune.
* Changing a partition scheme means rewriting the table; decide early.
* Use `replaceWhere` on the partition column for idempotent day reloads (pipeline silver_telematics_daily does this).

## 8. Common mistakes
* Partitioning by an ID or timestamp.
* Partitioning by several columns (date, country, type) on a small table.
* Filtering with a function or cast of the partition column in a different type (e.g. string vs date).
* Combining partitioning and liquid clustering (not allowed).

## 9. Interview questions
1. **How do you choose a partition column?** Low cardinality, used in nearly every filter, big enough partitions (~1 GB+); typically a date. Otherwise skip partitioning and cluster.
2. **What is over-partitioning and how do you detect it?** Too many partitions with tiny files; `DESCRIBE DETAIL` shows many files with a small average size, writes are slow and scans have many tasks.
3. **Partition pruning vs data skipping?** Pruning uses partition values to drop whole folders; skipping uses per-file min/max stats within the remaining files. Both appear in the Scan node (partitions read / files pruned).

## 10. My notes
* My prediction:
* Files scanned flat vs partitioned (my run):
* vin-partitioned file count and write time:
* My 3-line interview answer:
