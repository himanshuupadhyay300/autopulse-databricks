# Lab 02 ZORDER: input vs step outputs

Data files: `/Volumes/autopulse_dev/lab/lab_outputs/02_zorder/` (Catalog Explorer > autopulse_dev > lab > Volumes > lab_outputs). Every CSV holds the first 1000 rows of one DataFrame from the notebook; `DATA.md` in the same folder shows the first 100 rows of each one as tables. `Rows (full)` is the full count. Generated 23 Dec 2026 by running the notebook top to bottom with `log_metric` turned off. Timings and files scanned are in [RESULTS.md](RESULTS.md), the explanation in [README.md](README.md).

| # | File | Notebook cell | Variable | Rows (full) | Cols |
| --- | --- | --- | --- | --- | --- |
| 00 | `00_input_telematics_events.csv` | input table | `input_telematics_events` | 600,000 | 19 |
| 01 | `01_file_stats.csv` | 3. Before: files scanned | `file_stats` | 32 | 4 |
| 02 | `02_table_l02_telematics.csv` | final state of lab table | `table_l02_telematics` | 600,000 | 19 |

## How to compare
* 01 is the key file. It has one row per data file before ZORDER: `min_vin`, `max_vin`, `rows` (18,750 per file). Almost every file has min_vin = `1APEE19C000000001` and max_vin around `1APXH26S0000123xx`. Every file covers the whole VIN range, so data skipping cannot skip any file for `WHERE vin = ...`.
* After `OPTIMIZE ZORDER BY (vin)` the VIN ranges per file no longer overlap, and only a few files are scanned (see the files-scanned numbers in RESULTS.md).
* 00 vs 02: same 600,000 rows. ZORDER only re-sorts rows between files.
