# Lab 19: SCD type 2

Notebook: `lab_19_scd2` | Compute: serverless or carsync_cluster | Time: ~1 min | Week 5

## 1. Concept
* SCD1: overwrite attributes, one row per key, no history.
* SCD2: one row per key **version** with `valid_from`, `valid_to`, `is_current`; facts join on `key AND fact_ts >= valid_from AND (fact_ts < valid_to OR valid_to IS NULL)`.
* One-statement MERGE with a staged source: rows with `merge_key = key` close the current version, the same changed rows with `merge_key = NULL` insert the new version.
* Change detection with a row hash (`sha2(concat_ws('||', coalesce(attr...)))`) of the tracked attributes.
* SDP alternative: `AUTO CDC INTO ... KEYS (vin) SEQUENCE BY change_ts STORED AS SCD TYPE 2` (handles out-of-order data).

## 2. Problem it solves / production symptoms
* "What was the price / dealer / status when the car was sold?" cannot be answered after SCD1.
* Dimension grows every day although nothing changed (re-sent snapshots create versions).
* Duplicate current rows -> facts double after the join.

## 3. Fix in one line
Staged SCD2 MERGE that versions a key only when its row hash changed, so re-sends and reruns are no-ops.

## 4. Why it happens (internals) - my run
* Batch 1: 1,000 vehicles. Batch 2: 350 rows = 200 price +1,000, 100 unchanged re-sends, 50 new.
* SCD1: 1,050 rows, old prices gone.
* Naive SCD2 (no hash): batch 2 closed 300 and inserted 350 -> 1,350 rows, **100 versions identical to their predecessor**.
* SCD2 with hash: batch 2 closed 200, inserted 250 -> 1,250 rows, 1,050 current, max 1 current per vin.
* Rerun of batch 2: 0 updated, 0 inserted.
* Point in time: vin `1APEE19C000000001` cost 45,360 on 2026-01-15 and 46,360 now.

## 5. Reproduce
Cells 2-6 in order (tables are recreated in cell 2).

## 6. Measure (serverless, 23 Dec 2026)
| Metric | Before | After |
| --- | --- | --- |
| dimension rows after batch 2: naive vs row hash | 1,350 | 1,250 |
| rows written by a rerun of batch 2: first run vs rerun | 450 | 0 |

## 7. Production checklist
* Dedupe the source per key first (lab 15) and keep only the latest change per key per batch, or process changes in order.
* Row hash on tracked attributes only (not on load timestamps).
* Constraint check: one `is_current` per key (test in the job).
* Late / out-of-order changes: `AUTO CDC` with `SEQUENCE BY`, or a rebuild of the key's history; AutoPulse hand-written MERGE ignores late-in-the-middle versions (documented limitation).
* Use `valid_to` exclusive and NULL (or 9999-12-31) for current rows consistently.

## 8. Common mistakes
* Hashing with `concat` (NULL makes the whole hash NULL) instead of `concat_ws` + `coalesce`.
* Versioning every incoming row (naive) -> dimension explosion.
* Updating the current row in place for SCD2 columns.
* Fact joins on `is_current` only (gives today's value, not the historic one).

## 9. Interview questions
1. **SCD1 vs SCD2?** Overwrite vs keep versions with validity range.
2. **How do you implement SCD2 in Delta in one statement?** Staged source with `merge_key` NULL trick + MERGE (close + insert).
3. **How do you avoid unnecessary versions?** Row hash change detection; dedupe source.
4. **How do you handle late-arriving changes?** AUTO CDC SEQUENCE BY, or reprocess history for affected keys.
5. **How do you join facts to an SCD2 dim?** Key + timestamp between valid_from and valid_to.

## 10. My notes
* My prediction:
* Naive vs fixed row counts:
* My 3-line interview answer:
