# Lab 21 Idempotency: results

Run: 23 Dec 2026, serverless, notebook `lab_21_idempotency` top to bottom: 5 checks PASS. Explanation: [README.md](README.md). Data files: [OUTPUTS.md](OUTPUTS.md).

## What the results prove
| Write | Run twice / three times | Proves |
| --- | --- | --- |
| append | day 2 = 240,000 events | append is not rerun-safe |
| replaceWhere | day 2 = 120,000 | slice replacement is idempotent |
| replaceWhere with other-day rows | DELTA_REPLACE_WHERE_MISMATCH, unchanged | invariant protects other slices |
| INSERT REPLACE WHERE | day 3 once | SQL form works the same |
| txnAppId/txnVersion | 1 commit | Delta skips already committed versions |

## Exact cell outputs
```
===== 2. Setup
rows per day (vins with events): {'2026-01-01': 10000, '2026-01-02': 10565, '2026-01-03': 11173} | source events per day: 120,000

===== 3. Break it
after append + retry: {'2026-01-02': (21130, 240000), '2026-01-01': (10000, 120000)}
dashboard: day 2 shows 240,000 events instead of 120,000

===== 4. Fix 1: replaceWhere
after replaceWhere x3: {'2026-01-02': (10565, 120000), '2026-01-01': (10000, 120000)}
replaceWhere with rows of another day: DELTA_REPLACE_WHERE_MISMATCH.INVARIANT_VIOLATION | table unchanged: True

===== 5. Fix 2: INSERT INTO ... REPLACE WHERE
after INSERT REPLACE WHERE x2: {'2026-01-03': (11173, 120000), '2026-01-02': (10565, 120000), '2026-01-01': (10000, 120000)}

===== 6. Fix 3: txnAppId / txnVersion
2 appends with the same txnVersion -> 1 commit(s), 10,565 rows

===== 7. Check and log
PASS: problem reproduced: retrying an append doubles day 2 (240,000 events)
PASS: replaceWhere x3: day 2 back to 120,000 events, day 1 untouched
PASS: replaceWhere rejects rows outside the predicate (DELTA_REPLACE_WHERE_MISMATCH.INVARIANT_VIOLATION)
PASS: INSERT REPLACE WHERE x2: day 3 loaded once
PASS: same txnAppId/txnVersion twice: second append skipped
logged 21_idempotency | retry of daily load | day_events: 240000 -> 120000 events
logged 21_idempotency | duplicate append same batch | commits: 2 -> 1 commits
```

## Notes
* The lab was run twice while building (output snapshot cells added); duplicate rows in `ops.lab_metrics` were removed, 1 row per metric remains.
* Related: [Lab 15](../15_merge_into/README.md), [Lab 19](../19_scd2/README.md), [Lab 30 repair runs](../30_task_values_repair/README.md).

## Revision notes
* 
