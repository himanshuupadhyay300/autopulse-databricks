# Lab 18 Schema evolution: input vs step outputs

Data files: `/Volumes/autopulse_dev/lab/lab_outputs/18_schema_evolution/` (CSV = first 1000 rows of each DataFrame right after its cell; `DATA.md` = first 100 rows as tables). Generated 23 Dec 2026 on serverless with `labs/_lab_runner.py` (`log_metric` off).

| # | File | Notebook cell | Variable | Rows (full) | Cols |
| --- | --- | --- | --- | --- | --- |
| 00 | `00_input_vehicles.csv` | input table | `silver.vehicles` | 15,400 | 16 |
| 01 | `01_new_cols.csv` | 3. New column | `new_cols` (+ `battery_kwh`) | 100 | 5 |
| 02 | `02_big_year.csv` | 4. Wider type | `big_year` (`model_year` = 3,000,000,000) | 5 | 5 |
| 03 | `03_bad_type.csv` | 5. Wrong type | `bad_type` (`battery_kwh` = 'big') | 5 | 5 |
| 04 | `04_history.csv` | 7. MERGE | `history` | 7 | 2 |
| 05 | `05_table_l18_vehicles.csv` | final state | `l18_vehicles` | 15,505 | 6 |

## How to compare
* 00 has 16 columns; the lab table starts with 4 (`vin, model, model_year, msrp`) and ends with 6 in 05 (`list_price` renamed from `msrp`, `battery_kwh`, `warranty_years` added).
* 01 rows (`N` + vin) are the only rows with `battery_kwh` = 77.4 in 05; 02 rows (`B` + vin) the only ones with `model_year` 3,000,000,000; 03 rows never reach the table.
* 04 lists the 7 table versions in order.
