# Lab 14 Time travel: results

Run: 23 Dec 2026, serverless, notebook `lab_14_time_travel` top to bottom: 7 checks PASS. Explanation: [README.md](README.md). Data files: [OUTPUTS.md](OUTPUTS.md).

## What the results prove
| Result | Proves |
| --- | --- |
| v0 sum 7,304,891.2, v1 sum 0.0 | old versions stay readable after an UPDATE |
| TIMESTAMP AS OF v0 commit time = v0 | timestamp travel picks the version at or before the time |
| 104,277 of 120,000 updated rows changed | a key join between versions sizes the real damage |
| RESTORE to v0: 360,000 -> 240,000 rows | RESTORE undoes everything after the version, including good data |
| RESTORE is version 4, RESTORE to v2 works | history is kept; you can restore forward |
| MERGE updated 104,277 rows; final 360,000 rows, sum 7,304,891.2 | surgical repair keeps the good append |
| version 99 / timestamp 2020 errors | time travel only within the available history |

## Exact cell outputs (first run)

### 2. Build
| version | timestamp | operation | numOutputRows | numUpdatedRows |
| --- | --- | --- | --- | --- |
| 0 | 2026-12-23 06:09:27.702 | CREATE TABLE AS SELECT | 240000 | |
| 1 | 2026-12-23 06:09:30.718 | UPDATE | | 120000 |
| 2 | 2026-12-23 06:09:32.115 | WRITE | 120000 | |

### 3. Query versions
```
VERSION AS OF 0: {'rows': 240000, 'bad_day_speed_sum': 7304891.2, 'days': 2}
VERSION AS OF 1: {'rows': 240000, 'bad_day_speed_sum': 0.0, 'days': 2}
VERSION AS OF 2: {'rows': 360000, 'bad_day_speed_sum': 0.0, 'days': 3}
TIMESTAMP AS OF '2026-12-23 06:09:27.702000' (commit time of v0) -> {'rows': 240000, 'bad_day_speed_sum': 7304891.2, 'days': 2}
reader option versionAsOf=1 rows: 240000
```

### 4. Find the damage
```
rows touched by the UPDATE: 120,000 | rows whose value really changed: 104,277
(rows that already had speed 0 were updated to the same value)
```
| event_id | old_speed | new_speed |
| --- | --- | --- |
| 00000edf663687a7ff4d2b4dc7891914 | 31.5 | 0.0 |
| 0000b65a52816f6719b81a6b8715366f | 124.2 | 0.0 |
| 000152eee324f0f14ad5ee68b00e41b7 | 74.0 | 0.0 |
| 000354976be13f8163d515c553714365 | 93.5 | 0.0 |
| 0003758cd2f57172e2d1ced942075476 | 130.0 | 0.0 |

### 5. Break it: RESTORE to version 0
```
RESTORE metrics: {'table_size_after_restore': 10085650, 'num_of_files_after_restore': 1, 'num_removed_files': 2, 'num_restored_files': 1, 'removed_files_size': 14279999, 'restored_files_size': 10085650}
after RESTORE to v0: {'rows': 240000, 'bad_day_speed_sum': 7304891.2, 'days': 2}
the bug is gone, but so are the 120,000 good rows appended in v2 (day 2026-01-03)
history is NOT rewritten, RESTORE is a new version: Row(version=4, operation='RESTORE')
```

### 6. Fix: RESTORE forward + MERGE
```
after RESTORE to v2: {'rows': 360000, 'bad_day_speed_sum': 0.0, 'days': 3}
MERGE metrics: {'num_affected_rows': 104277, 'num_updated_rows': 104277, 'num_deleted_rows': 0, 'num_inserted_rows': 0}
after repair: {'rows': 360000, 'bad_day_speed_sum': 7304891.2, 'days': 3}
```
History after the second run (`restored_to` = operationParameters.version):
| version | operation | restored_to | auto |
| --- | --- | --- | --- |
| 0 | CREATE TABLE AS SELECT | | |
| 1 | UPDATE | | |
| 2 | WRITE | | |
| 3 | OPTIMIZE | | true |
| 4 | RESTORE | 0 | |
| 5 | RESTORE | 2 | |
| 6 | MERGE | | |
| 7 | OPTIMIZE | | true |

### 7. Limits
```
VERSION AS OF 99   -> [DELTA_VERSION_NOT_FOUND] Cannot time travel Delta table to version 99. Available versions: [0, 6].
TIMESTAMP 2020     -> [DELTA_TIMESTAMP_EARLIER_THAN_COMMIT_RETENTION] The provided timestamp (2020-01-01 00:00:00.0) is before the earliest version available to
delta.logRetentionDuration       : default interval 30 days (log / versions)
delta.deletedFileRetentionDuration: default interval 7 days (VACUUM, data files)
```

### 8. Check and log
```
PASS: version 1 has the bug, version 0 still has the old speeds
PASS: TIMESTAMP AS OF the v0 commit time returns version 0
PASS: diff found 104,277 really changed rows of 120,000 updated
PASS: RESTORE to v0 removed the bug and the good append
PASS: MERGE repaired exactly the damaged rows
PASS: final table = good append kept + old speeds back
PASS: time travel outside the history fails with an error
logged 14_time_travel | restore to v0 | rows: 360000 -> 240000 rows
logged 14_time_travel | restore v2 + merge from v0 | bad_day_speed_sum: 0.0 -> 7304891.2 kmph
```

## Findings while building the lab
* An automatic `OPTIMIZE` (`auto = true`) was committed as version 3 between my writes and again after the MERGE (version 7). RESTORE metrics: restoring v0 re-added the 1 file of version 0 (`num_restored_files` 1) and removed the 2 current files (`num_removed_files` 2); no data was copied. Look versions up in history; do not count them.
* The second run (output generation) gave the same rows and sums; final table 360,000 rows, bad-day sum 7,304,891.2.

## Related labs
* [Lab 03 VACUUM](../03_vacuum/README.md): what ends time travel.
* [Lab 13 Delta log](../13_delta_log/README.md): how versions are stored.
* [Lab 15 MERGE INTO](../15_merge_into/README.md) and [Lab 20 CDF](../20_change_data_feed/README.md).

## Revision notes
* 
