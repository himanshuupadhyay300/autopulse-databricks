# Lab 05 Lazy evaluation: input vs step outputs

Data files: `/Volumes/autopulse_dev/lab/lab_outputs/05_lazy_evaluation/` (Catalog Explorer > autopulse_dev > lab > Volumes > lab_outputs). Every CSV holds the first 1000 rows of one DataFrame from the notebook; `DATA.md` in the same folder shows the first 100 rows of each one as tables. `Rows (full)` is the full count. Generated 23 Dec 2026 by running the notebook top to bottom with `log_metric` turned off. Timings are in [RESULTS.md](RESULTS.md), the explanation in [README.md](README.md).

| # | File | Notebook cell | Variable | Rows (full) | Cols |
| --- | --- | --- | --- | --- | --- |
| 00 | `00_input_telematics_events.csv` | input table | `input_telematics_events` | 600,000 | 19 |
| 01 | `01_df.csv` | 2. Transformations only build a plan | `df` | 120 | 4 |
| 02 | `02_table_l05_overspeed.csv` | final state of lab table | `table_l05_overspeed` | 120 | 4 |

## How to compare
* 00 -> 01: 600,000 events become 120 rows (5 dates x 24 hours) with `overspeed_events` and `max_mph`. The plan in `df` runs only when an action is called.
* 01 vs 02: the two files are identical (checked with pandas `equals`). Writing the DataFrame to `l05_overspeed` stores exactly what the plan computes. Each action re-runs the plan, and the answer stays the same.
