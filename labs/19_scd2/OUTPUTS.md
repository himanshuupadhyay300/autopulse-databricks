# Lab 19 SCD2: input vs step outputs

Data files: `/Volumes/autopulse_dev/lab/lab_outputs/19_scd2/` (CSV = first 1000 rows of each DataFrame right after its cell; `DATA.md` = first 100 rows as tables). Generated 23 Dec 2026 on serverless with `labs/_lab_runner.py` (`log_metric` off).

| # | File | Notebook cell | Variable | Rows (full) | Cols |
| --- | --- | --- | --- | --- | --- |
| 00 | `00_input_vehicles.csv` | input table | `silver.vehicles` | 15,400 | 16 |
| 01 | `01_vins.csv` | 2. Setup | `vins` (first 1,050 by vin, `n`) | 1,050 | 5 |
| 02 | `02_batch1.csv` | 2. Setup | `batch1` (n 1-1000) | 1,000 | 5 |
| 03 | `03_changed.csv` | 2. Setup | `changed` (n 1-200, msrp + 1000) | 200 | 5 |
| 04 | `04_resent.csv` | 2. Setup | `resent` (n 201-300, unchanged) | 100 | 5 |
| 05 | `05_new_vins.csv` | 2. Setup | `new_vins` (n 1001-1050) | 50 | 5 |
| 06 | `06_batch2.csv` | 2. Setup | `batch2` = 03 + 04 + 05 | 350 | 5 |
| 07 | `07_pit.csv` | 6. Point in time | `pit` | 2 | 2 |
| 08 | `08_history_probe.csv` | 6. Point in time | `history_probe` | 2 | 5 |
| 09 | `09_table_l19_dim.csv` | final state | `l19_dim` (SCD2 with hash) | 1,250 | 8 |
| 10 | `10_table_l19_dim_naive.csv` | final state | `l19_dim_naive` | 1,350 | 8 |
| 11 | `11_table_l19_dim_scd1.csv` | final state | `l19_dim_scd1` | 1,050 | 8 |

## How to compare
* 02 vs 03: same vins, `msrp` + 1000.
* 09: each vin of 03 has 2 rows (closed 2026-02-01 + current); vins of 04 one row; 10 has 2 rows for vins of 04 too, with identical `row_hash`.
* 11: one row per vin, `msrp` already the new value for 03 vins.
