# 00_setup: Environment, Unity Catalog and Config

## 1. Concept
Before any pipeline runs, a production project needs a **governed home** for its data (catalog, schemas, storage access, checkpoint storage, log tables) and a **config** so no notebook hardcodes names or paths.

## 2. Problem it solves
- Hardcoded paths and table names break when moving dev -> prod.
- Data written to random locations with no access control or lineage.
- No place to record what ran, what failed and what was loaded.

## 3. Fix in one line
One catalog per environment + schemas per layer + governed storage access + `ops` log tables + config files read by every notebook.

## 4. Why it happens / how it works

### Unity Catalog object hierarchy
```
Metastore
└── Catalog            autopulse_dev            (one per environment)
    ├── Schema         raw / bronze / silver / gold / ops
    │   ├── Table      managed or external
    │   ├── View
    │   └── Volume     managed or external (files, not tables)
    └── ...
```

### How Databricks gets access to ADLS (the security chain)
```
Azure Access Connector (managed identity)  --has role--> Storage Blob Data Contributor on carsynstorageaccount
        |
Storage credential   adls-connection       (UC object wrapping the managed identity)
        |
External location    adls-location          abfss://landing@carsynstorageaccount.dfs.core.windows.net/
        |
Grants: READ FILES / WRITE FILES / CREATE EXTERNAL VOLUME / CREATE EXTERNAL TABLE
        |
Users and jobs read abfss:// paths (or volumes) - no keys in code
```

### Managed vs external
| | Managed table/volume | External table/volume |
| --- | --- | --- |
| Where data lives | UC-managed storage (catalog/metastore root) | A path you choose under an external location |
| DROP | Deletes metadata and data (data recoverable for 7 days with UNDROP for tables) | Deletes metadata only, files stay |
| Optimizations | Predictive optimization, automatic features | Fewer automatic features |
| Use for | Bronze/silver/gold tables (recommended default) | Raw landing files owned by another system |

### AutoPulse design decision: why there is no external volume
The CareSync external volume `adb_caresync.landing.landing_volume` is registered on the **whole** `landing` container. Unity Catalog does not allow two external volumes/tables with **overlapping paths**, so a new volume on `landing/autopulse/` would fail. AutoPulse therefore reads ADLS **directly** with `abfss://` paths through the external location `adls-location` (still governed by UC grants). Production fix: give each project its **own container** (for example `autopulse`) with its own external location and volume.

## 5. What this module creates
| Object | Type | Purpose |
| --- | --- | --- |
| `autopulse_dev` | Catalog | Dev environment |
| `raw`, `bronze`, `silver`, `gold`, `ops` | Schemas | One per layer + framework |
| `ops.checkpoints` | Managed volume | Auto Loader / streaming checkpoints and schema locations |
| `ops.pipeline_config` | Table | Config loaded from `config/pipeline_config.json` |
| `ops.pipeline_run_log` | Table | One row per task run |
| `ops.file_ingestion_log` | Table | Every file ingested |
| `ops.dq_results` | Table | DQ rule results per run |
| `ops.reconciliation` | Table | Row counts per layer per load_date |
| `ops.watermark_control` | Table | Last processed version/timestamp per entity |
| `ops.lab_metrics` | Table | Before/after numbers from labs |
| `ops.rca_log` | Table | Root cause analysis records |

Quarantine tables (`bronze.quarantine_<entity>`) are created by `02_bronze_ingestion` when first needed.

## 6. Notebooks (run in order)
| Notebook | What it does |
| --- | --- |
| `00_create_catalog_schemas` | Catalog, schemas, comments |
| `01_storage_access_check` | Verifies the external location: list and write a test file under `landing/autopulse/` |
| `02_create_ops_tables` | Creates the `ops` tables and checkpoints volume |
| `03_config_loader` | Reusable functions: load `env_dev.json` and `pipeline_config.json`, write config to `ops.pipeline_config` |

## 7. Measure / verify
- `SHOW SCHEMAS IN autopulse_dev` returns 5 schemas (+ `information_schema`, `default`).
- `SHOW TABLES IN autopulse_dev.ops` returns 8 tables.
- Test file written and read back under `landing/autopulse/_access_check/`.
- `ops.pipeline_config` has 6 rows (one per entity).

## 8. Production checklist
- [ ] One catalog per environment (`autopulse_dev`, `autopulse_prod`), same schema names.
- [ ] No storage keys or SAS tokens in code; access only through storage credential + external location.
- [ ] Grants to **groups**, not individual users.
- [ ] Jobs run as a **service principal** in prod.
- [ ] Config in Git; environment differences only in `env_<env>.json` / bundle targets.
- [ ] Log tables exist before the first pipeline run.

## 9. Common mistakes
- Creating everything in `hive_metastore` or `main.default`.
- Hardcoding `abfss://...` or table names in every notebook.
- Registering an external volume on a container root, then being unable to add others (exactly what happened with CareSync).
- Mixing checkpoints with data folders (deleting data deletes checkpoints).
- Granting `ALL PRIVILEGES` to everyone in dev and copying that to prod.

## 10. Interview questions
**Q1. Walk me through how Databricks accesses ADLS securely in your project.**
An Azure Access Connector (managed identity) has Storage Blob Data Contributor on the storage account. In Unity Catalog it is wrapped as a storage credential, and an external location maps a path to that credential. Users and jobs get READ/WRITE FILES on the external location, so no keys live in code and every access is audited.

**Q2. Managed or external tables for your medallion layers, and why?**
Managed for bronze/silver/gold: UC controls the lifecycle, predictive optimization runs OPTIMIZE/VACUUM automatically, and DROP is recoverable with UNDROP. External only for raw files owned by a source system.

**Q3. How do you keep dev and prod separate?**
Separate catalogs per environment with identical schema/table names, config per environment, Declarative Automation Bundle targets for deployment, and prod jobs running as a service principal with group-based grants.

## 11. My notes
_Write your own 3-line explanation here after running the notebooks._
