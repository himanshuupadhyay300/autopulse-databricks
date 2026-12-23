# Lab 27 repartition vs coalesce: input vs step outputs

Data files: `/Volumes/autopulse_dev/lab/lab_outputs/27_repartition_coalesce/` (Catalog Explorer > autopulse_dev > lab > Volumes > lab_outputs). Every CSV holds the first 1000 rows of one DataFrame from the notebook; `DATA.md` in the same folder shows the first 100 rows of each one as tables. `Rows (full)` is the full count. Generated 23 Dec 2026 on serverless by running the notebook top to bottom with `log_metric` turned off. File counts and timings are in [RESULTS.md](RESULTS.md), the explanation in [README.md](README.md).

| # | File | Notebook cell | Variable | Rows (full) | Cols |
| --- | --- | --- | --- | --- | --- |
| 00 | `00_input_telematics_events.csv` | input table | `input_telematics_events` | 600,000 | 19 |
| 01 | `01_tel.csv` | 2. Output file count and plan | `tel` | 600,000 | 19 |
| 02 | `02_rep.csv` | 2. Output file count and plan | `rep` | 600,000 | 19 |
| 03 | `03_coa.csv` | 2. Output file count and plan | `coa` | 600,000 | 19 |
| 04 | `04_early.csv` | 4. Break it: coalesce(1) too early | `early` | 600,000 | 20 |
| 05 | `05_late.csv` | 4. Break it: coalesce(1) too early | `late` | 600,000 | 20 |
| 06 | `06_table_l27_coalesce2.csv` | final state of lab table | `table_l27_coalesce2` | 600,000 | 19 |
| 07 | `07_table_l27_repartition50.csv` | final state of lab table | `table_l27_repartition50` | 600,000 | 19 |

## How to compare
* 00, 01, 02, 03, 06, 07 all have 600,000 rows and the same 19 columns. `repartition(50)` and `coalesce(2)` move rows between partitions and files but never change, add or drop rows.
* The first 1000 rows differ between 02 and 03 (and between 06 and 07): repartition shuffles rows round robin, so the row order changes. Sort by `event_id` to see they hold the same rows.
* 04 vs 05: same 600,000 rows + 1 hash column. coalesce(1) early vs repartition(1) late changes only the time (RESULTS.md), not the values.
