# Lab 28 Predictive optimization: input vs step outputs

Data files: `/Volumes/autopulse_dev/lab/lab_outputs/28_predictive_optimization/` (Catalog Explorer > autopulse_dev > lab > Volumes > lab_outputs). Every CSV holds the first 1000 rows of one DataFrame, saved right after the cell that created it; `DATA.md` shows the first 100 rows of each as tables. Generated 23 Dec 2026 on serverless by running the notebook top to bottom with `log_metric` turned off. Numbers and cell outputs: [RESULTS.md](RESULTS.md); explanation: [README.md](README.md).

| # | File | Notebook cell | Variable | Rows (full) | Cols |
| --- | --- | --- | --- | --- | --- |
| 00 | `00_input_telematics_events.csv` | input table | `input_telematics_events` | 600,000 | 19 |
| 01 | `01_po_levels.csv` | 2. Where is PO on? | `po_levels` | 3 | 3 |
| 02 | `02_maint.csv` | 3. Evidence | `maint` (one row per maintenance commit) | 13 | 7 |
| 03 | `03_maint_summary.csv` | 3. Evidence | `maint_summary` | 4 | 4 |
| 04 | `04_po_commits.csv` | 3. Evidence | `po_commits` | 3 | 7 |
| 05 | `05_src.csv` | 4. Build | `src` | 600,000 | 19 |
| 06 | `06_hist_now.csv` | 5. Break it | `hist_now` (history of `l28_small_files`) | 41 | 4 |
| 07 | `07_table_l28_small_files.csv` | final state of lab table | `l28_small_files` | 93,868 | 19 |

## How to compare
* 02 -> 03 / 04: 13 maintenance commits grouped by who ran them; 04 = the 3 commits whose `user` is the PO service identity, not you.
* 06: 40 writes + 1 auto compaction (`auto = true`, your user) and no commit by another identity. It is saved before the fix, so the manual OPTIMIZE / ANALYZE are not in it.
* 00 vs 07: 40 batches = rows whose `event_id` starts with hex `00` to `27` = 93,868 of 600,000.
