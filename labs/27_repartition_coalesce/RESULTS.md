# Lab 27 repartition vs coalesce: saved results

Run: 23 Dec 2026, 04:50 UTC | Compute: serverless (Photon) | All checks: PASS
Timings change from run to run; file counts and plan facts are stable. Concepts: `README.md` in this folder.

## What these results prove
| Result | Meaning |
| --- | --- |
| repartition(50): 2 Exchange (RoundRobinPartitioning(50)); coalesce(2): 0 Exchange | repartition is a full shuffle; coalesce only merges existing partitions |
| files written: 50 vs 1 | repartition(50) gives exactly 50 files; coalesce(2) gave 1 because the input had fewer partitions (coalesce is an upper bound) |
| files now: 2 vs 1 | **auto compaction** merged the 50 files right after the write (history: OPTIMIZE, auto=true) |
| repartition('event_date') -> 1 partition | no n given: AQE coalesced the tiny shuffle output into 1 |
| repartition(8,'event_date'): 4 non-empty, 4 empty, [240000,120000,120000,120000] | hash partitioning: 5 keys cannot fill 8 partitions; 2 dates collided into one (240,000) |
| repartition(8) round robin: 75,000 each | round robin balances perfectly but does not co-locate keys |
| coalesce(1) early 4.27s vs repartition(1) late 2.14s | coalesce(1) before heavy work forces ALL the work onto 1 task; repartition at the end keeps the heavy work parallel |

### Surprise in this run (and the fix)
The first re-run failed its check: DESCRIBE DETAIL showed 2 files instead of 50. Delta history showed `OPTIMIZE` with `auto=true` right after each write: Databricks auto compaction. The notebook now writes with `optimizeWrite=false` and reads the file count of the write from `DESCRIBE HISTORY operationMetrics.numFiles`. Interview point: "on Databricks, check DESCRIBE HISTORY before concluding what a write produced; the platform may already fix small files".

## Cell outputs (exact)
### 2. Output file count and plan
```
repartition(50): 2 Exchange | coalesce(2): 0 Exchange
+- PhotonShuffleExchangeSource false
+- PhotonShuffleExchangeSink RoundRobinPartitioning(50)
write repartition(50): 2.62s
write coalesce(2): 3.02s
files written: repartition(50) -> 50 | coalesce(2) -> 1
files now (after any auto compaction): 2 | 1
```
### 3. Repartition by column: rows per partition
```
repartition('event_date')    -> non-empty partitions: 1 [600000]
  (no n given: AQE may coalesce the shuffle output; on 24 MB serverless merged everything into 1 partition)
repartition(8, 'event_date') -> non-empty: 4 | empty: 4 | rows: [240000, 120000, 120000, 120000]
Hash partitioning puts all rows of a key in ONE partition: 5 keys can never fill 8 partitions,
and two dates may land in the same partition (double size). Use it to co-locate keys, not to balance.
repartition(8) round robin    -> rows: [75000, 75000, 75000, 75000, 75000, 75000, 75000, 75000]
```
### 4. Break it: coalesce(1) too early
```
coalesce(1) BEFORE heavy work: 4.27s
heavy work, THEN repartition(1): 2.14s
Exchange: coalesce-early 0 | repartition-late 2
Rule: coalesce only at the very end to cut output files; if the step before it is heavy, use repartition.
```
### 6. Check and log
```
PASS: files: repartition(50) -> 50, coalesce(2) -> 1
PASS: repartition shuffles, coalesce does not
PASS: hash repartition of 5 keys into 8 partitions leaves 4 empty
```

## All runs in autopulse_dev.ops.lab_metrics
| scenario | metric | before | after | unit | measured_at (UTC) |
| --- | --- | --- | --- | --- | --- |
| output files | num_files | 50 | 1 | files | 2026-12-23 03:41 |
| coalesce(1) early vs repartition(1) late | query_seconds | 5.236 | 2.572 | seconds | 2026-12-23 03:42 |
| coalesce(1) early vs repartition(1) late | query_seconds | 4.273 | 2.137 | seconds | 2026-12-23 04:50 |
| output files | num_files | 50 | 1 | files | 2026-12-23 04:50 |

## Cross-links for revision
* Lab 01 OPTIMIZE: manual compaction; here Databricks did it automatically.
* Lab 09 shuffle: Exchange nodes; Lab 06: files per partition folder.

## My revision notes
* 
