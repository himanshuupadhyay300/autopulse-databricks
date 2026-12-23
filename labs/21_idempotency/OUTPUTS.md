# Lab 21 Idempotency: input vs step outputs

Data files: `/Volumes/autopulse_dev/lab/lab_outputs/21_idempotency/` (CSV = first 1000 rows of each DataFrame right after its cell; `DATA.md` = first 100 rows as tables). Generated 23 Dec 2026 on serverless with `labs/_lab_runner.py` (`log_metric` off).

| # | File | Notebook cell | Variable | Rows (full) | Cols |
| --- | --- | --- | --- | --- | --- |
| 00 | `00_input_telematics_events.csv` | input table | `silver.telematics_events` | 600,000 | 19 |
| 01 | `01_day2_after_retry.csv` | 3. Break it | `day2_after_retry` (sorted by vin) | 21,130 | 4 |
| 02 | `02_day2_after_replace.csv` | 4. Fix 1 | `day2_after_replace` | 10,565 | 4 |
| 03 | `03_wrong.csv` | 4. Fix 1 | `wrong` (day 2 + 10 rows of day 3, rejected) | 10,575 | 4 |
| 04 | `04_table_l21_daily_vin.csv` | final state | `l21_daily_vin` (3 days) | 31,738 | 4 |
| 05 | `05_table_l21_txn.csv` | final state | `l21_txn` | 10,565 | 4 |

## How to compare
* 01: every vin appears twice in a row (identical rows) - the retry duplicates. 02: the same vins once.
* 04 = 10,000 + 10,565 + 11,173 = 31,738 rows; no day-3 rows from 03 got in through the rejected write.
* 05 has exactly the rows of one day-2 load although two appends were sent.
