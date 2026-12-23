# Lab 18: Schema enforcement and evolution

Notebook: `lab_18_schema_evolution` | Compute: serverless or carsync_cluster | Time: ~1 min | Week 2

## 1. Concept
* **Enforcement** (schema on write): Delta rejects writes with unknown columns or values that cannot be cast to the column type.
* **Evolution** is explicit, per change type:

| Change | Mechanism | Rewrites data? |
| --- | --- | --- |
| add column (append / overwrite) | `mergeSchema` option (or `spark.databricks.delta.schema.autoMerge.enabled`) | no |
| add column (MERGE) | `MERGE WITH SCHEMA EVOLUTION` | no |
| widen type INT->BIGINT, FLOAT->DOUBLE, DECIMAL precision, DATE->TIMESTAMP_NTZ | `delta.enableTypeWidening = true` | no |
| rename / drop column | `delta.columnMapping.mode = name` | no (metadata only) |
| any other type change | `overwrite` + `overwriteSchema` | yes |
| Auto Loader new field | `addNewColumns` (default): stream fails once, restart picks it up; `rescue`: goes to `_rescued_data` | no |

## 2. Problem it solves / production symptoms
* Job fails after a source team adds a column (`DELTA_METADATA_MISMATCH`, `UnknownFieldException`).
* Numbers overflow (`CAST_OVERFLOW_IN_TABLE_INSERT`) when an ID / counter grows past INT.
* A rename silently breaks dashboards (`UNRESOLVED_COLUMN`).

## 3. Fix in one line
Allow only the evolution you expect (mergeSchema for additive changes, type widening for numeric growth, column mapping for renames) and keep everything else failing loudly.

## 4. Why it happens (internals) - my run
* Append with extra `battery_kwh`: `DELTA_METADATA_MISMATCH`; with mergeSchema OK, 15,400 old rows NULL.
* 3,000,000,000 into `model_year INT`: `CAST_OVERFLOW_IN_TABLE_INSERT`; after `delta.enableTypeWidening` + mergeSchema the column is BIGINT and the 5 values are kept.
* `'big'` into DOUBLE with mergeSchema: `CAST_INVALID_INPUT` (mergeSchema never makes types incompatible).
* Rename without column mapping: `DELTA_UNSUPPORTED_RENAME_COLUMN.ENABLE_COLUMN_MAPPING`; with it OK and no files rewritten; old `SELECT msrp` -> `UNRESOLVED_COLUMN.WITH_SUGGESTION`.
* MERGE setting a new column: `DELTA_MERGE_UNRESOLVED_EXPRESSION`; `MERGE WITH SCHEMA EVOLUTION` adds `warranty_years` (300 rows).
* Final: 15,505 rows = 15,400 + 100 + 5, history versions 0-6.
* Small values (fitting INT) from a BIGINT source are cast silently - only overflow fails.

## 5. Reproduce
Cells 2-7 in order (each failing write is caught and its error class printed).

## 6. Measure (serverless, 23 Dec 2026)
| Scenario | Failed writes before | After the fix |
| --- | --- | --- |
| append with new column | 1 (`DELTA_METADATA_MISMATCH`) | 0 (mergeSchema) |
| BIGINT into INT | 1 (`CAST_OVERFLOW`) | 0 (type widening) |
| rename column | 1 (needs column mapping) | 0 |

## 7. Production checklist
* Bronze: Auto Loader `addNewColumns` + job task retries (AutoPulse bronze tasks) or `rescue` mode; schema hints for known types.
* Silver: explicit select list; mergeSchema only where additive changes are expected; alert on new columns.
* Use type widening before IDs / counters overflow; check protocol impact (table features) for external readers.
* Renames: column mapping, then update downstream views / dashboards (UC lineage shows consumers); streaming readers need `schemaTrackingLocation`.
* Never use `overwriteSchema` in a scheduled job.

## 8. Common mistakes
* Turning on `autoMerge` globally: typos in a column name create new columns.
* Expecting mergeSchema to change a column type.
* Renaming without telling consumers.
* Catching the Auto Loader schema-change failure and not restarting the stream.

## 9. Interview questions
1. **Schema enforcement vs evolution?** Enforcement rejects mismatched writes; evolution (mergeSchema, MERGE WITH SCHEMA EVOLUTION, type widening, column mapping) changes the schema on purpose.
2. **A source adds a column, what happens in your pipeline?** Auto Loader fails once with the new column recorded, job retry restarts it; silver picks it up only if mergeSchema / explicit change.
3. **How do you rename a column without rewriting data?** Column mapping mode `name`, then ALTER TABLE RENAME COLUMN.
4. **INT column overflowing?** Enable type widening, ALTER COLUMN TYPE BIGINT, no rewrite.
5. **What does mergeSchema not do?** Incompatible type changes; needs overwriteSchema (full rewrite).

## 10. My notes
* My prediction:
* Error classes I saw:
* My 3-line interview answer:
