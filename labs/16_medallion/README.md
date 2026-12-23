# Lab 16: Medallion architecture

Notebook: `lab_16_medallion` | Compute: serverless or carsync_cluster | Time: ~1 min | Week 1

## 1. Concept
| Layer | Holds | Rules |
| --- | --- | --- |
| Bronze | raw payload as received + `_source_file`, `_ingest_ts` | append only, no cleaning, keep history -> replay |
| Silver | typed, validated, one row per business key, audit columns | dedupe (latest ingest wins), reject or quarantine bad rows |
| Gold | business aggregates, facts and dimensions | read silver only |

## 2. Problem it solves / production symptoms
* KPIs that do not match between dashboards; numbers that jump when a file is re-sent.
* No way to reprocess after a bug because raw data was overwritten.
* Every consumer re-implements the same cleaning.

## 3. Fix in one line
Clean once in silver (validate + dedupe on the business key) and build every gold table from silver, never from bronze.

## 4. Why it happens (internals) - my run
* Bronze: 21,200 rows = 20,000 events + 1,000 re-sent copies + 200 bad (100 `speed_kmph = -999`, 100 `vin` null).
* Silver: 20,000 rows (one per `event_id`), quarantine 200 rows with a reason.
* Gold from silver: 20,000 events in 25 (date, event_type) groups.
* Gold from bronze: 21,200 events (**+6.0%**), average speed off by up to **15.9 km/h**, CHARGING / TRIP_END averages negative (-9.34 instead of 0.00).
* Replay: drop silver, rebuild from bronze -> 20,000 rows, identical (pandas `equals`).

## 5. Reproduce
Cells 2-6 in order.

## 6. Measure (serverless, 23 Dec 2026)
| Metric | Before (gold from bronze) | After (gold from silver) |
| --- | --- | --- |
| total events | 21,200 | 20,000 |
| max avg speed gap per group | 15.9 km/h | 0 |

## 7. Production checklist
* Bronze: Auto Loader with `_metadata.file_path`, ingest timestamp, `_rescued_data` (lab 11).
* Silver: schema enforcement, expectations / quarantine (lab 22), dedupe with `row_number` or MERGE (lab 15), audit columns (`silver_run_id`, `silver_updated_ts` in AutoPulse).
* Gold: aggregates from silver; materialized views or MERGE; document grain of each table.
* Keep bronze retention long enough to replay (time travel + VACUUM settings, lab 03 / 14).
* UC lineage shows gold <- silver <- bronze; use it to find impact of a change.

## 8. Common mistakes
* Cleaning in bronze (lose the original data).
* Gold queries reading bronze "because it is fresher".
* Dedupe on the whole row instead of the business key (re-sent rows with a new ingest timestamp survive).
* Dropping bad rows silently instead of quarantining them.

## 9. Interview questions
1. **Explain bronze, silver, gold.** Raw + metadata / cleaned + deduped per key / business-ready aggregates.
2. **Why keep bronze raw?** Replay after bugs, audit, schema changes.
3. **Where do you dedupe and validate?** In silver, on the business key with the latest ingest.
4. **What breaks if gold reads bronze?** Duplicates and bad values inflate counts and distort averages (here +6%, 15.9 km/h).
5. **How did you design AutoPulse layers?** bronze Auto Loader -> silver MERGE / SCD2 -> gold star schema (pipeline 02-05).

## 10. My notes
* My prediction:
* My gold error from bronze:
* My 3-line interview answer:
