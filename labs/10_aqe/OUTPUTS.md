# Lab 10 AQE: input vs step outputs

Data files: `/Volumes/autopulse_dev/lab/lab_outputs/10_aqe/` (Catalog Explorer > autopulse_dev > lab > Volumes > lab_outputs). Every CSV holds the first 1000 rows of one DataFrame from the notebook; `DATA.md` in the same folder shows the first 100 rows as a table. `Rows (full)` is the full count. Generated 23 Dec 2026 on carsync_cluster by running the notebook top to bottom with `log_metric` turned off. Partition counts and AQE off/on timings are in [RESULTS.md](RESULTS.md), the explanation in [README.md](README.md).

| # | File | Notebook cell | Variable | Rows (full) | Cols |
| --- | --- | --- | --- | --- | --- |
| 00 | `00_input_telematics_events.csv` | input table | `input_telematics_events` | 600,000 | 19 |
| 01 | `01_tel.csv` | 2. AdaptiveSparkPlan in the plan | `tel` | 600,000 | 19 |

## How to compare
* 00 vs 01: identical data; `tel` is the input table.
* The lab's results are plans, partition counts and timings that are computed and printed inline (no new DataFrame variables). They are in RESULTS.md. AQE never changes the answer of a query, only how it runs, so there is no step data file to compare.
