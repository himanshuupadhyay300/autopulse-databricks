# Lab 26 Spill / memory: input vs step outputs

Data files: `/Volumes/autopulse_dev/lab/lab_outputs/26_spill_memory/` (Catalog Explorer > autopulse_dev > lab > Volumes > lab_outputs). Every CSV holds the first 1000 rows of one DataFrame from the notebook; `DATA.md` in the same folder shows the first 100 rows of each one as tables. `Rows (full)` is the full count. Generated 23 Dec 2026 on carsync_cluster by running the notebook top to bottom with `log_metric` turned off. Sort timings are in [RESULTS.md](RESULTS.md), the explanation in [README.md](README.md).

| # | File | Notebook cell | Variable | Rows (full) | Cols |
| --- | --- | --- | --- | --- | --- |
| 00 | `00_input_telematics_events.csv` | input table | `input_telematics_events` | 600,000 | 19 |
| 01 | `01_wide.csv` | 2. Build the wide table | `wide` | 4,800,000 | 7 |
| 02 | `02_table_l26_wide.csv` | final state of lab table | `table_l26_wide` | 4,800,000 | 7 |

## How to compare
* 00 -> 01: 600,000 events x 8 copies = 4,800,000 rows. 5 input columns are kept, plus `copy` (0-7) and `pad` (a sha2 string to make rows wide).
* 01 vs 02: the same rows written to `l26_wide` (334 MB).
* The sort experiments (1 vs 32 partitions) only time a sort and do not save new data. Results are in RESULTS.md; the spill numbers are for you to read in the Spark UI.
