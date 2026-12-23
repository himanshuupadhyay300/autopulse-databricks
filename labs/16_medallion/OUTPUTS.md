# Lab 16 Medallion: input vs step outputs

Data files: `/Volumes/autopulse_dev/lab/lab_outputs/16_medallion/` (CSV = first 1000 rows of each DataFrame right after its cell; `DATA.md` = first 100 rows as tables). Generated 23 Dec 2026 on serverless with `labs/_lab_runner.py` (`log_metric` off).

| # | File | Notebook cell | Variable | Rows (full) | Cols |
| --- | --- | --- | --- | --- | --- |
| 00 | `00_input_telematics_events.csv` | input table | `input_telematics_events` | 600,000 | 19 |
| 01 | `01_events.csv` | 2. Bronze | `events` | 20,000 | 6 |
| 02 | `02_resent.csv` | 2. Bronze | `resent` | 1,000 | 6 |
| 03 | `03_bad.csv` | 2. Bronze | `bad` | 200 | 6 |
| 04 | `04_bronze.csv` | 2. Bronze | `bronze` (raw JSON + metadata) | 21,200 | 3 |
| 05 | `05_good.csv` | 3. Silver | `good` | 20,000 | 9 |
| 06 | `06_rejected.csv` | 3. Silver | `rejected` | 200 | 9 |
| 07 | `07_silver.csv` | 3. Silver | `silver` | 20,000 | 9 |
| 08 | `08_gold.csv` | 4. Gold | `gold` | 25 | 4 |
| 09 | `09_raw_parsed.csv` | 5. Break it | `raw_parsed` (bronze parsed, no cleaning) | 21,200 | 7 |
| 10 | `10_gold_bad.csv` | 5. Break it | `gold_bad` | 25 | 4 |
| 11 | `11_compare.csv` | 5. Break it | `compare` | 25 | 6 |
| 12-15 | `12_table_l16_bronze.csv` ... `15_table_l16_silver.csv` | final state | bronze 21,200 / gold 25 / quarantine 200 / silver 20,000 | | |

## How to compare
* 01 + 02 + 03 = 04 (21,200). 02 rows are the first 1,000 of 01 (same payload, later `_ingest_ts`).
* 04 -> 07: 1,000 copies removed by the dedupe, 200 bad rows moved to 06 with `reason`.
* 08 vs 10 / 11: same 25 groups; bronze counts higher; bronze averages mostly lower (the -999 values), a few groups slightly higher (duplicates of fast events, e.g. 2026-01-02 FAULT 69.93 vs 69.77).
