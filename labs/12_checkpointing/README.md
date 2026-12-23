# Lab 12: Streaming checkpoints

Notebook: `lab_12_checkpointing` | Compute: serverless or carsync_cluster | Time: ~2 min | Week 6

## 1. Concept
* Checkpoint folder of a streaming query: `metadata` (query id), `offsets/N` (planned end offset of batch N, written **before** the batch), `commits/N` (written **after** batch N succeeded), `state/<operator>/<partition>` for stateful queries (RocksDB), `sources/` for Auto Loader.
* Restart rule: last offset without commit -> replay that batch with the same offsets.
* Exactly-once = replayable source + checkpoint + idempotent sink. The Delta sink stores `txn(appId = query id, version = batch id)` in the commit and skips a batch it already wrote.
* Delta source offset: `reservoirId` (table id) + `reservoirVersion` (next table version to read) + `index` (file within the version).

## 2. Problem it solves / production symptoms
* Job crashed mid-batch: did we lose or duplicate data?
* "Fresh start" by deleting a checkpoint -> sink doubled.
* Stateful query (counts, dedup, joins) restarted with a changed partition count or a changed query -> state incompatible.

## 3. Fix in one line
One permanent checkpoint per query; never delete it to "fix" a job; if it is lost, repair the sink (RESTORE / MERGE dedupe) before continuing.

## 4. Why it happens (internals) - my run
* Run 1: `offsets/0` = `reservoirVersion 1` (read table version 0), `commits/0`; the count stream also has `state/0` with 201 entries (200 shuffle partitions + metadata).
* Restart after appending 5,000 rows: `offsets/1` = `reservoirVersion 2`; sink 10,000 -> 15,000; counts total 15,000 (old counts came from state).
* Crash simulation (delete `commits/1`): restart replayed batch 1; sink stayed **15,000** rows and **version 2** -> Delta skipped the duplicate batch.
* Deleted checkpoints: new query id = new `appId`, source read from version 0 -> append sink **30,000** rows (15,000 duplicates); complete-mode counts recomputed from the whole source = 15,000, still correct.
* Fix: `RESTORE TABLE l12_sink TO VERSION AS OF 2` -> 15,000; next run with 1,000 new rows -> 16,000 (incremental with the new checkpoint).

## 5. Reproduce
Run cells 2-7 in order; step 5 deletes one commit file, step 6 the whole checkpoints.

## 6. Measure (serverless, 23 Dec 2026)
| Metric | Before | After |
| --- | --- | --- |
| duplicate rows: deleted checkpoint vs crash replay with checkpoint | 15,000 | 0 |
| sink rows: after deleted checkpoint vs after RESTORE | 30,000 | 15,000 |

## 7. Production checklist
* Checkpoint path per query in a governed volume (AutoPulse: `/Volumes/autopulse_dev/ops/checkpoints/...`), never shared by two queries.
* Delta / idempotent sinks; for `foreachBatch` use `txnAppId` + `txnVersion` options or MERGE.
* Changes that need a new checkpoint: stateful operator / grouping keys, shuffle partitions of a stateful query, source change. Plan a backfill when you do it.
* Back up / do not VACUUM checkpoint folders; keep them out of `dbutils.fs.rm` cleanup scripts.
* Monitor `StreamingQueryProgress` (rows/s, batch duration, state rows) and alert on lag.

## 8. Common mistakes
* Deleting the checkpoint to fix an error -> full reprocess and duplicates.
* Same checkpoint for two different queries.
* Thinking a crash duplicates data in a Delta sink (it does not; non-idempotent sinks such as JDBC can).
* Changing `spark.sql.shuffle.partitions` for a stateful query and expecting it to apply (it is fixed in the checkpoint).

## 9. Interview questions
1. **What is in a checkpoint?** metadata, offsets, commits, state, sources.
2. **How do you get exactly-once with a Delta sink?** Replayable source + checkpoint + Delta txn idempotency (appId, batch id).
3. **A stream failed between write and commit. What happens on restart?** The batch is replayed; Delta skips it, so no duplicates.
4. **When must you start a new checkpoint?** Incompatible query change (stateful logic, keys, partitions, source); then backfill or `startingVersion`.
5. **How do you recover a sink after the checkpoint was deleted?** RESTORE to the last good version or dedupe with MERGE, then continue with the new checkpoint.

## 10. My notes
* My prediction:
* reservoirVersion in my offsets/1:
* My 3-line interview answer:
