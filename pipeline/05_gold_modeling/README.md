# 05_gold_modeling

## 1. Concept
Kimball star schema: conformed dimensions (who, what, where, when) around facts (measurable events), each fact with one declared grain. Three fact types: transaction (`fact_sales`, `fact_warranty_claim`), periodic snapshot (`fact_telematics_daily`), accumulating snapshot (`fact_order_fulfillment`).

## 2. Problem
Silver is shaped like the source systems. Analysts need simple joins, history-correct dealer and customer attributes (what tier was the dealer when the car was sold?), and facts that never point at a missing dimension row.

## 3. Fix in one line
Deterministic hash surrogate keys, point-in-time joins to SCD2 dimensions, `-1` unknown members with automatic re-resolution, and incremental MERGE per fact driven by a gold watermark.

## 4. How it works
Notebook `build_gold` (widgets run_id, job_name, full_rebuild):

| Table | Type | Grain | Load |
| --- | --- | --- | --- |
| dim_date | dimension | day 2020-2030 (4,018 rows) | seeded once |
| dim_vehicle | SCD1 | VIN | incremental MERGE |
| dim_dealer / dim_customer | SCD2 | version | rebuilt from silver history (small) |
| dim_fault_code | reference | fault code | curated seed + auto-added new codes |
| fact_sales | transaction | order line | MERGE |
| fact_warranty_claim | transaction | claim | MERGE |
| fact_telematics_daily | periodic snapshot | vehicle x day | MERGE |
| fact_order_fulfillment | accumulating snapshot | order | MERGE of touched orders |

* Surrogate key = `xxhash64(business key[, effective_from])`: same key after any rebuild, no identity-column coordination.
* Point-in-time: `fact_ts >= effective_from AND (fact_ts < effective_to OR effective_to IS NULL)`.
* Late-arriving dimension: no match -> key `-1`; every run re-selects fact rows with `-1` and re-resolves them.
* Watermark per fact in `ops.watermark_control` (layer gold) on `silver_updated_ts`, moved only after its MERGE.
* Informational PRIMARY KEY / FOREIGN KEY constraints document the model (shown in Catalog Explorer, used by BI tools).

## 5. Reproduce
Run `build_gold`. Run again: 0 inserted / 0 updated for every fact (dims dealer/customer are rewritten, same content).

## 6. Measure (day 1)
| Check | Gold | Expected |
| --- | --- | --- |
| fact_sales rows / net amount | 926 / 19,185,309.41 | silver 926 / 19,185,309.41 |
| fact_order_fulfillment rows | 565 | distinct orders 565 |
| fact_warranty_claim rows / amount | 198 / 329,678.66 | silver same |
| fact_telematics_daily rows / events | 10,000 / 120,000 | silver same |
| dims (incl. unknown) vehicle / dealer / customer | 13,001 / 201 / 20,001 | silver + 1 |
| facts with -1 keys | 0 | 0 |
| orphan foreign keys | 0 | 0 |

## 7. Production checklist
- [ ] Grain written down for every fact.
- [ ] Unknown member row in every dimension; monitor the -1 count.
- [ ] Point-in-time join for SCD2, not `is_current = true` (that rewrites history).
- [ ] Reconcile counts and amounts to silver after each load.
- [ ] Cluster facts by the main filter column (`date_key`).

## 8. Common mistakes
* Joining SCD2 on `is_current` for historical facts.
* Inner joins to dimensions (facts silently disappear when a dimension is late).
* Identity-column surrogate keys plus a dimension rebuild (all keys change, facts break).
* Summing a semi-additive measure (e.g. `last_odometer_km`) across days.

## 9. Interview questions
1. Transaction vs periodic snapshot vs accumulating snapshot fact?
2. How do you handle a late-arriving dimension?
3. Hash surrogate keys vs identity columns: trade-offs?
4. How do you join a fact to an SCD2 dimension?
5. Star vs snowflake, and why a degenerate dimension (order_id) stays in the fact?

## 10. My notes
