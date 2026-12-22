# AutoPulse: Production Data Pipeline Learning Project (Master Plan and Checklist)

AutoPulse is a connected-vehicle and dealer analytics platform for a car manufacturer, built on Azure Databricks to learn **real production data engineering**: daily data arrival, medallion pipeline, star schema, orchestration, governance, monitoring, performance root cause analysis (RCA) and CI/CD.

This README is the **master checklist**. Every folder has its own `README.md` (concept + steps + interview questions). Tick each box when you have **run it, broken it, fixed it and explained it in your own words**.

---

## How to use this checklist

1. Work in phase order (section 9). Do not skip ahead.
2. In each folder: read `README.md` -> run the notebook -> change one thing and predict the result -> break it -> fix it -> write your 3-line interview answer.
3. Commit after each folder: `git commit -m "feat(<folder>): <what you learned>"`.
4. Record measurements in `autopulse_dev.ops.lab_metrics` and RCA findings in `autopulse_dev.ops.rca_log`.

**Legend:** `[ ]` not started, `[~]` in progress (edit manually), `[x]` done.

### Build status (code built and run in dev; the checkboxes below stay yours to tick after you study each module)

| Module | Main assets | Verified result |
| --- | --- | --- |
| 00_setup | catalog/schemas, ops tables, config loader | catalog `autopulse_dev` + 5 schemas |
| 01_data_generator | `01_generate_day` | days 1-5 landed; landing check ignores injected files |
| 02-03 bronze/silver | `bronze_ingest`, `silver_merge`, `silver_scd2` | MERGE + SCD2, DQ + quarantine |
| 04_streaming_telematics | `silver_telematics_stream` | 120k events/day, availableNow |
| 05_gold_modeling | `build_gold` | 5 dims + 4 facts |
| 06_declarative_pipeline | SDP `autopulse_sdp_dev` | bronze/silver/gold in `autopulse_dev.sdp` |
| 07_orchestration | job `autopulse_daily_dev` (15 tasks incl. `reconcile`) | days 4 and 5 SUCCESS |
| 08_governance | `apply_governance` | PII tags, masks on gold.dim_customer |
| 09_observability | `reconcile_and_health` + 4 views | 30/30 PASS (5 days x 6 entities) |
| 10_performance_rca | `perf_rca_lab` | small files + UDF before/after in ops.lab_metrics |
| 11_cicd | `databricks.yml`, `11_cicd/resources/*.yml` | `bundle validate --strict -t dev` OK (not deployed) |
| 12_failure_scenarios | `inject_failures`, `verify_failures` | day 5: duplicate, drift, corrupt all handled; 3 bugs found and fixed |
| labs/ | not built yet | next phase |

---

## 1. Decisions and environment

| Item | Value |
| --- | --- |
| Repo | `https://github.com/himanshuupadhyay300/autopulse-databricks` (Databricks Git folder `/Workspace/autopulse-repo/autopulse-databricks`) |
| Raw data (ADLS) | `abfss://landing@carsynstorageaccount.dfs.core.windows.net/autopulse/` |
| External location | `adls-location` (credential `adls-connection`) |
| Catalog | `autopulse_dev` (later `autopulse_prod` via bundles) |
| Compute | `carsync_cluster` (DBR 17.3, single node, 4 cores, 16 GB, Standard access mode); Serverless Starter Warehouse for SQL / Query Profile |
| Orchestration | Lakeflow Jobs |
| Data size | About 1 GB raw over 30 simulated days (from 2026-01-01); one optional "big day" (~10M telematics events) for RCA |

---

## 2. Architecture

```mermaid
flowchart LR
    subgraph Sources
        DMS[DMS: dealers, customers, sales_orders]
        MES[MES: vehicles]
        WAR[Warranty: claims]
        TEL[Telematics: events]
    end
    GEN[01_data_generator<br/>one day per run] --> ADLS[(ADLS landing/autopulse<br/>load_date=YYYY-MM-DD)]
    Sources -.simulated by.-> GEN
    ADLS -->|Auto Loader| BR[Bronze<br/>raw + audit cols]
    BR -->|dedup, DQ, MERGE, SCD2| SI[Silver<br/>clean, conformed]
    SI -->|star schema| GO[Gold<br/>facts + dimensions]
    GO --> DB[AI/BI Dashboard]
    BR -.bad rows.-> Q[ops.quarantine_*]
    BR & SI & GO -.logs.-> OPS[ops: run_log, dq_results,<br/>reconciliation, file_ingestion_log]
    JOB[Lakeflow Job] -.orchestrates.-> BR & SI & GO
```

