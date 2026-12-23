# Lab 14 Time travel: input vs step outputs

Data files: `/Volumes/autopulse_dev/lab/lab_outputs/14_time_travel/` (Catalog Explorer > autopulse_dev > lab > Volumes > lab_outputs). Every CSV holds the first 1000 rows of one DataFrame from the notebook; `DATA.md` shows the first 100 rows of each as tables. Generated 23 Dec 2026 on serverless by running the notebook top to bottom with `log_metric` turned off. Numbers and cell outputs: [RESULTS.md](RESULTS.md); explanation: [README.md](README.md).

| # | File | Notebook cell | Variable | Rows (full) | Cols |
| --- | --- | --- | --- | --- | --- |
| 00 | `00_input_telematics_events.csv` | input table | `input_telematics_events` | 600,000 | 19 |
| 01 | `01_src.csv` | 2. Build | `src` | 600,000 | 19 |
| 02 | `02_hist.csv` | 2. Build | `hist` | 4 | 16 |
| 03 | `03_old.csv` | 4. Find the damage | `old` (v0: event_id, old_speed) | 240,000 | 2 |
| 04 | `04_new.csv` | 4. Find the damage | `new` (v1: event_id, new_speed) | 240,000 | 2 |
| 05 | `05_damaged.csv` | 4. Find the damage | `damaged` | 104,277 | 3 |
| 06 | `06_table_l14_telematics.csv` | final state of lab table | `table_l14_telematics` | 360,000 | 19 |

## How to compare
* 03 vs 04: same 240,000 `event_id`s; in 04 every 2026-01-01 row has speed 0. 05 keeps only the rows where the two differ (104,277).
* 05 vs 06: after the fix, each `event_id` in 05 has its `old_speed` again in 06.
* 00 vs 06: 06 = the 3 days 2026-01-01 to 03 of the input (360,000 rows) with the original speeds.
* 02 has 4 rows in this run (v0 CREATE, v1 UPDATE, v2 WRITE, v3 auto OPTIMIZE); in the first run the auto OPTIMIZE was committed after `hist` was read, so it showed 3. Background commits make version numbers vary.
