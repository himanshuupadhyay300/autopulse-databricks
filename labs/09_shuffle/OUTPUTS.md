# Lab 09 Shuffle: input vs step outputs

Data files: `/Volumes/autopulse_dev/lab/lab_outputs/09_shuffle/` (Catalog Explorer > autopulse_dev > lab > Volumes > lab_outputs). Every CSV holds the first 1000 rows of one DataFrame from the notebook; `DATA.md` in the same folder shows the first 100 rows of each one as tables. `Rows (full)` is the full count. Generated 23 Dec 2026 on serverless by running the notebook top to bottom with `log_metric` turned off. Exchange counts and timings are in [RESULTS.md](RESULTS.md), the explanation in [README.md](README.md).

| # | File | Notebook cell | Variable | Rows (full) | Cols |
| --- | --- | --- | --- | --- | --- |
| 00 | `00_input_telematics_events.csv` | input table | `input_telematics_events` | 600,000 | 19 |
| 01 | `01_input_vehicles.csv` | input table | `input_vehicles` | 15,400 | 16 |
| 02 | `02_tel.csv` | 2. Narrow vs wide | `tel` | 600,000 | 19 |
| 03 | `03_veh.csv` | 2. Narrow vs wide | `veh` | 15,400 | 16 |
| 04 | `04_narrow.csv` | 2. Narrow vs wide | `narrow` | 149,049 | 2 |
| 05 | `05_wide.csv` | 2. Narrow vs wide | `wide` | 12,379 | 2 |
| 06 | `06_join_then_agg.csv` | 3. Shrink before the shuffle | `join_then_agg` | 5 | 3 |
| 07 | `07_agg_then_join.csv` | 3. Shrink before the shuffle | `agg_then_join` | 5 | 3 |
| 08 | `08_exact.csv` | 4. Exact vs approximate distinct | `exact` | 5 | 2 |
| 09 | `09_approx.csv` | 4. Exact vs approximate distinct | `approx` | 5 | 2 |

## How to compare
* 00 -> 04 (narrow: filter + select, no shuffle): 149,049 rows with vin and mph.
* 00 -> 05 (wide: groupBy vin, one shuffle): 12,379 rows, one per VIN.
* 06 vs 07: join-then-aggregate and aggregate-then-join give the same 5 models. Events match exactly. speed_sum differs by about 1e-8, which is floating-point summation order.

| model | events | speed_sum |
| --- | --- | --- |
| Pulse S | 115,652 | 7,279,010.5 |
| Metro | 119,085 | 7,065,208.3 |
| Pulse X | 118,402 | 7,051,562.0 |
| Volt E | 121,246 | 7,218,772.7 |
| Terra 4x4 | 125,615 | 7,896,137.1 |

* 08 vs 09: exact vs approx distinct VINs per day. The error is 1.28% to 3.05%, always above the exact count in this run:

| event_date | exact | approx | error % |
| --- | --- | --- | --- |
| 2026-01-01 | 10,000 | 10,305 | 3.05 |
| 2026-01-02 | 10,565 | 10,835 | 2.56 |
| 2026-01-03 | 11,173 | 11,333 | 1.43 |
| 2026-01-04 | 11,752 | 11,903 | 1.28 |
| 2026-01-05 | 12,379 | 12,622 | 1.96 |
