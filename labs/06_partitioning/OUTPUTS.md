# Lab 06 Partitioning: input vs step outputs

Data files: `/Volumes/autopulse_dev/lab/lab_outputs/06_partitioning/` (Catalog Explorer > autopulse_dev > lab > Volumes > lab_outputs). Every CSV holds the first 1000 rows of one DataFrame, saved right after the cell that created it; `DATA.md` in the same folder shows the first 100 rows of each one as tables. `Rows (full)` is the full count. Generated 23 Dec 2026 (regenerated later the same day) on serverless by running the notebook top to bottom with `log_metric` turned off. Timings and file counts are in [RESULTS.md](RESULTS.md), the explanation in [README.md](README.md).

| # | File | Notebook cell | Variable | Rows (full) | Cols |
| --- | --- | --- | --- | --- | --- |
| 00 | `00_input_telematics_events.csv` | input table | `input_telematics_events` | 600,000 | 19 |
| 01 | `01_src.csv` | 2. Build: unpartitioned vs partitioned by event_date | `src` | 600,000 | 19 |
| 02 | `02_q_flat.csv` | 3. Measure: partition pruning | `q_flat` | 11,173 | 2 |
| 03 | `03_q_part.csv` | 3. Measure: partition pruning | `q_part` | 11,173 | 2 |
| 04 | `04_vins.csv` | 4. Break it: over-partitioning by vin | `vins` | 2,000 | 1 |
| 05 | `05_day.csv` | 4. Break it: over-partitioning by vin | `day` | 23,025 | 19 |
| 06 | `06_by_ts.csv` | 5. Break it: filter not on the partition column | `by_ts` | 120,000 | 19 |
| 07 | `07_by_str.csv` | 5. Break it: filter not on the partition column | `by_str` | 120,000 | 19 |
| 08 | `08_table_l06_by_date.csv` | final state of lab table | `table_l06_by_date` | 600,000 | 19 |
| 09 | `09_table_l06_by_vin.csv` | final state of lab table | `table_l06_by_vin` | 23,022 | 19 |
| 10 | `10_table_l06_flat.csv` | final state of lab table | `table_l06_flat` | 600,000 | 19 |
| 11 | `11_table_l06_one_file.csv` | final state of lab table | `table_l06_one_file` | 23,025 | 19 |

## How to compare
* 00 -> 08 and 10: same 600,000 rows, stored two ways (by_date partitioned, flat unpartitioned). Data is the same; only the folder layout differs.
* 02 vs 03: same query (max speed per VIN for one date) on flat vs partitioned: both return 11,173 VINs. Same answer, fewer files read on the partitioned table (RESULTS.md).
* 04 + 05 -> 09 / 11: 2,000 VINs for one day = about 20,000-23,000 rows, written once partitioned by vin (about 2,000 tiny files) and once as one file. In the first generation 09 had 20,370 rows and 11 had 20,274; in the regeneration 05 had 23,025, 09 23,022 and 11 23,025. The two tables do not hold the same VINs, and the counts change every run. The reason: `vins` picks 2,000 VINs with no ORDER BY, so it is not deterministic, and every action re-runs it (lazy evaluation, lab 05). Each write and each count picked a slightly different set of VINs. Checked in Delta history: both tables were replaced by this run (CREATE OR REPLACE, 05:20). Lesson: add `.orderBy("vin")` before `limit`, or save the sample once, when two steps must use the same rows.
* 06 vs 07: filtering on `event_ts` vs on the string date returns the same 120,000 rows. The difference is in pruning (files read), not in the result.
* Row order inside the CSVs can differ between files; compare by sorting on `vin` / `event_id`.