---

## 3. ADLS layout (daily arrival)

```
landing/autopulse/
├── dms/dealers/load_date=2026-01-01/dealers_20260101_060000.csv
├── dms/customers/load_date=2026-01-01/customers_20260101_060000.csv
├── dms/sales_orders/load_date=2026-01-01/sales_orders_20260101_HH0000.csv   (24 files/day)
├── mes/vehicles/load_date=2026-01-01/vehicles_20260101_020000.parquet
├── warranty/warranty_claims/load_date=2026-01-01/warranty_claims_20260101_230000.json
└── telematics/telematics_events/load_date=2026-01-01/telematics_20260101_HHmmss.json  (many small files)
```

Rules: one folder per day (`load_date=`), timestamp in file name, hyphens and underscores only (no colons).

### Scenario calendar (what the generator injects)

| Day | Event | Concept |
| --- | --- | --- |
| 1 | Initial full load | Historical vs incremental load |
| 2-4 | Normal increments | Auto Loader, MERGE |
| 5 | `vehicles` gets new column `ev_battery_kwh` | Schema evolution |
| 7 | Corrupt `warranty_claims` file | Quarantine, rescued data |
| 9 | Duplicate customers | MERGE duplicate-key error |
| 10 | 3 dealers change region | SCD Type 2 |
| 12 | Day-10 orders arrive late | Late data, window reprocessing |
| 14 | No `sales_orders` files | Freshness / missing-file alert |
| 15 | Same file delivered twice | Idempotency |
| 18 | One fleet sends 60% of telematics | Skew |
| 20 | Bad UPDATE on prices | Time travel, RESTORE |
| 21-30 | Normal days | OPTIMIZE, VACUUM, monitoring, cost |
| Big day | ~10M telematics events | Performance and RCA |

---

## 4. Repository structure

```
autopulse-databricks/
├── README.md                         <- this master checklist
├── docs/
│   ├── concept_cheatsheet.md         <- concept | problem | one-line fix (revision page)
│   ├── data_contracts.md             <- columns, keys, frequency, DQ rules per source
│   ├── architecture.md               <- diagrams + design decision log
│   └── star_schema.md                <- ER diagram + grain/keys per table
├── config/
│   ├── env_dev.json                  <- catalog, paths, compute per environment
│   └── pipeline_config.json          <- one entry per entity: source, format, load type, keys
├── pipeline/                         <- TRACK A: the production pipeline
│   ├── 00_setup/ ... 12_failure_scenarios/   (each: README.md + notebooks)
├── labs/                             <- TRACK B: one folder per concept
│   ├── 01_optimize/ ... 30_task_values_repair/   (each: README.md + lab notebook)
│   └── rca_cases/                    <- 10 planted slow-query cases + answers
└── tests/                            <- pytest unit tests (module 11)
```

---

## 5. Unity Catalog objects

| Schema | Objects |
| --- | --- |
| `autopulse_dev.raw` | Reserved for raw views; files are read directly from `abfss://landing@carsynstorageaccount.dfs.core.windows.net/autopulse/` |
| `autopulse_dev.bronze` | `vehicles`, `dealers`, `customers`, `sales_orders`, `warranty_claims`, `telematics_events` |
| `autopulse_dev.silver` | Cleaned versions + `dealers_scd2`, `customers_scd2` |
| `autopulse_dev.gold` | `dim_date`, `dim_vehicle`, `dim_dealer`, `dim_customer`, `dim_fault_code`, `fact_sales`, `fact_warranty_claim`, `fact_telematics_daily`, `fact_order_fulfillment` |
| `autopulse_dev.ops` | See below |

### Ops (framework) tables

| Table | Purpose |
| --- | --- |
| `pipeline_config` | What to load and how (format, load type, merge keys, DQ rules) |
| `pipeline_run_log` | run_id, job, task, entity, load_date, status, rows read/written, duration, error |
| `file_ingestion_log` | Every file processed, load_date, row count, status |
| `dq_results` | Rule, entity, failed count, run_id |
| `quarantine_<entity>` | Rejected rows + reason |
| `reconciliation` | Row counts per layer per load_date |
| `watermark_control` | Last processed version / timestamp per entity |
| `lab_metrics` | Before/after measurements from labs |
| `rca_log` | Symptom, evidence, root cause, fix, metric before/after |

---

## 6. README template (every folder uses this)

```
# <Folder name>
1. Concept            - one line
2. Problem it solves  - the production symptom
3. Fix in one line
4. Why it happens     - internals (files, Delta log, shuffle, planner)
5. Reproduce          - steps on AutoPulse data
6. Measure            - before/after: files, bytes scanned, duration, task times
7. Production checklist - when to use / not use, defaults
8. Common mistakes
9. Interview questions - 3 Q&A
10. My notes          - your own 3-line explanation
```

---

## 7. TRACK A: Pipeline modules (master checklist)

### 00_setup
Files: `README.md`, `00_create_catalog_schemas`, `01_storage_access_check`, `02_create_ops_tables`, `03_config_loader`
- [ ] Create catalog `autopulse_dev` and schemas `raw`, `bronze`, `silver`, `gold`, `ops`
- [ ] Verify direct `abfss://` access to `landing/autopulse/` (no new external volume: the CareSync volume already covers the whole `landing` container, and UC forbids overlapping paths)
- [ ] Create managed volume `ops.checkpoints` for checkpoints and Auto Loader schemas
- [ ] Create all `ops` tables
- [ ] Write `config/env_dev.json` and `config/pipeline_config.json`
- [ ] Explain: managed vs external table, storage credential -> external location -> volume
- **Done when:** every notebook reads catalog and paths from config, nothing hardcoded.

### 01_data_generator
Files: `README.md`, `generate_day` (parameter `load_date`), `generate_big_day`, `inject_scenarios`
- [ ] Write `docs/data_contracts.md` for all 6 entities
- [ ] Generate day 1 and inspect every file before building the pipeline
- [ ] Understand each scenario day in the calendar
- **Done when:** you can explain each entity's keys, grain and arrival pattern from memory.

### 02_bronze_ingestion
Files: `README.md`, `bronze_autoloader` (generic, config-driven), `bronze_quarantine`
- [ ] Auto Loader for CSV, JSON, Parquet with `availableNow`
- [ ] Audit columns: `load_date`, `source_file`, `ingest_ts`, `run_id`
- [ ] Schema evolution (day 5) and `_rescued_data`
- [ ] Corrupt file to quarantine (day 7)
- [ ] Log every file in `ops.file_ingestion_log`
- [ ] Same file twice (day 15) creates no duplicates
- **Done when:** day N run only reads day N files and a rerun changes nothing.

### 03_silver_transform
Files: `README.md`, `silver_generic_merge`, `silver_scd2`, `dq_framework`
- [ ] Dedup with `row_number()` before MERGE (day 9)
- [ ] SCD1 MERGE for vehicles, sales_orders, claims
- [ ] SCD2 for dealers and customers (day 10)
- [ ] DQ rules from config -> `ops.dq_results`
- [ ] Enable Change Data Feed, read changes with `table_changes`
- [ ] Late data window reprocessing (day 12)
- **Done when:** reconciliation shows bronze vs silver differences explained by dedup + DQ only.

### 04_streaming_telematics
Files: `README.md`, `telematics_stream`, `telematics_windowed_agg`
- [ ] Structured Streaming from the telematics folder
- [ ] Watermark + windowed aggregation
- [ ] Kill and restart a stream, confirm checkpoint recovery
- [ ] Compare `availableNow` vs `processingTime` triggers
- **Done when:** you can explain checkpoint, watermark and exactly-once.

