# Lab 28 Predictive optimization: results

Run: 23 Dec 2026, serverless, notebook `lab_28_predictive_optimization` top to bottom: 6 checks PASS. Explanation: [README.md](README.md). Data files: [OUTPUTS.md](OUTPUTS.md).

## What the results prove
| Result | Proves |
| --- | --- |
| catalog / schema / table: ENABLE (inherited from METASTORE) | PO is on by default; tables inherit it |
| 3 commits by service identity on `silver.telematics_events` | PO really ran on AutoPulse, without any job of ours |
| 9 files and 0 PO commits right after 40 appends | PO is asynchronous; auto compaction only partly helps |
| statistics 91,542 vs real 93,868 -> 93,868 after ANALYZE | table statistics go stale until ANALYZE (PO or you) |
| DISABLE on schema -> table DISABLE (inherited from SCHEMA lab) | setting is inherited downwards |

## Exact cell outputs

### 2. Where is PO on?
| level | name | predictive_optimization |
| --- | --- | --- |
| CATALOG | autopulse_dev | ENABLE (inherited from METASTORE metastore_azure_centralindia) |
| SCHEMA | autopulse_dev.lab | ENABLE (inherited from METASTORE metastore_azure_centralindia) |
| TABLE | autopulse_dev.silver.telematics_events | ENABLE (inherited from METASTORE metastore_azure_centralindia) |

### 3. Evidence
| maintained_by | operation | commits | tables |
| --- | --- | --- | --- |
| auto compaction (after your write) | OPTIMIZE | 8 | 6 |
| predictive optimization (service identity) | LIQUID TAGGING | 1 | 1 |
| predictive optimization (service identity) | OPTIMIZE | 2 | 1 |
| you (manual) | CLUSTER BY | 2 | 2 |

| table | version | ts | operation |
| --- | --- | --- | --- |
| autopulse_dev.silver.telematics_events | 6 | 2026-12-22 11:32:47 | OPTIMIZE |
| autopulse_dev.silver.telematics_events | 7 | 2026-12-22 11:32:57 | OPTIMIZE |
| autopulse_dev.silver.telematics_events | 8 | 2026-12-22 11:33:00 | LIQUID TAGGING |
```
31 managed tables scanned, 3 commits by predictive optimization
```

### 4. Build
```
40 writes, 93,868 rows, 9 files, auto compactions during the writes: 1
table PO setting: ENABLE (inherited from METASTORE metastore_azure_centralindia)
```

### 5. Break it
```
commits by predictive optimization right after the job: 0
files: 9 (target ~1 for 93,868 rows)
table statistics say 91542 rows, the table has 93,868
```

### 6. Fix
```
files 9 -> 1 | statistics rows 91542 -> 93868 (real 93,868)
table setting after schema DISABLE: DISABLE (inherited from SCHEMA lab)
table setting after schema INHERIT: ENABLE (inherited from METASTORE metastore_azure_centralindia)
```

### 7. Check and log
```
PASS: PO is on for the catalog (inherited)
PASS: PO commits found in AutoPulse history: 3 (service identity, not you)
PASS: problem reproduced: 9 files and no PO commit right after the writes
PASS: manual OPTIMIZE + ANALYZE: 1 file, statistics match the table
PASS: schema DISABLE reaches the table: DISABLE (inherited from SCHEMA lab)
PASS: schema back to INHERIT
logged 28_predictive_optimization | 40 small appends | num_files: 9 -> 1 files
logged 28_predictive_optimization | 40 small appends | stats_rows: 91542 -> 93868 rows
logged 28_predictive_optimization | autopulse_dev history | maintenance_commits: 8 -> 3 commits
```

## Findings while building the lab
* `system.storage.predictive_optimization_operations_history` -> `INSUFFICIENT_PERMISSIONS`: history of the tables is the only evidence available to this user.
* PO ran on `silver.telematics_events` ~8 minutes after its third MERGE (22 Dec), and never on the lab tables (they are dropped and recreated too often).
* The lab schema has `defaultClusterByAuto = true`: new tables get `clusterByAuto = true`.
* The first run failed at the last `log_metric` (`None` value); its 2 partial metric rows were deleted and the lab rerun, so every metric is logged once.
* Lab 13's path table and other external tables are not maintained by PO.

## Related labs
* [Lab 01 OPTIMIZE](../01_optimize/README.md), [Lab 03 VACUUM](../03_vacuum/README.md), [Lab 17 liquid clustering](../17_liquid_clustering/README.md), [Lab 24 deletion vectors](../24_deletion_vectors/README.md).

## Revision notes
* 
