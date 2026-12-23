# Lab 12 Checkpointing: results

Run: 23 Dec 2026, serverless, notebook `lab_12_checkpointing` top to bottom: 5 checks PASS. Explanation: [README.md](README.md). Data files: [OUTPUTS.md](OUTPUTS.md).

## What the results prove
| Result | Proves |
| --- | --- |
| restart read only 5,000 new rows; counts total 15,000 | offsets track the source version; state keeps aggregates |
| replay of batch 1: rows 15,000 -> 15,000, version 2 -> 2 | Delta sink txn idempotency: no duplicates after a crash |
| deleted checkpoint: 30,000 rows, 15,000 duplicates | append sink + new checkpoint = full reprocess |
| complete-mode counts still 15,000 | complete output mode recomputes and overwrites |
| RESTORE -> 15,000, next run 16,000 | recovery path |

## Exact cell outputs
```
===== 3. Run 1
sink: 10,000 rows
copy checkpoint  : ['__tmp_path_dir/', 'commits/', 'metadata', 'offsets/']
counts checkpoint: ['__tmp_path_dir/', 'commits/', 'metadata', 'offsets/', 'state/'] | state partitions: 201
offsets/0 source : {'sourceVersion': 1, 'reservoirId': '45c493ff-251e-41f0-ae82-f4ac697baace', 'reservoirVersion': 1, 'index': -1, 'isStartingVersion': False}
commits          : ['0', '__tmp_path_dir/']
metadata (query id): {"id":"6b0cc748-cebb-4a1d-97d0-b99806ff84e1"}

===== 4. Restart
sink 10,000 -> 15,000 rows | counts total 15,000 (state kept the old counts)
offsets: ['0', '1', '__tmp_path_dir/'] | offsets/1 source: {..., 'reservoirVersion': 2, 'index': -1, ...}
```
| event_type | count |
| --- | --- |
| CHARGING | 445 |
| FAULT | 776 |
| HEARTBEAT | 10731 |
| TRIP_END | 1549 |
| TRIP_START | 1499 |

```
===== 5. Crash replay
commits after the 'crash': ['0', '__tmp_path_dir/']
commits after restart: ['0', '1', '__tmp_path_dir/']
sink rows 15,000 -> 15,000; sink version 2 -> 2 (Delta skipped batch 1: txn already committed)

===== 6. Break it
append sink: 15,000 -> 30,000 rows, 15,000 duplicates (new query id = new txn appId, every source version read again)
complete-mode counts: total 15,000 (recomputed from the full source, still correct)

===== 7. Fix
after RESTORE to v2: 15,000 rows | next run with 1,000 new source rows: 16,000 rows (incremental again)

===== 8. Check and log
PASS: restart: only the 5,000 new rows read; stateful counts continued from state
PASS: crash replay: batch replayed, Delta sink skipped it (no duplicates, no new version)
PASS: problem reproduced: deleted checkpoint re-read all source versions, 15,000 duplicates
PASS: complete-mode aggregation is recomputed correctly without its checkpoint
PASS: fix: RESTORE to last good version, stream incremental again
logged 12_checkpointing | replay batch without commit | duplicate_rows: 15000 -> 0 rows
logged 12_checkpointing | deleted checkpoint, append sink | sink_rows: 30000 -> 15000 rows
```

## Notes
* Query ids and reservoir ids change on every run; versions and row counts are stable.
* Related: [Lab 11 Auto Loader](../11_auto_loader/README.md), [Lab 14 time travel](../14_time_travel/README.md) (RESTORE), [Lab 21 idempotency](../21_idempotency/README.md), [Lab 23 watermark](../23_watermark/README.md).

## Revision notes
* 
