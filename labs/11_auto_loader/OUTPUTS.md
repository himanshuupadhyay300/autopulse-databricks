# Lab 11 Auto Loader: input vs step outputs

Data files: `/Volumes/autopulse_dev/lab/lab_outputs/11_auto_loader/` (Catalog Explorer > autopulse_dev > lab > Volumes > lab_outputs). Every CSV holds the first 1000 rows of one DataFrame, saved right after the cell that created it; `DATA.md` shows the first 100 rows of each as tables. Generated 23 Dec 2026 on serverless by running the notebook top to bottom with `log_metric` turned off. Numbers and cell outputs: [RESULTS.md](RESULTS.md); explanation: [README.md](README.md).

The landed JSON files themselves are in ADLS: `abfss://landing@carsynstorageaccount.dfs.core.windows.net/autopulse/_labs/l11_auto_loader/landing/batch_1` ... `batch_4` (checkpoints next to them).

| # | File | Notebook cell | Variable | Rows (full) | Cols |
| --- | --- | --- | --- | --- | --- |
| 00 | `00_input_telematics_events.csv` | input table | `input_telematics_events` | 600,000 | 19 |
| 01 | `01_src.csv` | 2. Setup | `src` (6 columns cut for the JSON files) | 600,000 | 6 |
| 02 | `02_files_state.csv` | 3. Run 1 | `files_state` (`cloud_files_state()` after run 1) | 5 | 4 |
| 03 | `03_rescued.csv` | 5. Bad data | `rescued` | 501 | 4 |
| 04 | `04_rescued_summary.csv` | 5. Bad data | `rescued_summary` | 2 | 3 |
| 05 | `05_table_l11_events.csv` | final state of lab table | `l11_events` | 8,501 | 8 |

## How to compare
* 00 -> 01: same rows, only 6 columns, `event_ts` as string (that is what the JSON files hold).
* 02: the 5 files of batch 1 in the checkpoint, all `INGESTED`.
* 03 / 04: 500 rows from batch 3 with `tire_pressure_kpa` in `_rescued_data`, 1 row from batch 4 with `speed_kmph = "fast"` (`speed_kmph` column is NULL there).
* 05: 5,000 + 3,000 + 501 = 8,501 rows after dedupe, one per `event_id`; `source_file` shows the batch folder of each row.
