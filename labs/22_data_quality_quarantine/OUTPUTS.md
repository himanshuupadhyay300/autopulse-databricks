# Lab 22 Data quality quarantine: input vs step outputs

Data files: `/Volumes/autopulse_dev/lab/lab_outputs/22_data_quality_quarantine/` (CSV = first 1000 rows of each DataFrame right after its cell; `DATA.md` = first 100 rows as tables). Generated 23 Dec 2026 on serverless with `labs/_lab_runner.py` (`log_metric` off).

| # | File | Notebook cell | Variable | Rows (full) | Cols |
| --- | --- | --- | --- | --- | --- |
| 00 | `00_input_telematics_events.csv` | input table | `silver.telematics_events` | 600,000 | 19 |
| 01 | `01_base.csv` | 2. Setup | `base` (50,000 clean events + `n`) | 50,000 | 8 |
| 02 | `02_damaged.csv` | 2. Setup | `damaged` (defects by `n`) | 50,000 | 8 |
| 03 | `03_resent.csv` | 2. Setup | `resent` (n 601-750, +1 h ingest) | 150 | 8 |
| 04 | `04_batch.csv` | 2. Setup | `batch` = 02 + 03 | 50,150 | 7 |
| 05 | `05_silent.csv` | 3. Break 1 | `silent` | 49,400 | 7 |
| 06 | `06_scored.csv` | 5. Fix | `scored` (+ `failed_rules`) | 50,150 | 8 |
| 07 | `07_valid.csv` | 5. Fix | `valid` | 49,400 | 7 |
| 08 | `08_quarantine.csv` | 5. Fix | `quarantine` (+ batch_id, quarantined_at) | 750 | 10 |
| 09 | `09_dq_by_rule.csv` | 5. Fix | `dq_by_rule` | 4 | 3 |
| 10-13 | `10_table_l22_batch.csv` ... `13_table_l22_silver_events.csv` | final state | lab tables | 50,150 / 750 / 50,150 / 49,400 | |

## How to compare
* 01 vs 02: first 300 rows (by event_id) have `vin` empty, rows 301-500 `speed_kmph = 350`, 501-600 `event_ts` one year later.
* 08: `failed_rules` holds the rule names; the first 1000 rows include all 750 quarantined rows.
* 09 sums to 750 because no row breaks two rules here.
* 13 (silver) = 07 (valid): 49,400 rows, constraint satisfied.
