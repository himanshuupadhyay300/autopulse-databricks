# Lab 16 Medallion: results

Run: 23 Dec 2026, serverless, notebook `lab_16_medallion` top to bottom: 5 checks PASS. Explanation: [README.md](README.md). Data files: [OUTPUTS.md](OUTPUTS.md).

## What the results prove
| Result | Proves |
| --- | --- |
| bronze 21,200, silver 20,000, quarantine 200 | silver dedupes on the key and isolates bad rows |
| gold from bronze +6.0% events, avg speed gap 15.9 km/h | gold must read silver |
| silver rebuilt from bronze identical | bronze enables replay |

## Exact cell outputs
```
===== 2. Bronze
bronze: 21,200 rows
(example raw: {"event_id":"bad-0876...","vin":"1APME26S000011760","event_ts":"2026-01-05T16:51:26.000Z","event_type":"FAULT","speed_kmph":-999.0,"odometer_km":140141.4} | telematics_0003.json | 2026-01-06 03:00:00)

===== 3. Silver
silver: 20,000 rows (20,000 distinct event_id) | quarantine: 200
  speed out of range 100 | vin is null 100

===== 4. Gold from silver
gold total events: 20,000 (25 groups)

===== 5. Break it
events: bronze-based 21,200 vs silver-based 20,000 (+6.0%); worst avg speed gap 15.9 km/h

===== 6. Replay
silver rebuilt from bronze: 20,000 rows, identical to before: True

===== 7. Check and log
PASS: bronze keeps everything (20,000 + 1,000 re-sent + 200 bad)
PASS: silver: one row per event_id, 200 bad rows in quarantine
PASS: gold from silver counts 20,000 events; from bronze 21,200
PASS: problem reproduced: bronze-based average speed off by up to 15.9 km/h (-999 error codes)
PASS: silver can be rebuilt from bronze with the same result
logged 16_medallion | gold built from bronze vs silver | total_events: 21200 -> 20000 rows
logged 16_medallion | gold built from bronze vs silver | max_avg_speed_gap: 15.899999999999999 -> 0 km/h
```

## Gold silver vs bronze (first 10 of 25 groups, cell 5)
| event_date | event_type | events_silver | events_bronze | avg_speed_silver | avg_speed_bronze |
| --- | --- | --- | --- | --- | --- |
| 2026-01-01 | CHARGING | 101 | 107 | 0.00 | -9.34 |
| 2026-01-01 | FAULT | 183 | 198 | 72.91 | 57.01 |
| 2026-01-01 | HEARTBEAT | 2928 | 3101 | 70.52 | 66.40 |
| 2026-01-01 | TRIP_END | 379 | 404 | 0.00 | -4.95 |
| 2026-01-01 | TRIP_START | 375 | 392 | 69.23 | 64.07 |
| 2026-01-02 | CHARGING | 123 | 129 | 0.00 | 0.00 |
| 2026-01-02 | FAULT | 208 | 221 | 69.77 | 69.93 |
| 2026-01-02 | HEARTBEAT | 2926 | 3093 | 69.80 | 66.60 |
| 2026-01-02 | TRIP_END | 418 | 443 | 0.00 | -4.51 |
| 2026-01-02 | TRIP_START | 357 | 381 | 71.71 | 66.50 |

All 25 rows: `11_compare.csv` in the outputs folder.

## Notes
* The bad rows' -999 / null split uses `monotonically_increasing_id` parity, so which rows get which defect can change between runs; counts (100 / 100) and totals are stable.
* Related: [Lab 11](../11_auto_loader/README.md), [Lab 15](../15_merge_into/README.md), [Lab 22](../22_data_quality_quarantine/README.md); pipeline 02-05.

## Revision notes
* 
