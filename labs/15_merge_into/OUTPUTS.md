# Lab 15 MERGE INTO: input vs step outputs

Data files: `/Volumes/autopulse_dev/lab/lab_outputs/15_merge_into/` (CSV = first 1000 rows of each DataFrame right after its cell; `DATA.md` = first 100 rows as tables). Generated 23 Dec 2026 on serverless with `labs/_lab_runner.py` (`log_metric` off).

| # | File | Notebook cell | Variable | Rows (full) | Cols |
| --- | --- | --- | --- | --- | --- |
| 00 | `00_input_telematics_events.csv` | input table | `input_telematics_events` | 600,000 | 19 |
| 01 | `01_day.csv` | 2. Setup | `day` (target rows of 2026-01-03) | 120,000 | 7 |
| 02 | `02_changed.csv` | 2. Setup | `changed` (speed + 1) | 2,000 | 7 |
| 03 | `03_new_rows.csv` | 2. Setup | `new_rows` (`new-` keys) | 1,000 | 7 |
| 04 | `04_resend.csv` | 5. Break it | `resend` (same keys, +1 min, speed + 5) | 500 | 7 |
| 05 | `05_latest.csv` | 6. Fix | `latest` (one row per key) | 3,000 | 7 |
| 06 | `06_table_l15_target.csv` | final state | `l15_target` | 601,000 | 7 |
| 07 | `07_table_l15_updates.csv` | final state | `l15_updates` | 3,000 | 7 |
| 08 | `08_table_l15_updates_dup.csv` | final state | `l15_updates_dup` | 3,500 | 7 |

## How to compare
* 01 vs 02: same `event_id`, `speed_kmph` + 1.
* 04 vs 07: the 500 re-sent keys exist twice in 08 (3,000 + 500 = 3,500).
* 05: for those 500 keys the row with the later `event_ts` (speed + 5 vs the original) wins.
* 06: 600,000 + 1,000 inserted = 601,000; every key of 05 has the same `speed_kmph` / `event_ts` in 06.
