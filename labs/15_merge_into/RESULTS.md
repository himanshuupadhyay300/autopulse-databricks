# Lab 15 MERGE INTO: results

Run: 23 Dec 2026, serverless, notebook `lab_15_merge_into` top to bottom: 5 checks PASS. Explanation: [README.md](README.md). Data files: [OUTPUTS.md](OUTPUTS.md).

## What the results prove
| Result | Proves |
| --- | --- |
| upsert 2,000 updated / 1,000 inserted, 0 copied | DVs: only changed rows written |
| rerun: 3,000 updated, 0 inserted | unconditional UPDATE SET * rewrites unchanged rows |
| duplicate keys -> DELTA_MULTIPLE_SOURCE_ROW_MATCHING_TARGET_ROW_IN_MERGE | source must be unique per key |
| fixed MERGE 500 updated, rerun 0 / 0 files | dedupe + change condition |
| 25 -> 6 target files with date predicate | pruning via data skipping |

## Exact cell outputs
```
===== 2. Setup
target: 600,000 rows in 25 files | source: 3,000 rows
target files to read: ON key only 25, ON key AND event_date 6

===== 3. Upsert
{'numSourceRows': 3000, 'numTargetRowsUpdated': 2000, 'numTargetRowsInserted': 1000, 'numTargetRowsCopied': 0, 'numTargetFilesAdded': 2, 'numTargetFilesRemoved': 0, 'numTargetDeletionVectorsAdded': 1, 'numTargetBytesAdded': 111378, 'executionTimeMs': 2397}
target rows: 601,000

===== 4. Rerun the same MERGE
{'numSourceRows': 3000, 'numTargetRowsUpdated': 3000, 'numTargetRowsInserted': 0, 'numTargetRowsCopied': 0, 'numTargetFilesAdded': 2, 'numTargetFilesRemoved': 2, 'numTargetDeletionVectorsAdded': 0, 'numTargetBytesAdded': 111426, 'executionTimeMs': 1937}
target rows: 601,000 (idempotent: no new rows) but 3,000 rows rewritten for nothing

===== 5. Break it
source 3,500 rows, 500 keys twice -> MERGE error:
[DELTA_MULTIPLE_SOURCE_ROW_MATCHING_TARGET_ROW_IN_MERGE] Cannot perform Merge as multiple source rows matched and attempted to modify the same

===== 6. Fix
fixed MERGE      : {'numSourceRows': 3000, 'numTargetRowsUpdated': 500, 'numTargetRowsInserted': 0, 'numTargetRowsCopied': 0, 'numTargetFilesAdded': 1, 'numTargetFilesRemoved': 0, 'numTargetDeletionVectorsAdded': 1, 'numTargetBytesAdded': 21737, 'executionTimeMs': 2277}
fixed MERGE rerun: {'numSourceRows': 3000, 'numTargetRowsUpdated': 0, 'numTargetRowsInserted': 0, 'numTargetRowsCopied': 0, 'numTargetFilesAdded': 0, 'numTargetFilesRemoved': 0, 'numTargetDeletionVectorsAdded': 0, 'numTargetBytesAdded': 0, 'executionTimeMs': 2246}
history: ['CREATE TABLE AS SELECT', 'MERGE', 'MERGE', 'MERGE', 'OPTIMIZE', 'MERGE'] | files now: 2 (auto compaction may have run an OPTIMIZE between the MERGEs)
target rows: 601,000; rows equal to the latest source row: 3,000 of 3,000

===== 7. Check and log
PASS: upsert: 2,000 updated, 1,000 inserted
PASS: unconditional rerun rewrites all 3,000 matched rows, inserts none
PASS: problem reproduced: duplicate source keys fail the MERGE
PASS: fix: only the 500 changed rows rewritten; rerun writes nothing
PASS: target correct (601,000 rows, latest version of every key); date predicate prunes files
logged 15_merge_into | rerun same MERGE | rows_rewritten: 3000 -> 0 rows
logged 15_merge_into | target pruning | target_files_read: 25 -> 6 files
logged 15_merge_into | duplicate source keys | merge_failures: 1 -> 0 runs
```

## Notes
* The first build measured files after the MERGEs and got 2 vs 2, because auto compaction had already compacted the table. Pruning is now measured right after setup.
* `numTargetDeletionVectorsAdded` was 2 in one run and 1 in another (depends on how the changed rows fall into files); row counts are stable.
* Related: [Lab 19 SCD2](../19_scd2/README.md), [Lab 20 CDF](../20_change_data_feed/README.md), [Lab 21 idempotency](../21_idempotency/README.md), [Lab 24 deletion vectors](../24_deletion_vectors/README.md).

## Revision notes
* 
