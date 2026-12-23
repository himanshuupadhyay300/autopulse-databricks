# Lab 12 Checkpointing: input vs step outputs

Data files: `/Volumes/autopulse_dev/lab/lab_outputs/12_checkpointing/` (CSV = first 1000 rows of each DataFrame right after its cell; `DATA.md` = first 100 rows as tables). Generated 23 Dec 2026 on serverless with `labs/_lab_runner.py` (`log_metric` off). Checkpoint files: `abfss://landing@carsynstorageaccount.dfs.core.windows.net/autopulse/_labs/l12_checkpointing/`.

| # | File | Notebook cell | Variable | Rows (full) | Cols |
| --- | --- | --- | --- | --- | --- |
| 00 | `00_input_telematics_events.csv` | input table | `input_telematics_events` | 600,000 | 19 |
| 01 | `01_ev.csv` | 2. Setup | `ev` (5 columns) | 600,000 | 5 |
| 02 | `02_counts.csv` | 4. Restart | `counts` | 5 | 2 |
| 03 | `03_table_l12_counts.csv` | final state | `l12_counts` | 5 | 2 |
| 04 | `04_table_l12_sink.csv` | final state | `l12_sink` | 16,000 | 5 |
| 05 | `05_table_l12_source.csv` | final state | `l12_source` | 16,000 | 5 |

## How to compare
* 02 and 03 have the same 5 event types; counts in 03 are taken at the end (after the 1,000 `new-` rows were appended to the source, but the count stream was not run again, so 03 = 15,000 total).
* 04 vs 05: the sink equals the source (16,000 rows each, one row per `event_id`) after RESTORE and the last incremental run.
