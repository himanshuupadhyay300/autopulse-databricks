# Lab 07 Caching: input vs step outputs

Data files: `/Volumes/autopulse_dev/lab/lab_outputs/07_caching/` (Catalog Explorer > autopulse_dev > lab > Volumes > lab_outputs). Every CSV holds the first 1000 rows of one DataFrame from the notebook; `DATA.md` in the same folder shows the first 100 rows of each one as tables. `Rows (full)` is the full count. Generated 23 Dec 2026 on carsync_cluster by running the notebook top to bottom with `log_metric` turned off. Timings for the 5 reports (no cache vs cache) are in [RESULTS.md](RESULTS.md), the explanation in [README.md](README.md).

| # | File | Notebook cell | Variable | Rows (full) | Cols |
| --- | --- | --- | --- | --- | --- |
| 00 | `00_input_telematics_events.csv` | input table | `input_telematics_events` | 600,000 | 19 |
| 01 | `01_input_vehicles.csv` | input table | `input_vehicles` | 15,400 | 16 |
| 02 | `02_veh.csv` | 2. Slow: 5 reports, no cache | `veh` | 15,400 | 3 |
| 03 | `03_df.csv` | 3. Fix: cache once, reuse | `df` | 600,000 | 23 |

## How to compare
* 01 -> 02: vehicles cut down to vin, model, powertrain.
* 00 + 02 -> 03: the enriched DataFrame that gets cached: 600,000 events joined to vehicles (19 + 2 columns) plus derived columns = 23 columns. Row count is unchanged by the join (every event VIN exists in vehicles).
* The 5 report results are computed inline and printed (not stored in variables), so they are in RESULTS.md, not in a CSV. Caching changes speed, not results: the reports print the same numbers with and without cache.
