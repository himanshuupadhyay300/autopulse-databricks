# Lab 08 Broadcast join: input vs step outputs

Data files: `/Volumes/autopulse_dev/lab/lab_outputs/08_broadcast_join/` (Catalog Explorer > autopulse_dev > lab > Volumes > lab_outputs). Every CSV holds the first 1000 rows of one DataFrame from the notebook; `DATA.md` in the same folder shows the first 100 rows of each one as tables. `Rows (full)` is the full count. Generated 23 Dec 2026 on carsync_cluster by running the notebook top to bottom with `log_metric` turned off. Timings and plan shapes are in [RESULTS.md](RESULTS.md), the explanation in [README.md](README.md).

| # | File | Notebook cell | Variable | Rows (full) | Cols |
| --- | --- | --- | --- | --- | --- |
| 00 | `00_input_telematics_events.csv` | input table | `input_telematics_events` | 600,000 | 19 |
| 01 | `01_input_vehicles.csv` | input table | `input_vehicles` | 15,400 | 16 |
| 02 | `02_tel.csv` | 2. Sizes vs threshold | `tel` | 600,000 | 3 |
| 03 | `03_veh.csv` | 2. Sizes vs threshold | `veh` | 15,400 | 3 |
| 04 | `04_smj.csv` | 3. Slow: shuffle both sides | `smj` | 5 | 4 |
| 05 | `05_bhj.csv` | 4. Fix: broadcast the small side | `bhj` | 5 | 4 |
| 06 | `06_big.csv` | 5. Break it: broadcast the big side | `big` | 600,000 | 19 |
| 07 | `07_right_side.csv` | 5. Break it: broadcast the big side | `right_side` | 600,000 | 21 |
| 08 | `08_wrong_side.csv` | 5. Break it: broadcast the big side | `wrong_side` | 600,000 | 21 |

## How to compare
* 04 vs 05 is the main check: sort-merge join vs broadcast hash join give the same 5 rows (model, powertrain, events, avg_speed). Events match exactly; avg_speed differs by at most 2.7e-13, which is floating-point summation order, not a real difference.

| model | powertrain | events | avg_speed |
| --- | --- | --- | --- |
| Volt E | EV | 121,246 | 59.538 |
| Terra 4x4 | ICE | 125,615 | 62.860 |
| Pulse S | ICE | 115,652 | 62.939 |
| Metro | EV | 119,085 | 59.329 |
| Pulse X | HYBRID | 118,402 | 59.556 |

* Events add up to 600,000 = all of 00: every event found its vehicle.
* 07 vs 08: broadcasting the right side vs the wrong (big) side gives the same 600,000 rows. Only the speed differs.