### 05_gold_modeling
Files: `README.md`, `dim_date`, `dim_vehicle`, `dim_dealer`, `dim_customer`, `dim_fault_code`, `fact_sales`, `fact_warranty_claim`, `fact_telematics_daily`, `fact_order_fulfillment`
- [ ] Write `docs/star_schema.md` (grain, keys, update strategy per table)
- [ ] Surrogate keys (identity) + unknown member `-1`
- [ ] Point-in-time join to SCD2 dimensions
- [ ] Transaction, periodic snapshot, accumulating snapshot facts
- [ ] Liquid clustering on fact keys, PK/FK constraints with `RELY`
- [ ] Build AI/BI dashboard on gold
- **Done when:** you can draw the star schema and explain grain + measure types without notes.

### 06_declarative_pipeline
Files: `README.md`, pipeline source files (bronze ST, silver AUTO CDC, gold MV)
- [ ] Rebuild bronze -> silver -> gold in Lakeflow Spark Declarative Pipelines
- [ ] Expectations (warn / drop / fail)
- [ ] `AUTO CDC ... STORED AS SCD TYPE 2`
- [ ] Compare code size and operations vs hand-written Track A
- **Done when:** you can answer "when SDP vs notebooks + Jobs?"

### 07_orchestration
Files: `README.md`, `job_definition.json` (later in bundle), `run_logger`
- [ ] Lakeflow Job: generator -> bronze (For each entity) -> silver -> gold
- [ ] Task values between tasks
- [ ] Retries, timeout, failure notifications
- [ ] File-arrival trigger
- [ ] Repair a failed run
- **Done when:** one daily job runs the whole pipeline and logs every task.

### 08_governance
Files: `README.md`, `grants`, `column_masks`, `row_filters`, `tags_lineage`
- [ ] Group-based grants (engineers, analysts)
- [ ] Column masks on customer email/phone
- [ ] Row filter by region for dealers
- [ ] Tags + lineage in Catalog Explorer
- **Done when:** an analyst sees masked PII and only their region.

### 09_observability
Files: `README.md`, `reconciliation`, `freshness_checks`, `alerts`, `cost_tracking`
- [ ] Row-count reconciliation per layer per day
- [ ] Freshness check catches day 14 missing files
- [ ] SQL alerts on DQ failures and freshness
- [ ] Cost per job from `system.billing.usage`
- **Done when:** you can answer "did day N load fully?" with one query.

### 10_performance_rca
Files: `README.md`, `ui_tour`, `rca_method`, links to `labs/rca_cases/`
- [ ] Tour: Query History, Query Profile, Spark UI (Jobs, Stages, SQL, Executors), job run timeline, driver logs
- [ ] Learn the 6-step RCA method: detect -> locate -> diagnose -> fix -> verify -> document
- [ ] Generate the big day
- [ ] Complete all 10 RCA cases (section 8.2)
- **Done when:** you can find the root cause of a slow query from the UI alone.

### 11_cicd
Files: `README.md`, `databricks.yml`, `resources/*.yml`, `tests/`
- [ ] Git branching: feature branch -> PR -> main
- [ ] Declarative Automation Bundle with `dev` and `prod` targets
- [ ] pytest unit tests for transformations
- [ ] Secrets in a secret scope, never in code
- **Done when:** `databricks bundle deploy -t prod` deploys the job to prod catalog.

### 12_failure_scenarios
Files: `README.md`, one notebook per scenario
- [ ] Corrupt file arrives
- [ ] Schema changes unexpectedly
- [ ] Late data
- [ ] Two jobs write the same table (`DELTA_METADATA_CHANGED` / concurrent append)
- [ ] Bad UPDATE -> RESTORE
- [ ] Job fails halfway -> repair run without duplicates
- **Done when:** each scenario has a written runbook in its README.

---

## 8. TRACK B: Concept labs (master checklist)

### 8.1 Core concepts (01-16)

