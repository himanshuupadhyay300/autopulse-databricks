# Lab 01 OPTIMIZE: input vs step outputs

Data files: `/Volumes/autopulse_dev/lab/lab_outputs/01_optimize/` (Catalog Explorer > autopulse_dev > lab > Volumes > lab_outputs). Every CSV holds the first 1000 rows of one DataFrame from the notebook; `DATA.md` in the same folder shows the first 100 rows of each one as tables. `Rows (full)` is the full count. Generated 23 Dec 2026 by running the notebook top to bottom with `log_metric` turned off (ops.lab_metrics unchanged). Timings and file counts are in [RESULTS.md](RESULTS.md), the explanation in [README.md](README.md).

The CSVs live in a UC volume, not in this Git folder, so the repo does not fill up with data files (1-4 MB per lab).

| # | File | Notebook cell | Variable | Rows (full) | Cols |
| --- | --- | --- | --- | --- | --- |
| 00 | `00_input_telematics_events.csv` | input table | `input_telematics_events` | 600,000 | 19 |
| 01 | `01_src.csv` | 2. Build the problem: 40 small appends | `src` | 600,000 | 19 |
| 02 | `02_table_l01_telematics.csv` | final state of lab table | `table_l01_telematics` | 640,000 | 19 |

## How to compare
* 00 vs 01: same 600,000 rows and 19 columns. The source is not changed; only the way it is written to disk is (40 small appends -> many small files).
* 00 vs 02: the lab table has 640,000 rows. The extra 40,000 rows come from the extra small appends in later cells (Delta history: a CREATE TABLE AS SELECT plus 59 small WRITE operations that add up to 640,000 rows). The data matches the input, column for column.
* OPTIMIZE does not change the data, only the file layout. So the row values in 02 look like 00. The difference shows up in the file counts in RESULTS.md, not in the CSVs.
