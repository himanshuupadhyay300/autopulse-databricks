# 10_performance_rca

## 1. Concept
Performance RCA = symptom -> evidence (Query Profile / Spark UI) -> root cause -> fix -> measured before/after. Never tune without evidence.

## 2. Problem
Dashboards and jobs on telematics data get slower as the data grows; nobody knows why.

## 3. Fix in one line
Reproduce the slow query, read the profile top-down, fix the single biggest cost, and log before/after in `ops.rca_log`.

## 4. How it works
Notebook `perf_rca_lab` (schema `autopulse_dev.lab`, safe to drop):
* RCA-001 small files: rewrites 360k telematics rows into 1,500 files, times a group-by, runs `OPTIMIZE`, times again.
* RCA-002 Python UDF: speed-band classification with a Python UDF vs native `CASE WHEN`; asserts identical results.
* Each run appends to `ops.lab_metrics` and `ops.rca_log`.

### UI-based RCA guide (SQL warehouse or serverless)
1. **Find the query**: SQL > Query History, filter by user / duration, open the slow statement.
2. **Read the summary**: total time split into scheduling/queueing, compilation, execution. Queueing high = warehouse too small or too busy, not the query.
3. **Open Query Profile**, sort operators by time. The top node usually tells the story:
   * Scan with huge `files read` vs rows = small files -> OPTIMIZE / optimized writes.
   * Scan with `files pruned` = 0 on a filtered query = no data skipping -> liquid clustering on the filter column.
   * Shuffle / join with one task much longer than the median = skew -> AQE skew join, salting, broadcast the small side.
   * `spill` > 0 = memory pressure -> bigger warehouse/cluster, fewer wide aggregations, pre-aggregate.
   * Python UDF / ArrowEvalPython nodes = serialization cost -> native functions.
4. **Spark UI (clusters)**: Jobs > Stages > task summary (min/median/max duration, shuffle read) for skew; SQL tab for the physical plan.
5. **Fix one thing, rerun, record** before/after in `ops.rca_log`.

## 5. Reproduce
Run `perf_rca_lab` top to bottom, then open the query in Query History / Spark UI and match the evidence column in `ops.rca_log`.

## 6. Measure
| Case | Metric | Before | After |
| --- | --- | --- | --- |
| RCA-001 small files | files | 1,500 | 1 |
| RCA-001 small files | query seconds (best of 2) | 0.82 | 0.58 |
| RCA-002 Python UDF | query seconds (best of 2) | 1.16 | 0.41 |

Timings at 360k rows are small; the ratio (1.4x, 2.8x) is the lesson and grows with data. Serverless timings vary run to run.

## 7. Production checklist
- [ ] Predictive optimization or scheduled OPTIMIZE on large Delta tables.
- [ ] Liquid clustering on frequent filter/join keys (vin, event_date).
- [ ] No Python UDFs where SQL functions exist.
- [ ] Query History alert on p95 duration for key dashboards.
- [ ] Every fix recorded with before/after numbers.

## 8. Common mistakes
* Increasing cluster size before reading the profile.
* Measuring once (cache and warm-up skew the first run).
* `repartition(n)` before writes, creating thousands of small files.
* Calling `.count()` to test speed; it can skip columns the real query needs. Use the real query with a noop sink.

## 9. Interview questions
1. Walk through how you debug a slow query in Databricks.
2. How do you detect and fix data skew?
3. What causes small files and how do you fix them?
4. Liquid clustering vs partitioning vs Z-order?
5. Why are Python UDFs slow and what are the alternatives?

## 10. My notes
