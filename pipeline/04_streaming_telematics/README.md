# 04_streaming_telematics

## 1. Concept
Structured Streaming with a Delta table as the source, `trigger(availableNow=True)` (process everything new, then stop, like a batch job but with streaming bookkeeping), and `foreachBatch` to run normal batch code (DQ, MERGE) on each micro-batch.

## 2. Problem
Telematics arrives as 12 JSON files a day (120,000 events), with re-sent files and late files. We need every event once in silver, no data loss for late files, and a per-vehicle daily summary for `fact_telematics_daily`.

## 3. Fix in one line
Stream bronze with a checkpoint, dedup by `event_id` with an insert-only MERGE in `foreachBatch`, and rebuild only the touched days of the daily table with `replaceWhere`.

## 4. How it works
* Notebook `silver_telematics_stream`.
* Checkpoint `/Volumes/autopulse_dev/ops/checkpoints/silver/telematics_events` remembers which bronze commits were processed.
* `process_batch` uses only `bdf.sparkSession` (works on serverless / Spark Connect).
* MERGE condition `t.event_id = s.event_id AND t.event_date = s.event_date`: the extra date lets Delta skip other days' files (table is clustered by `event_date, vin`).
* foreachBatch is at-least-once (a batch can be replayed after a failure); the insert-only MERGE makes the replay a no-op, so the result is exactly-once.
* `silver.telematics_daily`: one row per (vin, event_date): event_count, distance_km, max/avg speed, min fuel/battery, max engine temp, fault_event_count, fault_codes, last firmware/odometer.

### Watermark alternative (and why it is not used here)
`withWatermark("event_ts", "10 minutes").dropDuplicatesWithinWatermark(["event_id"])` keeps dedup state only for 10 minutes of event time. Cheaper state, but any event older than the watermark is dropped silently. With files every 2 hours and scenario day 12 (late data) that means lost events. Use a watermark when state size matters more than completeness (e.g. real-time alerting), and MERGE-based dedup when the table is the system of record.

## 5. Reproduce
Run `silver_telematics_stream` (after bronze). Run it again: 0 rows read.

## 6. Measure (day 1)
| Check | Result |
| --- | --- |
| Rows read / inserted | 120,000 / 120,000 |
| Distinct event_id | 120,000 |
| Daily rows (vin x date) | 10,000, sum of event_count 120,000 |
| VINs not in silver.vehicles | 0 |
| Rerun | 0 read, 0 inserted |
| Duration | about 90 s first run, 25 s rerun (serverless) |

## 7. Production checklist
- [ ] One checkpoint per stream, never shared or copied.
- [ ] Idempotent sink in foreachBatch (MERGE or `txnAppId`/`txnVersion` options).
- [ ] Decide watermark vs full dedup explicitly; document the late-data limit.
- [ ] Cluster or partition the target so the MERGE can prune files.
- [ ] Monitor `numInputRows`, batch duration and state size (Spark UI, Structured Streaming tab).

## 8. Common mistakes
* Using the notebook's `spark` inside foreachBatch on Spark Connect.
* Plain `append` in foreachBatch (duplicates on replay).
* Deleting the checkpoint to "fix" a stream (reprocesses everything).
* `dropDuplicates` without a watermark on an endless stream (state grows forever).

## 9. Interview questions
1. availableNow vs once vs processingTime triggers?
2. How do you get exactly-once with foreachBatch?
3. What does a watermark control, and what happens to data later than it?
4. What is stored in a checkpoint, and when can you not reuse it (changed query)?
5. Why add the date column to a MERGE condition?

## 10. My notes
