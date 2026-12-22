# Lab 05: Lazy evaluation

Notebook: `lab_05_lazy_evaluation` | Compute: serverless or `carsync_cluster` | Time: ~8 min | Week 2

## 1. Concept
Spark transformations (`filter`, `select`, `withColumn`, `join`, `groupBy`) only add steps to a **logical plan**. Nothing is read or computed until an **action** (`count`, `collect`, `display`, `write`, `toPandas`). At the action, the Catalyst optimizer rewrites the whole plan, then it runs.

## 2. Problem it solves / production symptoms of misunderstanding it
* "My notebook was instant until the last cell, then took 20 minutes": all the work happens at the action.
* The same expensive DataFrame is used by 3 actions and the source is read 3 times.
* A Python `for` loop calls `.count()` per key: hundreds of tiny Spark jobs, each with ~0.3 s overhead.
* Errors appear far from the line that caused them (a bad column in cell 3 fails in cell 9).

## 3. Fix in one line
Build one plan, trigger one action; persist results that are reused (write a table, or `cache()` on classic); replace driver loops with one grouped query.

## 4. Why it happens (internals)
* Laziness lets Catalyst optimize globally: **predicate pushdown** (filter into the Parquet/Delta scan, so data skipping works), **column pruning** (read only used columns), constant folding, join reordering.
* In the lab plan, the scan reads only 3 of 19 columns (`event_ts, speed_kmph, event_date`) and `speed_kmph > 120` appears in `PushedFilters`.
* Every action builds a new job from the plan. Spark does not remember results unless you cache or write them.
* On serverless (Spark Connect) the DataFrame is only a plan on the client; even schema errors may appear only when the plan is sent.

## 5. Reproduce
1. Cell 2: six transformations in a few ms.
2. Cell 3: read the physical plan: `PhotonScan`, `ReadSchema`, `PushedFilters`.
3. Cell 4: two actions on the same DataFrame each rescan; writing the result once and reading it is cheaper.
4. Cell 5 Break it: 20 actions in a Python loop vs one grouped query (my run: 9.1 s vs 0.6 s, 15x).

## 6. Measure
| Metric | Where | My run |
| --- | --- | --- |
| Time to define 6 transformations | cell 2 | 2-50 ms |
| Columns read | plan `ReadSchema` | 3 of 19 |
| Filter pushed down | plan `PushedFilters` | yes |
| Loop of 20 actions vs 1 query | `ops.lab_metrics` | 9.1 s vs 0.6 s |
| Number of queries | Query History (serverless) / Spark UI Jobs (classic) | 20 vs 1 |

## 7. Production checklist
* Read `explain()` / Query Profile for any slow job: are filters pushed into the scan?
* Never call actions inside loops over keys; use `groupBy`, joins or `foreachBatch`.
* Avoid debug `count()` / `display()` calls left in production notebooks: each one is a full job.
* Reuse expensive intermediate results by writing them (a table) or caching them on classic compute.

## 8. Common mistakes
* Timing a transformation cell and thinking Spark is fast or slow (nothing ran).
* `df.count()` "to check" before every write, doubling the cost.
* Thinking `cache()` runs immediately (it is lazy too, filled by the next action).

## 9. Interview questions
1. **What is lazy evaluation and why does Spark use it?** Transformations build a plan; actions execute it. It lets the optimizer see the whole query and push filters/columns down, combine steps and avoid unnecessary work.
2. **Transformation vs action, give examples.** Transformations: select, filter, join, groupBy, withColumn. Actions: count, collect, show/display, write, toPandas.
3. **Narrow vs wide transformation?** Narrow (filter, select) works within a partition; wide (groupBy, join, distinct) needs a shuffle and starts a new stage (lab 09).

## 10. My notes
* My prediction:
* Plan evidence (PushedFilters, ReadSchema):
* Loop vs grouped seconds (my run):
* My 3-line interview answer:
