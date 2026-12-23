# Lab 19 SCD2: results

Run: 23 Dec 2026, serverless, notebook `lab_19_scd2` top to bottom: 6 checks PASS. Explanation: [README.md](README.md). Data files: [OUTPUTS.md](OUTPUTS.md).

## What the results prove
| Table | Rows after batch 2 | Proves |
| --- | --- | --- |
| `l19_dim_scd1` | 1,050 | SCD1 has no history |
| `l19_dim_naive` | 1,350 (100 spurious versions) | change detection is required |
| `l19_dim` | 1,250, rerun 0 written | row-hash SCD2 is correct and idempotent |

## Exact cell outputs
```
===== 2. Setup
batch 1: 1,000 rows | batch 2: 350 rows (200 changed, 100 unchanged, 50 new)

===== 3. SCD1
SCD1: {'rows': 1050, 'current_rows': 1050, 'vins': 1050, 'max_current_per_vin': 1} -> the old price of the 200 changed vehicles is gone

===== 4. Break it
naive batch 2: {'numTargetRowsUpdated': 300, 'numTargetRowsInserted': 350} | {'rows': 1350, 'current_rows': 1050, 'vins': 1050, 'max_current_per_vin': 1}
versions identical to the previous version (spurious): 100

===== 5. Fix
batch 1: {'numTargetRowsUpdated': 0, 'numTargetRowsInserted': 1000} | batch 2: {'numTargetRowsUpdated': 200, 'numTargetRowsInserted': 250} | {'rows': 1250, 'current_rows': 1050, 'vins': 1050, 'max_current_per_vin': 1}
batch 2 rerun: {'numTargetRowsUpdated': 0, 'numTargetRowsInserted': 0} | {'rows': 1250, 'current_rows': 1050, 'vins': 1050, 'max_current_per_vin': 1}

===== 6. Point-in-time lookup
2026-01-15  45360.0
current     46360.0
1APEE19C000000001  45360.0  2026-01-01  2026-02-01  False
1APEE19C000000001  46360.0  2026-02-01  NULL        True

===== 7. Check and log
PASS: SCD1 keeps one row per vehicle (1,050): no history
PASS: problem reproduced: naive SCD2 adds 100 versions for unchanged re-sent rows
PASS: SCD2 with row hash: 200 closed, 250 inserted (200 new versions + 50 new vins) -> 1,250 rows
PASS: exactly one current row per vin
PASS: rerun of batch 2 changes nothing (idempotent)
PASS: point in time: 1APEE19C000000001 cost 45,360 on 2026-01-15, 46,360 now
logged 19_scd2 | re-sent unchanged rows | dimension_rows: 1350 -> 1250 rows
logged 19_scd2 | rerun batch 2 | rows_written: 450 -> 0 rows
```

## Notes
* The warning "No Partition Defined for Window operation" comes from `row_number() OVER (ORDER BY vin)` on 1,050 rows; harmless here, a real problem on big data (lab 09).
* Related: [Lab 15 MERGE](../15_merge_into/README.md), [Lab 21 idempotency](../21_idempotency/README.md), pipeline/03_silver_transform/silver_scd2 (hand-written SCD2).

## Revision notes
* 