| Done | # | Folder | Concept | Problem it solves | Fix in one line |
| --- | --- | --- | --- | --- | --- |
| [ ] | 01 | `labs/01_optimize` | OPTIMIZE | Too many small files | `OPTIMIZE t` compacts small files |
| [ ] | 02 | `labs/02_zorder` | ZORDER | Too many files scanned | `OPTIMIZE t ZORDER BY (col)` co-locates values |
| [ ] | 03 | `labs/03_vacuum` | VACUUM | Old files waste storage | `VACUUM t RETAIN 168 HOURS` |
| [ ] | 04 | `labs/04_skew` | Skew | One task does most of the work | AQE skew join, salting, broadcast |
| [ ] | 05 | `labs/05_lazy_evaluation` | Lazy evaluation | Wasted work, no global optimisation | Plan first, run on action |
| [ ] | 06 | `labs/06_partitioning` | Partitioning | Too much data read | Partition on low-cardinality filter column |
| [ ] | 07 | `labs/07_caching` | Caching | Same data recomputed | `df.cache()` then an action |
| [ ] | 08 | `labs/08_broadcast_join` | Broadcast join | Shuffle during a join | `F.broadcast(small)` |
| [ ] | 09 | `labs/09_shuffle` | Shuffle | Data moves between workers | Filter early, broadcast, AQE |
| [ ] | 10 | `labs/10_aqe` | AQE | Bad plan chosen up front | Re-plan at runtime from real statistics |
| [ ] | 11 | `labs/11_auto_loader` | Auto Loader | Finding new files efficiently | `cloudFiles` source + checkpoint |
| [ ] | 12 | `labs/12_checkpointing` | Checkpointing | Recover long jobs | Streaming checkpoint; `df.checkpoint()` for lineage |
| [ ] | 13 | `labs/13_delta_log` | Delta log | Track every change | `_delta_log` JSON commits + Parquet checkpoints |
| [ ] | 14 | `labs/14_time_travel` | Time travel | Read or undo history | `VERSION AS OF`, `RESTORE` |
| [ ] | 15 | `labs/15_merge_into` | MERGE INTO | Upserts at scale | One atomic MERGE |
| [ ] | 16 | `labs/16_medallion` | Medallion | Messy pipeline layers | Bronze, Silver, Gold |

### 8.1b Extended concepts (17-30)

| Done | # | Folder | Concept | Problem it solves | Fix in one line |
| --- | --- | --- | --- | --- | --- |
| [ ] | 17 | `labs/17_liquid_clustering` | Liquid clustering | Fixed partitions / Z-order rewrites | `CLUSTER BY (col)`, change keys anytime |
| [ ] | 18 | `labs/18_schema_evolution` | Schema evolution | Source adds columns, write fails | `mergeSchema` / `addNewColumns` |
| [ ] | 19 | `labs/19_scd2` | SCD Type 2 | History lost on update | Close old row, insert new version |
| [ ] | 20 | `labs/20_change_data_feed` | Change Data Feed | Reprocessing whole tables | `table_changes(t, version)` |
| [ ] | 21 | `labs/21_idempotency` | Idempotency | Reruns duplicate data | MERGE on keys / `replaceWhere` |
| [ ] | 22 | `labs/22_data_quality_quarantine` | DQ + quarantine | Bad rows break pipeline | Split good/bad, log to `dq_results` |
| [ ] | 23 | `labs/23_watermark` | Watermark | Unbounded streaming state | `withWatermark(col, "10 minutes")` |
| [ ] | 24 | `labs/24_deletion_vectors` | Deletion vectors | Slow DELETE/UPDATE/MERGE | Mark rows deleted, no file rewrite |
| [ ] | 25 | `labs/25_concurrency_conflicts` | Concurrent writes | Two writers fail | Serialize, partition filter, row-level concurrency |
| [ ] | 26 | `labs/26_spill_memory` | Spill | Stage writes to disk, slow | More partitions, fix skew, bigger nodes |
| [ ] | 27 | `labs/27_repartition_coalesce` | repartition vs coalesce | Uneven or too many files | `repartition` = shuffle, `coalesce` = merge only |
| [ ] | 28 | `labs/28_predictive_optimization` | Predictive optimization | Forgetting OPTIMIZE/VACUUM | UC runs them automatically |
| [ ] | 29 | `labs/29_masks_row_filters` | Column masks / row filters | PII exposure | Mask function + row filter on table |
| [ ] | 30 | `labs/30_task_values_repair` | Task values + repair run | Passing results, rerunning failures | `taskValues.set/get`, Repair run |

