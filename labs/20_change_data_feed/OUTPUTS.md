# Lab 20 Change Data Feed: input vs step outputs

Data files: `/Volumes/autopulse_dev/lab/lab_outputs/20_change_data_feed/` (Catalog Explorer > autopulse_dev > lab > Volumes > lab_outputs). Every CSV holds the first 1000 rows of one DataFrame from the notebook; `DATA.md` shows the first 100 rows of each as tables. Generated 23 Dec 2026 on serverless by running the notebook top to bottom with `log_metric` turned off. Numbers and cell outputs: [RESULTS.md](RESULTS.md); explanation: [README.md](README.md).

| # | File | Notebook cell | Variable | Rows (full) | Cols |
| --- | --- | --- | --- | --- | --- |
| 00 | `00_input_vehicles.csv` | input table | `silver.vehicles` | 15,400 | 16 |
| 01 | `01_changes_src.csv` | 3. Change the source | `changes_src` (MERGE source) | 150 | 6 |
| 02 | `02_hist.csv` | 3. Change the source | `hist` | 5 | 6 |
| 03 | `03_changes.csv` | 4. Read the change feed | `changes` | 700 | 9 |
| 04 | `04_by_type.csv` | 4. Read the change feed | `by_type` | 6 | 3 |
| 05 | `05_vin_story.csv` | 4. Read the change feed | `vin_story` | 4 | 5 |
| 06 | `06_latest.csv` | 6. Fix | `latest` (latest change per vin) | 300 | 9 |
| 07 | `07_table_l20_auto.csv` | final state of lab table | `l20_auto` | 100 | 2 |
| 08 | `08_table_l20_no_row_tracking.csv` | final state of lab table | `l20_no_row_tracking` | 100 | 2 |
| 09 | `09_table_l20_vehicles.csv` | final state of lab table | `l20_vehicles` (source) | 15,400 | 6 |
| 10 | `10_table_l20_vehicles_replica.csv` | final state of lab table | `l20_vehicles_replica` | 15,400 | 6 |

## How to compare
* 03 vs 06: 700 change rows become 300 after dropping preimages and keeping the highest `_commit_version` per vin.
* 05: one vin with 4 rows (pre / post in version 1 and version 3); only the version 3 post image is in 06.
* 09 vs 10: identical content (0 missing, 0 extra), although the replica only merged 06.
* 01: 100 existing vins with status RECALLED + 50 new vins starting with `NEW`.
* 02 has 5 rows in this run: an automatic OPTIMIZE commit appeared after the MERGE (no change rows: 03 still has 700).
