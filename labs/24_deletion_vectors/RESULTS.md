# Lab 24 Deletion vectors: results

Run: 23 Dec 2026, serverless, notebook `lab_24_deletion_vectors` top to bottom: 5 checks PASS. Explanation: [README.md](README.md). Data files: [OUTPUTS.md](OUTPUTS.md).

## What the results prove
| Result | Proves |
| --- | --- |
| DV off: 16 files removed, 597,610 rows copied, 23.5 MB written | copy-on-write rewrites everything around a small DELETE |
| DV on: 16 DVs, 0 data bytes | merge-on-read marks rows instead of rewriting |
| UPDATE: 129,690 vs 23,558,617 bytes | only changed rows are written with DVs |
| 4,716 hidden rows still in the files | DELETE with DVs does not remove data physically |
| REORG PURGE -> 0 hidden rows, same data | PURGE is the physical cleanup step |

## Exact cell outputs

### 2. Build
```
autopulse_dev.lab.l24_dv: 16 files, 23.81 MB, DV = true
autopulse_dev.lab.l24_no_dv: 16 files, 23.81 MB, DV = false
rows matching the DELETE: 2,390 of 600,000
```

### 3. DELETE
| table | numRemovedFiles | numAddedFiles | numCopiedRows | numDeletionVectorsAdded | numAddedBytes | executionTimeMs |
| --- | --- | --- | --- | --- | --- | --- |
| DV on | 0 | 0 | 0 | 16 | 0 | 972 |
| DV off | 16 | 1 | 597610 | 0 | 23554321 | 2193 |
```
files after DELETE: DV on 16 | DV off 1
rows now: DV on 597,610 | DV off 597,610
```

### 4. UPDATE
| table | numRemovedFiles | numAddedFiles | numCopiedRows | numDeletionVectorsAdded | numAddedBytes | executionTimeMs |
| --- | --- | --- | --- | --- | --- | --- |
| DV on | 0 | 1 | 0 | 16 | 129690 | 1884 |
| DV off | 1 | 1 | 595284 | 0 | 23558617 | 2632 |

### 5. Break it (first 8 files of `l24_dv`)
| live_rows | rows_in_file | hidden_rows |
| --- | --- | --- |
| 37185 | 37500 | 315 |
| 2326 | 2326 | 0 |
| 37176 | 37500 | 324 |
| 37175 | 37500 | 325 |
| 37180 | 37500 | 320 |
| 37211 | 37500 | 289 |
| 37185 | 37500 | 315 |
| 37197 | 37500 | 303 |
```
rows deleted / updated but still physically in the DV table's files: about 4,716
```
The 2,326-row file is the new file written by the UPDATE. 4,716 = 2,390 deleted + 2,326 old versions of updated rows. (`rows_in_file` = max `row_index` + 1, so it can undercount by the rows at the very end of a file.)

### 6. Fix
```
REORG PURGE: removed 16 files, added 16, DVs removed 16, rows purged 4,716
hidden rows after PURGE: 0
DV table vs no-DV table: 0 different rows (same data, different physical layout)
```

### 7. Check and log
```
PASS: DV off: DELETE rewrote all 16 files, copied 597,610 rows
PASS: DV on: DELETE wrote 16 deletion vectors and no data files
PASS: UPDATE bytes written: DV on 129,690 vs DV off 23,558,617
PASS: problem reproduced: about 4,716 deleted / updated rows still in the files
PASS: REORG PURGE removed the hidden rows, data unchanged
logged 24_deletion_vectors | delete 0.4% rows | bytes_written: 23554321 -> 0 bytes
logged 24_deletion_vectors | delete 0.4% rows | rows_copied: 597610 -> 0 rows
logged 24_deletion_vectors | delete 0.4% rows | execution_ms: 2193 -> 972 ms
logged 24_deletion_vectors | purge hidden rows | hidden_rows: 4716 -> 0 rows
```

## Findings while building the lab
* The DV-off DELETE wrote 1 file instead of 16 (optimized writes), so later UPDATE on that table removed only 1 file.
* The output generator first saved `before_purge` after the REORG had run (DataFrames are lazy), giving 0 hidden rows; it now snapshots each DataFrame right after its cell.

## Related labs
* [Lab 03 VACUUM](../03_vacuum/README.md), [Lab 13 Delta log](../13_delta_log/README.md) (DV files in the log), [Lab 15 MERGE INTO](../15_merge_into/README.md), [Lab 25 concurrency](../25_concurrency_conflicts/README.md).

## Revision notes
* 
