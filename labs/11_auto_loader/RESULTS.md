# Lab 11 Auto Loader: results

Run: 23 Dec 2026, serverless, notebook `lab_11_auto_loader` top to bottom: 5 checks PASS. Explanation: [README.md](README.md). Data files: [OUTPUTS.md](OUTPUTS.md).

## What the results prove
| Result | Proves |
| --- | --- |
| run 1 5,000, run 2 3,000, run 3 0 rows | each file is loaded once; the checkpoint remembers |
| 501 rows with `_rescued_data` | unknown fields and wrong types are kept, not dropped |
| new checkpoint -> 8,501 duplicates | the checkpoint is the only memory of the stream |
| dedupe + `includeExistingFiles = false` -> 8,501 rows, 0 reloaded | how to recover and how to start a new checkpoint safely |

## Exact cell outputs

### 2. Setup
```
landed batch_1: 5 JSON files
```

### 3. Run 1
```
run 1 loaded 5,000 rows; files tracked in the checkpoint: 5
inferred schema: [('event_id', 'string'), ('event_ts', 'string'), ('event_type', 'string'), ('odometer_km', 'double'), ('speed_kmph', 'double'), ('vin', 'string'), ('_rescued_data', 'string'), ('source_file', 'string')]
```
| folder | size | ingestion_state |
| --- | --- | --- |
| batch_1 | 172151 | INGESTED |
| batch_1 | 172145 | INGESTED |
| batch_1 | 172086 | INGESTED |
| batch_1 | 172093 | INGESTED |
| batch_1 | 172023 | INGESTED |

### 4. Incremental
```
run 2 (batch_2 = 3 new files): 3,000 rows | run 3 (no new files): 0 rows
table: 8,000 rows, files tracked: 8
```

### 5. Bad data
| folder | rows | example |
| --- | --- | --- |
| batch_3 | 500 | {"tire_pressure_kpa":200.5,"_file_path":".../landing/batch_3/part-00000-...json"} |
| batch_4 | 1 | {"speed_kmph":"fast","_file_path":".../landing/batch_4/bad.json"} |
```
run 4 loaded 501 rows, 501 with _rescued_data; table columns unchanged: True
```

### 6. Break it
```
new checkpoint loaded 8,501 rows again: table 8,501 -> 17,002 rows, 8,501 distinct event_id, 8,501 duplicates
```

### 7. Fix
```
after dedupe: 8,501 rows | new checkpoint with includeExistingFiles=false loaded 0 rows
```

### 8. Check and log
```
PASS: incremental: run 1 5,000 rows, run 2 only the 3 new files (3,000)
PASS: rerun with no new files loads 0 rows (exactly-once per file)
PASS: extra field (500 rows) and wrong type (1 row) kept in _rescued_data, nothing lost
PASS: problem reproduced: new checkpoint re-loaded every file, 8,501 duplicates
PASS: fix: duplicates removed; includeExistingFiles=false skips old files
logged 11_auto_loader | rerun, no new files | rows_loaded: 8501 -> 0 rows
logged 11_auto_loader | new checkpoint location | duplicate_rows: 8501 -> 0 rows
logged 11_auto_loader | bad records | rescued_rows: 501 -> 501 rows
```

## Findings while building the lab
* First version kept the schema location inside each checkpoint. The new checkpoint then re-inferred the schema from all files, found `tire_pressure_kpa`, and the write failed with `DELTA_METADATA_MISMATCH` ("Table ACLs are enabled ... automatic schema migration is not allowed" without `mergeSchema`). The lab now uses one stable schema location.
* With `schemaEvolutionMode = addNewColumns` (default) the stream stops with `UNKNOWN_FIELD_EXCEPTION.NEW_FIELDS_IN_RECORD_WITH_FILE_PATH`; on serverless the notebook cell is marked failed even when the exception is caught ("Some streams terminated before this command could finish"). That scenario moves to lab 18 (run as a job with retries).
* On serverless (Spark Connect) `query.lastProgress` returned `None` after `availableNow`, so rows per run are measured as the table row count difference.

## Related labs
* [Lab 12 checkpointing](../12_checkpointing/README.md), [Lab 18 schema evolution](../18_schema_evolution/README.md), [Lab 21 idempotency](../21_idempotency/README.md), [Lab 22 quarantine](../22_data_quality_quarantine/README.md); pipeline module `pipeline/02_bronze_ingestion`.

## Revision notes
* 
