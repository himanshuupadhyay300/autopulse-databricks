# 02_bronze_ingestion: incremental file ingestion with Auto Loader

## 1. Concept
Bronze stores source data as delivered, plus audit columns, loaded incrementally so every file is processed exactly once.

## 2. Problem it solves
- Reprocessing the whole landing folder every run (slow, creates duplicates).
- Pipelines breaking when a source adds a column.
- No answer to "which file did this row come from, and when did it arrive?"

## 3. Fix in one line
Auto Loader (`cloudFiles`) + checkpoint + `availableNow` trigger + rescued data column + audit columns + run/file logs.

## 4. How it works
| Piece | What it does |
| --- | --- |
| `cloudFiles.schemaLocation` | Stores the inferred schema and its versions (`/Volumes/autopulse_dev/ops/checkpoints/_schemas/<entity>`) |
| `checkpointLocation` | Records every file already processed, which gives exactly-once loading (`.../checkpoints/bronze/<entity>`) |
| `trigger(availableNow=True)` | Processes all new files, then stops: streaming semantics at batch cost |
| `cloudFiles.inferColumnTypes` + `schemaHints` | Real types instead of all strings; hints pin the important ones |
| `schemaEvolutionMode = rescue` | Never fails on drift; unexpected columns or bad types go to `_rescued_data` |
| `_metadata.file_path` etc. | Audit columns: `load_date`, `source_file`, `file_size`, `file_modification_ts`, `ingest_ts`, `run_id` |

Notebooks:
- `bronze_ingest`: one entity (widget `entity`), fully driven by `config/pipeline_config.json`; returns a JSON summary via `dbutils.notebook.exit`.
- `run_all_bronze`: loops over enabled entities with `dbutils.notebook.run` and a shared run id; continues past a failed entity, then fails at the end.

## 5. Reproduce
1. Generate a day with `01_data_generator/01_generate_day`.
2. Run `run_all_bronze` (or `bronze_ingest` with one entity).
3. Run again: every entity reports 0 rows.

## 6. Measure (day 1)
| Table | Rows | Files | Duplicate keys | Rescued rows | Rerun rows |
| --- | --- | --- | --- | --- | --- |
| bronze.vehicles | 13,000 | 1 | 0 | 0 | 0 |
| bronze.dealers | 200 | 1 | 0 | 0 | 0 |
| bronze.customers | 20,000 | 1 | 0 | 0 | 0 |
| bronze.sales_orders | 926 | 24 | 0 | 0 | 0 |
| bronze.warranty_claims | 198 | 1 | 0 | 0 | 0 |
| bronze.telematics_events | 120,000 | 12 | 0 | 0 | 0 |

`ops.file_ingestion_log` matches exactly (40 files). Types verified in `information_schema.columns` (DATE, TIMESTAMP, INT, DOUBLE, BOOLEAN as hinted).

## 7. Production checklist
- [ ] One checkpoint per stream, never shared, never inside the data folder.
- [ ] Schema location per entity; hints for keys, dates, money.
- [ ] Rescued data column monitored (alert when non-zero).
- [ ] Bronze is append-only; dedup/merge happens in silver.
- [ ] File notification mode (`cloudFiles.useNotifications`) for large directories with many files.

## 8. Common mistakes
- Deleting or moving the checkpoint, so everything reloads as duplicates.
- `spark.read` over the whole folder each day instead of incremental ingestion.
- Using `inferSchema` (batch option) with Auto Loader; the right option is `cloudFiles.inferColumnTypes`.
- Changing the source path or format while keeping the old checkpoint.
- Treating `_rescued_data` as noise instead of a data-contract signal.

## 9. Interview questions
**Q1. How does Auto Loader guarantee a file is not loaded twice?**
Discovered files are tracked in RocksDB state inside the checkpoint. A rerun only processes files not in that state, and Delta's transactional commit with the checkpoint offsets gives exactly-once delivery to the table.

**Q2. A source added a column overnight. What happens?**
It depends on `schemaEvolutionMode`. `addNewColumns` stops the stream once, updates the schema, and the job retry continues. `rescue` keeps running and puts the new field in `_rescued_data`. `failOnNewColumns` stops until someone updates the contract.

**Q3. Why availableNow instead of a scheduled batch read?**
You keep incremental, exactly-once file tracking and schema evolution, while compute only runs during the scheduled job. It also processes a backlog in rate-limited batches instead of one huge read.

## 10. My notes
_Write your own 3-line explanation here._
