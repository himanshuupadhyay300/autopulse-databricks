# Lab 18 Schema evolution: results

Run: 23 Dec 2026, serverless, notebook `lab_18_schema_evolution` top to bottom: 6 checks PASS. Explanation: [README.md](README.md). Data files: [OUTPUTS.md](OUTPUTS.md).

## What the results prove
| Write | Without evolution | With evolution |
| --- | --- | --- |
| extra column | DELTA_METADATA_MISMATCH | mergeSchema: OK, old rows NULL |
| BIGINT 3e9 into INT | CAST_OVERFLOW_IN_TABLE_INSERT | type widening: OK, column BIGINT |
| 'big' into DOUBLE | CAST_INVALID_INPUT | still fails (correct) |
| rename msrp | DELTA_UNSUPPORTED_RENAME_COLUMN.ENABLE_COLUMN_MAPPING | column mapping: OK, no rewrite; old readers UNRESOLVED_COLUMN |
| MERGE new column | DELTA_MERGE_UNRESOLVED_EXPRESSION | WITH SCHEMA EVOLUTION: OK |

## Exact cell outputs
```
===== 2. Setup
autopulse_dev.lab.l18_vehicles: 15,400 rows | vin string, model string, model_year int, msrp double

===== 3. New column
append with extra column       : DELTA_METADATA_MISMATCH
same append with mergeSchema   : OK | vin string, model string, model_year int, msrp double, battery_kwh double
old rows get NULL battery_kwh: 15,400

===== 4. Wider type
BIGINT 3e9 into INT           : CAST_OVERFLOW_IN_TABLE_INSERT
with type widening + mergeSchema: OK | model_year is now bigint, rows with 3e9: 5

===== 5. Wrong type
'big' into DOUBLE, mergeSchema on: CAST_INVALID_INPUT

===== 6. Rename
rename without column mapping : DELTA_UNSUPPORTED_RENAME_COLUMN.ENABLE_COLUMN_MAPPING
rename with column mapping    : OK | files rewritten: False | vin string, model string, model_year bigint, list_price double, battery_kwh double
old query SELECT msrp        : UNRESOLVED_COLUMN.WITH_SUGGESTION

===== 7. MERGE WITH SCHEMA EVOLUTION
MERGE setting a new column      : DELTA_MERGE_UNRESOLVED_EXPRESSION
MERGE WITH SCHEMA EVOLUTION     : OK | rows with warranty_years: 300 | vin string, model string, model_year bigint, list_price double, battery_kwh double, warranty_years int
history: 0 CREATE TABLE AS SELECT, 1 WRITE, 2 SET TBLPROPERTIES, 3 WRITE, 4 SET TBLPROPERTIES, 5 RENAME COLUMN, 6 MERGE

===== 8. Check and log
PASS: extra column rejected by enforcement; mergeSchema adds it (15,400 old rows NULL)
PASS: INT overflow rejected; type widening INT -> BIGINT keeps the 5 large values
PASS: string into DOUBLE fails even with mergeSchema
PASS: rename needs column mapping; old readers of msrp fail (problem reproduced)
PASS: MERGE WITH SCHEMA EVOLUTION adds warranty_years to 300 rows
PASS: no rows lost or duplicated: 15,505 = 15,400 + 100 + 5
logged 18_schema_evolution | append with new column | failed_writes: 1 -> 0 writes
logged 18_schema_evolution | BIGINT into INT column | failed_writes: 1 -> 0 writes
logged 18_schema_evolution | rename column | failed_writes: 1 -> 0 ddl
```

## Notes
* Extra test (scratch): BIGINT values 0-2 appended to an INT column succeed and stay INT - Delta casts silently when values fit; only overflow fails.
* Auto Loader `addNewColumns` is not run here: on serverless a stream failure marks the notebook cell failed even when caught (lab 11 finding). Production pattern: job task retries (pipeline/02_bronze_ingestion).

## Revision notes
* 
