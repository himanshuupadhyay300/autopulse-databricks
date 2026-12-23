# Lab 17 Liquid clustering: input vs step outputs

Data files: `/Volumes/autopulse_dev/lab/lab_outputs/17_liquid_clustering/` (Catalog Explorer > autopulse_dev > lab > Volumes > lab_outputs). Every CSV holds the first 1000 rows of one DataFrame from the notebook; `DATA.md` shows the first 100 rows of each as tables. Generated 23 Dec 2026 on serverless by running the notebook top to bottom with `log_metric` turned off. Numbers and cell outputs: [RESULTS.md](RESULTS.md); explanation: [README.md](README.md).

| # | File | Notebook cell | Variable | Rows (full) | Cols |
| --- | --- | --- | --- | --- | --- |
| 00 | `00_input_telematics_events.csv` | input table | `input_telematics_events` | 600,000 | 19 |
| 01 | `01_src.csv` | 2. Build | `src` | 600,000 | 19 |
| 02 | `02_lc_ranges.csv` | 3. Measure | `lc_ranges` (VIN range per file) | 16 | 4 |
| 03 | `03_new_batch.csv` | 4. New data | `new_batch` | 20,000 | 19 |
| 04 | `04_table_l17_lc.csv` | final state of lab table | `table_l17_lc` | 620,000 | 19 |
| 05 | `05_table_l17_plain.csv` | final state of lab table | `table_l17_plain` | 620,000 | 19 |

## How to compare
* 02: one row per file of the clustered table, sorted by `min_vin`; each file covers a narrow VIN range and the ranges do not overlap. That is why a VIN lookup opens 1 file.
* 04 vs 05: same 620,000 rows (input 600,000 + 03's 20,000); only the file layout differs, the data is identical.
* 03: the appended batch (2026-01-05, first 20,000 by `event_id`); its rows also exist in the input, so 04 / 05 contain those 20,000 events twice (intentional for the lab).