### 8.2 RCA cases (`labs/rca_cases/`)

Each case: `case_NN_problem` (run it, find the cause in the UI) + `case_NN_answer` + one row in `ops.rca_log`.

| Done | Case | Symptom | Where to look | Hidden root cause | Fix |
| --- | --- | --- | --- | --- | --- |
| [ ] | 01 | Simple filter slow | Query Profile: files read | Small files | OPTIMIZE / auto compaction |
| [ ] | 02 | Filter on `vin` reads everything | Files pruned = 0 | No data skipping | Liquid clustering / ZORDER |
| [ ] | 03 | One task 20x slower | Stage task max vs median | Fleet skew | AQE skew join, salting |
| [ ] | 04 | Join shuffles a lot | Plan: sort-merge join | Small side not broadcast | `broadcast()` |
| [ ] | 05 | Rows explode after join | Rows out >> rows in | Duplicate dimension keys | Dedup dimension, check grain |
| [ ] | 06 | Filter slow after clustering | Pruning lost | Function on filter column | Range filter on raw column |
| [ ] | 07 | Stage spills | Executors tab: spill | Too few shuffle partitions | AQE / more partitions |
| [ ] | 08 | Python transform slow | Plan: Python UDF | Row-by-row UDF | Built-in functions |
| [ ] | 09 | Driver OOM | Driver logs | `collect()` / `toPandas()` | Keep it distributed |
| [ ] | 10 | Dashboard query slow | Warehouse Query Profile | Querying silver, `SELECT *` | Pre-aggregated fact, select columns |

---

## 9. Learning roadmap (phases)

| Phase | Modules | Goal | Done |
| --- | --- | --- | --- |
| 1. Understand before building | 00, 01 | Environment, config, data contracts, day 1 data | [ ] |
| 2. Thin vertical slice | 02, 03, 05 for `sales_orders` only | Raw -> dashboard for one entity | [ ] |
| 3. Widen with config | 02, 03, 05 all entities | Metadata-driven, SCD2, DQ, full star schema | [ ] |
| 4. Streaming + declarative | 04, 06 | Telematics stream, SDP comparison | [ ] |
| 5. Performance + RCA | 10 + labs 01-10, 26-27 + RCA cases | Find and fix slow queries from the UI | [ ] |
| 6. Production-ready | 07, 08, 09, 11 | Jobs, governance, monitoring, CI/CD | [ ] |
| 7. Harden | 12 + remaining labs | Failure runbooks | [ ] |

Concept labs are done **alongside** the module that first uses them (for example `labs/11_auto_loader` with `02_bronze_ingestion`, `labs/19_scd2` with `03_silver_transform`).

---

## 10. Interview readiness checklist

- [ ] 2-minute AutoPulse project pitch (architecture, scale, your decisions)
- [ ] Explain medallion + why each layer exists
- [ ] Draw the star schema and explain grain, surrogate keys, SCD2 point-in-time join
- [ ] Explain Auto Loader, checkpoint, schema evolution, idempotency
- [ ] Walk through one real RCA from `ops.rca_log` (symptom -> evidence -> cause -> fix -> result)
- [ ] Explain OPTIMIZE vs VACUUM vs ZORDER vs liquid clustering
- [ ] Explain skew, shuffle, broadcast, AQE with numbers from your labs
- [ ] Explain Unity Catalog security: grants, masks, row filters, external locations
- [ ] Explain the Lakeflow Job design, retries, repair run, alerts
- [ ] Explain CI/CD with Declarative Automation Bundles (dev -> prod)
- [ ] Answer "what would you do differently in production?" (separate container per project, service principals, multi-node clusters, predictive optimization)

---

## 11. Progress log

| Date | Folder | What I did | What I learned | Commit |
| --- | --- | --- | --- | --- |
| | | | | |
