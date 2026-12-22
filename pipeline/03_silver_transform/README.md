# 03_silver_transform: incremental MERGE with data quality and quarantine

## 1. Concept
Silver holds one clean, current row per business key. It is built incrementally from bronze: only new bronze rows, checked, deduplicated, then upserted.

## 2. Problem it solves
- Duplicate and out-of-order records from the source (same order line sent twice, older version arriving late).
- Bad rows silently reaching reports, or failing the whole load.
- Full rebuilds of silver every day.

## 3. Fix in one line
Watermark-based incremental read + rule-driven DQ with quarantine + window dedup + conditional MERGE + watermark moved last.

## 4. How it works (`silver_merge`)
| Step | Detail |
| --- | --- |
| Incremental read | `ingest_ts > watermark` and `<= max(ingest_ts)` captured at start, so the batch is stable even if bronze is loading |
| DQ | Each `dq_rules` expression becomes a flag; NULL counts as failed. Counts per rule and load_date go to `ops.dq_results` |
| Quarantine | Rows failing any `quarantine` rule go to `bronze.quarantine_<entity>` with `_dq_failed_rules`; insert-if-absent so retries do not duplicate |
| Dedup | `row_number()` per merge key ordered by `sequence_col desc, ingest_ts desc, source_file desc` |
| MERGE | Insert new keys; update only `WHEN s.updated_at > t.updated_at` so late, older versions never overwrite newer ones |
| Watermark | `ops.watermark_control` updated only after the MERGE commits |
| Silver table | Change data feed enabled for incremental gold |

Not one transaction, but idempotent: a retry re-reads the same batch, the MERGE is a no-op for rows already applied, and quarantine skips rows already stored. Multi-statement transactions would make it atomic but need catalog-managed commits on every table written (off by default).

## 5. Reproduce
1. Run bronze (`02_bronze_ingestion/run_all_bronze`).
2. Run `silver_merge` (widget `entity = sales_orders`).
3. Run again: `NO_NEW_DATA`.
4. Run with `full_reprocess = true`: reads everything, inserts 0, updates 0.

## 6. Measure (day 1, sales_orders)
| Run | Rows read | Quarantined | Duplicates dropped | Inserted | Updated |
| --- | --- | --- | --- | --- | --- |
| First | 926 | 0 | 0 | 926 | 0 |
| Rerun | 0 (NO_NEW_DATA) | 0 | 0 | 0 | 0 |
| Full reprocess | 926 | 0 | 0 | 0 | 0 |

Silver: 926 rows, 926 distinct (order_id, order_line_no). All 3 DQ rules: 0 failures.

### SCD2 (`silver_scd2`, dealers and customers)
- Hash of `scd2_track_columns` decides whether a row is a real change; unchanged re-sends add nothing.
- Versions older than the current silver row are ignored (true out-of-order history insertion is a later lab).
- One MERGE closes the old current row and inserts the new versions together (staged source: insert rows with NULL merge key, close rows with the key).
- `test_scd2_logic` proves it on a scratch table: no-change skip, late-older ignore, two changes in one batch, new key, and idempotent re-delivery.

### Code layout
`silver_common` holds all shared functions (`%run ./silver_common`); `silver_merge` and `silver_scd2` are thin runners.

### Day 1, all silver tables
| Table | Rows | Distinct keys | Current rows | Rerun |
| --- | --- | --- | --- | --- |
| silver.sales_orders | 926 | 926 | n/a | full reprocess: 0 inserted, 0 updated |
| silver.vehicles | 13,000 | 13,000 | n/a | NO_NEW_DATA |
| silver.warranty_claims | 198 | 198 | n/a | not rerun |
| silver.dealers_scd2 | 200 | 200 | 200 | full reprocess: 0 new versions |
| silver.customers_scd2 | 20,000 | 20,000 | 20,000 | NO_NEW_DATA |

## 7. Production checklist
- [ ] Dedup inside the batch before MERGE (MERGE fails if several source rows match one target row).
- [ ] Sequence column condition on update for out-of-order data.
- [ ] Watermark written last.
- [ ] Quarantine reviewed and replayable; alert on non-zero.
- [ ] Cluster silver on merge keys when it grows (Liquid Clustering) to speed up MERGE.

## 8. Common mistakes
- MERGE without dedup: `DELTA_MULTIPLE_SOURCE_ROW_MATCHING_TARGET_ROW_IN_MERGE`.
- `whenMatchedUpdateAll()` without a sequence condition: late data overwrites newer data.
- Moving the watermark before the write: a failure loses the batch.
- `expr` returning NULL treated as pass (`quantity > 0` is NULL when quantity is NULL).
- Using `current_timestamp()` at read time as the watermark instead of the max processed value.

## 9. Interview questions
**Q1. How do you make a MERGE pipeline idempotent?**
Deterministic batch boundaries (watermark plus upper bound), dedup before MERGE, update only when the source is newer, insert-if-absent for side tables, and advance the watermark only after commit. A rerun then changes nothing.

**Q2. How do you handle late-arriving updates?**
Keep a sequence column (`updated_at`) and update only when `source.updated_at > target.updated_at`. A late, older version is ignored; a late, newer version wins.

**Q3. Fail the job or quarantine bad rows?**
Quarantine rows that are individually bad (null key, negative price) so good data still flows, and record counts per rule. Fail the job on systemic problems (schema broken, quarantine rate above a threshold).

## 10. My notes
_Write your own 3-line explanation here._
