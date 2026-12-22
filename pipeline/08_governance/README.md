# 08_governance

## 1. Concept
Unity Catalog governance = classify (tags), protect (column masks, row filters), grant least privilege, and audit (system tables, lineage).

## 2. Problem
Customer email, phone and name flow from DMS files into silver, gold and the SDP tables. Analysts need gold, but must not see raw PII.

## 3. Fix in one line
Tag PII columns, mask email/phone on `gold.dim_customer` for everyone outside `autopulse_pii_readers`, and grant analysts gold only.

## 4. How it works
Notebook `apply_governance` (idempotent, widgets catalog, apply_grants):
* Column tags `pii` (email/phone/name) and `sensitivity = confidential` on silver.customers_scd2, gold.dim_customer, sdp.customers_history; table tags `contains_pii`, `data_owner`.
* Mask UDFs `ops.mask_email` (`d***@example.com`) and `ops.mask_phone` (`***-***-7099`) use `is_account_group_member('autopulse_pii_readers')`.
* Masks only on gold: silver SCD2 compares stored values with incoming ones; a masked read would make every customer look changed. Mask the consumption layer, or exempt the ETL identity.
* Grants are printed by default; set `apply_grants = true` once groups `autopulse_analysts` and `autopulse_engineers` exist.
* Next step at scale: governed tags + ABAC `CREATE POLICY ... COLUMN MASK ... MATCH COLUMNS has_tag_value('pii','email')` on the catalog, so new tables are masked automatically.

## 5. Reproduce
Run `apply_governance`, then `SELECT email, phone FROM autopulse_dev.gold.dim_customer LIMIT 5` (masked) vs silver.customers_scd2 (clear, ETL layer).

## 6. Measure
| Check | Result |
| --- | --- |
| pii column tags | 9 (3 tables) |
| gold email / phone as non-member | `d***@example.com` / `***-***-7099` |
| silver email for ETL | clear text |
| build_gold after masking (INSERT OVERWRITE + MERGE) | SUCCESS, mask still applied, 20,301 rows |

## 7. Production checklist
- [ ] PII inventory reviewed with data owner.
- [ ] Masks or ABAC policies on every consumption table with PII.
- [ ] Grants to groups, never to users.
- [ ] Jobs run as service principals; ETL principal exempt from masks it must read through.
- [ ] Audit: `system.access.audit`, lineage in Catalog Explorer.

## 8. Common mistakes
* Masking a table the ETL reads for change detection.
* Free-form tags with inconsistent values (`PII`, `pii`, `Pii`); use governed tags.
* Granting SELECT on the catalog instead of a schema.
* Forgetting EXECUTE on the mask function.

## 9. Interview questions
1. Column mask vs row filter vs dynamic view?
2. Manual masks vs ABAC policies?
3. How do you find all PII columns in a catalog?
4. How do you give one team clear text and everyone else masked values?
5. What does UC lineage show and where?

## 10. My notes
