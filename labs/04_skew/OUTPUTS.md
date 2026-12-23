# Lab 04 Skew: input vs step outputs

Data files: `/Volumes/autopulse_dev/lab/lab_outputs/04_skew/` (Catalog Explorer > autopulse_dev > lab > Volumes > lab_outputs). Every CSV holds the first 1000 rows of one DataFrame from the notebook; `DATA.md` in the same folder shows the first 100 rows of each one as tables. `Rows (full)` is the full count. Generated 23 Dec 2026 on carsync_cluster by running the notebook top to bottom with `log_metric` turned off. Timings and task skew are in [RESULTS.md](RESULTS.md), the explanation in [README.md](README.md).

| # | File | Notebook cell | Variable | Rows (full) | Cols |
| --- | --- | --- | --- | --- | --- |
| 00 | `00_input_telematics_events.csv` | input table | `input_telematics_events` | 600,000 | 19 |
| 01 | `01_input_vehicles.csv` | input table | `input_vehicles` | 15,400 | 16 |
| 02 | `02_tel.csv` | 2. Build: one hot VIN | `tel` | 600,000 | 4 |
| 03 | `03_hot.csv` | 2. Build: one hot VIN | `hot` | 3,000,000 | 4 |
| 04 | `04_veh.csv` | 2. Build: one hot VIN | `veh` | 15,400 | 2 |
| 05 | `05_top_keys.csv` | 3. Detect the skew | `top_keys` | 5 | 2 |
| 06 | `06_salted_events.csv` | 6. Fix B: salting | `salted_events` | 3,600,000 | 5 |
| 07 | `07_salted_veh.csv` | 6. Fix B: salting | `salted_veh` | 246,400 | 3 |
| 08 | `08_table_l04_skewed_events.csv` | final state of lab table | `table_l04_skewed_events` | 3,600,000 | 4 |

## How to compare
* 00 -> 02: 19 columns cut down to the 4 needed (event_id, vin, speed_kmph, event_ts); same 600,000 rows.
* 02 + 03 -> 08: 600,000 normal rows + 3,000,000 copies with vin `1APEE19C000000001` = 3,600,000 rows.
* 05 is the proof of skew: the hot VIN has 3,000,053 rows, the next VIN only 85.
* 04 -> 07: vehicles is copied once per salt value: 15,400 x 16 = 246,400 rows. 06 has the same 3.6M events plus a `salt` column, so the hot VIN is spread over 16 keys.
* Note: `vehicles` now has 15,400 rows (earlier runs: 13,000) because the daily pipeline added vehicles.
