# Lab 20 Change Data Feed: results

Run: 23 Dec 2026, serverless, notebook `lab_20_change_data_feed` top to bottom: 7 checks PASS. Explanation: [README.md](README.md). Data files: [OUTPUTS.md](OUTPUTS.md).

## What the results prove
| Result | Proves |
| --- | --- |
| UPDATE 200 -> 200 pre + 200 post | an update is recorded as old and new image |
| DELETE 50 -> 50 delete, MERGE -> 100 pre/post + 50 insert | every DML type appears with its version |
| naive MERGE fails (multiple source rows) | change rows must be reduced to one per key |
| 300 net changes, replica = source | latest-per-key MERGE is a correct incremental refresh |
| 700 rows read instead of 15,400 | CDF refresh reads only what changed |
| default table returns changes without the property | automatic CDF from row tracking |
| no row tracking -> error; legacy CDF only from enabling version | where CDF is not available |

## Exact cell outputs

### 2. Build
```
source 15,400 rows | replica 15,400 rows | CDF: true
update 200 | delete 50 | MERGE update 100 (all already updated once) + 50 new vins
```

### 3. Change the source
```
MERGE metrics: {'num_affected_rows': 150, 'num_updated_rows': 100, 'num_deleted_rows': 0, 'num_inserted_rows': 50}
source now 15,400 rows
```
| version | operation | numUpdatedRows | numDeletedRows | numTargetRowsUpdated | numTargetRowsInserted |
| --- | --- | --- | --- | --- | --- |
| 0 | CREATE TABLE AS SELECT | | | | |
| 1 | UPDATE | 200 | | | |
| 2 | DELETE | | 50 | | |
| 3 | MERGE | | | 100 | 50 |

### 4. Read the change feed
| _commit_version | _change_type | count |
| --- | --- | --- |
| 1 | update_postimage | 200 |
| 1 | update_preimage | 200 |
| 2 | delete | 50 |
| 3 | insert | 50 |
| 3 | update_postimage | 100 |
| 3 | update_preimage | 100 |

```
change rows since version 0: 700
```
| vin | msrp | inventory_status | _change_type | _commit_version |
| --- | --- | --- | --- | --- |
| 1APEE19P000001064 | 44100.0 | SOLD | update_postimage | 1 |
| 1APEE19P000001064 | 42000.0 | SOLD | update_preimage | 1 |
| 1APEE19P000001064 | 44100.0 | RECALLED | update_postimage | 3 |
| 1APEE19P000001064 | 44100.0 | SOLD | update_preimage | 3 |

### 5. Break it
```
naive MERGE -> [DELTA_MULTIPLE_SOURCE_ROW_MATCHING_TARGET_ROW_IN_MERGE] Cannot perform Merge as multiple source rows matched and attempted to modify the same
```

### 6. Fix
```
net changes per type: {'update_postimage': 200, 'delete': 50, 'insert': 50}
MERGE into replica: {'num_affected_rows': 300, 'num_updated_rows': 200, 'num_deleted_rows': 50, 'num_inserted_rows': 50}
next run starts after version 3
replica vs source: 0 missing, 0 extra | replica 15,400 rows
incremental refresh read 700 change rows (300 net) instead of 15,400 source rows
```

### 7. Limits: automatic vs legacy CDF
```
features of a default table: ['appendOnly', 'catalogManaged', 'clustering', 'deletionVectors', 'domainMetadata', 'inCommitTimestamp', 'invariants', 'rowTracking', 'v2Checkpoint', 'vacuumProtocolCheck']
a) no CDF property, row tracking on -> [('update_postimage', 100), ('update_preimage', 100)]
b) no row tracking, no CDF -> [DELTA_MISSING_ROW_TRACKING_FOR_CDC] Error getting change data for autopulse_dev.lab.l20_no_row_tracking as row tracking was not enabled. ...
c) CDF enabled at version 2, read from 0 -> [DELTA_MISSING_CHANGE_DATA] Error getting change data for range [0 , 3] as change data was not
   read from version 2 -> [('update_postimage', 100), ('update_preimage', 100)]
```

### 8. Check and log
```
PASS: UPDATE of 200 rows = 200 pre + 200 post images
PASS: DELETE of 50 rows = 50 delete rows
PASS: MERGE inserted 50 rows = 50 insert rows
PASS: naive MERGE of all change rows fails (several changes per key)
PASS: latest change per key: 300 net changes, replica = source
PASS: automatic CDF: a row-tracking table returns changes without the CDF property
PASS: no row tracking: no changes until legacy CDF is enabled, and only from that version on
logged 20_change_data_feed | refresh replica | rows_read: 15400 -> 700 rows
logged 20_change_data_feed | refresh replica | rows_merged: 15400 -> 300 rows
```

## Findings while building the lab
* The first version of cell 7 expected an error from `table_changes` on a table without the CDF property; it returned changes instead. Cause: **automatic CDF** on row-tracking tables (UC managed default). The cell now shows automatic CDF, a table without row tracking, and legacy CDF enabled later.
* Automatic OPTIMIZE commits add versions but no change rows.

## Related labs
* [Lab 14 time travel](../14_time_travel/README.md): snapshot diff instead of change rows.
* [Lab 15 MERGE INTO](../15_merge_into/README.md), [Lab 19 SCD2](../19_scd2/README.md), [Lab 12 checkpointing](../12_checkpointing/README.md) (streaming CDF consumer).

## Revision notes
* 
