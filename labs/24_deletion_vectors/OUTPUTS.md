# Lab 24 Deletion vectors: input vs step outputs

Data files: `/Volumes/autopulse_dev/lab/lab_outputs/24_deletion_vectors/` (Catalog Explorer > autopulse_dev > lab > Volumes > lab_outputs). Every CSV holds the first 1000 rows of one DataFrame, saved right after the cell that created it; `DATA.md` shows the first 100 rows of each as tables. Generated 23 Dec 2026 on serverless by running the notebook top to bottom with `log_metric` turned off. Numbers and cell outputs: [RESULTS.md](RESULTS.md); explanation: [README.md](README.md).

| # | File | Notebook cell | Variable | Rows (full) | Cols |
| --- | --- | --- | --- | --- | --- |
| 00 | `00_input_telematics_events.csv` | input table | `input_telematics_events` | 600,000 | 19 |
| 01 | `01_src.csv` | 2. Build | `src` | 600,000 | 19 |
| 02 | `02_delete_cmp.csv` | 3. DELETE | `delete_cmp` | 2 | 7 |
| 03 | `03_update_cmp.csv` | 4. UPDATE | `update_cmp` | 2 | 7 |
| 04 | `04_before_purge.csv` | 5. Break it | `before_purge` (rows per file) | 17 | 4 |
| 05 | `05_after_purge.csv` | 6. Fix | `after_purge` (rows per file) | 17 | 4 |
| 06 | `06_table_l24_dv.csv` | final state of lab table | `l24_dv` | 597,610 | 19 |
| 07 | `07_table_l24_no_dv.csv` | final state of lab table | `l24_no_dv` | 597,610 | 19 |

## How to compare
* 02 / 03: one row per table; compare `numCopiedRows` and `numAddedBytes` between DV on and DV off.
* 04 vs 05: same table before and after `REORG ... PURGE`; `hidden_rows` sums to 4,716 in 04 and 0 in 05 (new file names in 05).
* 00 vs 06 / 07: 600,000 - 2,390 deleted = 597,610 rows; rows with `event_id` starting `01` have `speed_kmph = 0`. 06 and 07 hold the same rows.
