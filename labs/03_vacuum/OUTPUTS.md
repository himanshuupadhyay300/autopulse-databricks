# Lab 03 VACUUM: input vs step outputs

Data files: `/Volumes/autopulse_dev/lab/lab_outputs/03_vacuum/` (Catalog Explorer > autopulse_dev > lab > Volumes > lab_outputs). Every CSV holds the first 1000 rows of one DataFrame from the notebook; `DATA.md` in the same folder shows the first 100 rows of each one as tables. `Rows (full)` is the full count. Generated 23 Dec 2026 on carsync_cluster by running the notebook top to bottom with `log_metric` turned off. Numbers and cell outputs are in [RESULTS.md](RESULTS.md), the explanation in [README.md](README.md).

| # | File | Notebook cell | Variable | Rows (full) | Cols |
| --- | --- | --- | --- | --- | --- |
| 00 | `00_input_telematics_events.csv` | input table | `input_telematics_events` | 600,000 | 19 |
| 01 | `01_src.csv` | 2. Build the problem: 1 write + 3 UPDATEs | `src` | 600,000 | 19 |
| 02 | `02_hist.csv` | 2. Build the problem: 1 write + 3 UPDATEs | `hist` | 5 | 15 |
| 03 | `03_dry_zero.csv` | 4. Safety check: RETAIN 0 HOURS is refused | `dry_zero` | 8 | 1 |
| 04 | `04_table_l03_telematics.csv` | final state of lab table | `table_l03_telematics` | 600,000 | 19 |

## How to compare
* 00 vs 04: same 600,000 rows and columns. The UPDATEs set `speed_kmph = speed_kmph + 0`, and VACUUM never changes the current version. The sum of speed_kmph is 36,510,690.6 before and after.
* 02 is the Delta history (CREATE, SET TBLPROPERTIES, 3 UPDATEs). `operationMetrics.numRemovedFiles` = 4, 2, 2 = the 8 dead files.
* 03 lists the 8 file paths VACUUM would delete (`RETAIN 0 HOURS DRY RUN`). In the notebook, VACUUM END reports `numDeletedFiles = 8`: the same files.
* 02 was saved right after cell 2, so it has 5 rows. The VACUUM START / END rows (versions 5 and 6) are added later in cell 5 and are shown in RESULTS.md.
