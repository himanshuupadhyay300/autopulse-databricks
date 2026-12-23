# Lab 13 Delta log: input vs step outputs

Data files: `/Volumes/autopulse_dev/lab/lab_outputs/13_delta_log/` (Catalog Explorer > autopulse_dev > lab > Volumes > lab_outputs). Every CSV holds the first 1000 rows of one DataFrame from the notebook; `DATA.md` shows the first 100 rows of each as tables. Generated 23 Dec 2026 on serverless by running the notebook top to bottom with `log_metric` turned off. Numbers and cell outputs: [RESULTS.md](RESULTS.md); explanation: [README.md](README.md).

| # | File | Notebook cell | Variable | Rows (full) | Cols |
| --- | --- | --- | --- | --- | --- |
| 00 | `00_input_telematics_events.csv` | input table | `input_telematics_events` | 600,000 | 19 |
| 01 | `01_src.csv` | 2. Build: 7 commits on a path table | `src` | 600,000 | 19 |
| 02 | `02_log.csv` | 3. Read the commits | `log` (one row per action) | 25 | 6 |
| 03 | `03_actions_per_version.csv` | 3. Read the commits | `actions_per_version` | 7 | 7 |
| 04 | `04_adds.csv` | 4. Stats in the log | `adds` | 11 | 9 |
| 05 | `05_removes.csv` | 4. Stats in the log | `removes` | 4 | 2 |
| 06 | `06_last_add.csv` | 4. Stats in the log | `last_add` | 7 | 2 |
| 07 | `07_live.csv` | 4. Stats in the log | `live` (the snapshot) | 7 | 10 |
| 08 | `08_cp.csv` | 5. Checkpoint | `cp` (checkpoint 5) | 12 | 6 |

The Delta table itself is not in UC: it is the path `abfss://landing@carsynstorageaccount.dfs.core.windows.net/autopulse/_labs/l13_delta_log` (210,828 rows after the run).

## How to compare
* 02 -> 03: 25 action rows grouped by version = the 7-row table (1+2+... per commit: 5, 3, 9, 2, 2, 2, 2).
* 04 (11 adds) - 05 (4 removes, same paths re-added in version 2) -> 06 / 07: 7 live files. Rows with `dv_deleted_rows` are the files touched by the DELETE.
* 07: sum(`num_records`) - sum(`dv_deleted_rows`) = 210,828 = count(*).
* 08: the checkpoint at version 5 holds protocol 1 + metaData 1 + add 6 + remove 4 = 12 rows; version 6 (1 more add) is replayed from its JSON on top.
* 00 vs 01: `src` is the input table itself; the lab table only takes days 2026-01-01 / 02 plus 3 x 100 rows of 2026-01-03.
