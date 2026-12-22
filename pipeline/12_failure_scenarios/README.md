# 12_failure_scenarios

## 1. Concept
A pipeline is only trusted once you have broken it on purpose: re-sent files, corrupt records and source schema changes must be absorbed, quarantined or flagged, never silently loaded or silently dropped.

## 2. Problem
Days 1-4 were clean, so dedup, rescued data and quarantine paths were never exercised.

## 3. Fix in one line
`inject_failures` drops bad files into a generated day before bronze runs; the daily job processes it; `verify_failures` proves each failure was handled and reconciliation still balances.

## 4. How it works
| Scenario | Injected (day 5, 2026-01-05) | Handled by |
| --- | --- | --- |
| duplicate_file | `sales_orders_..._resent.csv` (3 rows already sent) | bronze keeps both copies; silver MERGE on (order_id, order_line_no) keeps one |
| schema_drift | `sales_orders_..._drift.csv`, 9 rows + new column `promo_code` | Auto Loader `rescue` mode puts `promo_code` into `_rescued_data`; rows load normally |
| corrupt_telematics | `telematics_events_..._corrupt.json`: 3 malformed lines, 1 null vin, 1 null event_id | malformed lines parse to all-NULL rows; DQ rules `vin_not_null` + `event_id_not_null` send all 5 to `bronze.quarantine_telematics_events` |

The generator's landing check (`01_generate_day`) now verifies only generator-owned files and reports `_resent/_corrupt/_drift` files instead of failing.

## 5. Reproduce
1. `01_generate_day` with a new day_number (never reuse a processed day).
2. `inject_failures` with the same day_number (widget `scenarios` to choose).
3. Run job `autopulse_daily_dev` with `day_number` = that day.
4. `verify_failures` with the same day_number -> `ALL PASS`.

## 6. Measure (day 5)
| Check | Result |
| --- | --- |
| sales bronze rows / silver keys | 1000 / 997 (3 duplicates collapsed) |
| drift rows with promo_code in `_rescued_data` | 9 / 9, present in silver |
| telematics bronze / silver / quarantined | 120,005 / 120,000 / 5 rows (2 distinct keys incl. NULL) |
| reconciliation all 5 days x 6 entities | 30 / 30 PASS |

## 7. What the scenario found (real bugs fixed)
1. **Generator failed the job** on injected files (`Checks failed for sales_orders, telematics_events`). Fixed: verify only generator file names.
2. **Null event_id leaked into silver**: telematics had only `vin_not_null`. Added `event_id_not_null` (quarantine) to `config/pipeline_config.json`; the one leaked row was moved to quarantine manually (`quarantine_run_id = manual_remediation_step20`). Lesson: a manual silver fix must be pushed downstream too. `silver.telematics_daily` (replaceWhere for 2026-01-05) and `gold.fact_telematics_daily` had to be recomputed, otherwise gold showed 120,001 events vs 120,000 in silver.
3. **Reconciliation miscounted NULL keys**: `count(DISTINCT key)` ignores NULL. Fixed to `count(*)` over `SELECT DISTINCT` rows.
4. **build_gold reported SUCCESS with a failing check**: its reconciliation cell now raises, so the job task fails when gold does not match silver.

## 8. Production checklist
- [ ] Not-null rule for every business key, not just the obvious one.
- [ ] Keep malformed raw lines (e.g. `badRecordsPath` or `_corrupt_record`) so the source team can see them; here they become all-NULL rows.
- [ ] Alert when `_rescued_data IS NOT NULL` rate > 0 (schema drift signal), then evolve the contract.
- [ ] File-level dedup (same content hash) in addition to key-level MERGE.
- [ ] Re-run injections in CI against a test catalog.

## 9. Common mistakes
* Testing only the happy path; quarantine code that never ran is untested code.
* `count(DISTINCT col)` in reconciliation (NULLs disappear).
* Treating schema drift as a hard failure for every new column (or ignoring it forever).
* Appending re-sent files into silver without a key-based MERGE.

## 10. Interview questions
1. A source re-sends yesterday's file. What happens in each layer of your pipeline?
2. How do you handle a new column arriving in a CSV feed?
3. Where do corrupt records go and how do you replay them?
4. How do you prove no rows were lost between landing and silver?
5. Tell me about a bug your failure testing found.

## My notes
