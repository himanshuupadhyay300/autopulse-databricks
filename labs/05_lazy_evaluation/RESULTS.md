# Lab 05 Lazy evaluation: saved results

Run: 23 Dec 2026, 04:46 UTC | Compute: serverless (Photon) | All checks: PASS
Timings change from run to run. Concepts: `README.md` in this folder.

## What these results prove
| Result | Meaning |
| --- | --- |
| 6 transformations in 1 ms | transformations only build a plan; nothing is read |
| PhotonScan ReadSchema has 3 columns of 19; filter pushed into the scan | the optimizer (Catalyst) prunes columns and pushes filters down before running |
| count() 0.41s, collect() 0.44s | every action re-runs the whole plan from the source |
| reading the saved result 0.38s | materialize once when reused many times |
| 20 actions in a Python loop 7.51s vs 1 grouped query 0.41s (18.4x) | each action is a separate Spark job; loops of actions are the classic anti-pattern |

## Cell outputs (exact)
### 2. Transformations only build a plan
```
6 transformations defined in 1 ms -> nothing was read yet
```
### 3. Read the optimized plan
```
+- PhotonScan parquet autopulse_dev.silver.telematics_events (1)
(1) PhotonScan parquet autopulse_dev.silver.telematics_events
ReadSchema: struct<event_ts:timestamp,speed_kmph:double,event_date:date>
filter pushed into the scan: True
columns read (of 19): 3
```
### 4. Every action re-runs the plan
```
action 1: count(): 0.41s
action 2: collect(): 0.44s
Both actions read and aggregated the table from scratch.
Fix when reused many times: write the result once to a table (or df.cache() on classic, lab 07).
reading the saved result: 0.38s
```
### 5. Break it: action inside a Python loop
```
20 actions in a loop: 7.51s
1 grouped action: 0.41s
loop is 18.4x slower; same answer: True
```
### 7. Check and log
```
PASS: transformations are lazy (1 ms)
PASS: filter speed_kmph > 120 pushed down into the scan
PASS: loop of actions slower than one query (7.5s vs 0.4s)
```

## All runs in autopulse_dev.ops.lab_metrics
| scenario | metric | before | after | unit | measured_at (UTC) |
| --- | --- | --- | --- | --- | --- |
| recompute vs saved result | query_seconds | 0.512 | 0.392 | seconds | 2026-12-22 14:59 |
| driver loop vs grouped query | query_seconds | 9.133 | 0.591 | seconds | 2026-12-22 14:59 |
| recompute vs saved result | query_seconds | 0.442 | 0.384 | seconds | 2026-12-23 04:46 |
| driver loop vs grouped query | query_seconds | 7.512 | 0.409 | seconds | 2026-12-23 04:46 |

## Cross-links for revision
* Lab 07 caching: the classic-cluster answer to "every action re-runs the plan".
* Lab 09 shuffle: reading the plan (Exchange nodes) uses the same explain skills.

## My revision notes
* 
