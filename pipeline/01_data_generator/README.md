# 01_data_generator: simulated source systems

## 1. Concept
A seeded generator that behaves like 4 source systems (DMS, MES, warranty, telematics) dropping files into ADLS, one simulated day at a time.

## 2. Problem it solves
You cannot practise ingestion, SCD2, late data or performance tuning on a static CSV. Real pipelines face files arriving hourly, full snapshots, change sets and messy data.

## 3. Fix in one line
Generate realistic, reproducible daily file drops that follow `docs/data_contracts.md`.

## 4. How it works
- **Deterministic**: every record comes from `random.Random(seed + id)`, and telematics uses `rand(seed)` on a fixed `spark.range`. Rerunning a day gives the same data, so bugs can be reproduced.
- **Stateless days**: day N is computed from formulas (cumulative sales, customer counts), not from files of earlier days, so any day can be (re)generated alone.
- **Named files**: Spark always writes `part-0000...` files. The writer writes to `_staging/` partitioned by `_file_key` (one part file per key), then `dbutils.fs.mv` renames each to `<entity>_YYYYMMDD_HHmmss.<ext>`.
- **Idempotent**: an existing `load_date` folder is skipped unless `overwrite = true`.
- **Explicit schemas**: no inference; the column lists are the contract.

## 5. Reproduce
1. Open `01_generate_day`, set widget `day_number` (1-30).
2. Run all cells. The last cell reads the files back and asserts the checks.

## 6. Measure (day 1, 2026-01-01)
| Entity | Files | Rows | Size |
| --- | --- | --- | --- |
| dealers | 1 | 200 | 0.02 MB |
| customers | 1 | 20,000 | 2.37 MB |
| vehicles | 1 | 13,000 | 0.35 MB |
| sales_orders | 24 | 926 lines (565 orders) | 0.15 MB |
| warranty_claims | 1 | 198 | 0.07 MB |
| telematics_events | 12 | 120,000 | 37.31 MB |
| **Total** | **40** | | **40.27 MB** (about 1.2 GB for 30 days) |

Verified: read-back row counts match, columns match the contract, 0 duplicate keys, all VINs 17 characters, file names match the pattern.

## 7. Production checklist
- [ ] Source files land in a date-partitioned folder with a timestamp in the name.
- [ ] Contract (columns, types, keys) is written down and versioned in Git.
- [ ] Producers never overwrite a delivered file; corrections arrive as new files.
- [ ] Staging/temporary folders start with `_` so readers ignore them.

## 8. Common mistakes
- Using `coalesce(1)` and leaving `part-*.csv` names; downstream file logs become meaningless.
- Unseeded random data: a failure seen once can never be reproduced.
- Colons in file names (`10:00:00`) which break globbing and Hadoop paths (seen in CareSync).
- Letting Spark infer schemas on source files, so types change between days.

## 9. Interview questions
**Q1. How do you test a pipeline when production data is not available?**
Build a seeded synthetic generator that follows the data contract, including volume patterns and planned bad data (drift, duplicates, late files), so every edge case is reproducible.

**Q2. Why does Spark write part files and how do you control file names?**
Each task writes its own file in parallel, so names are `part-<task>-<uuid>`. To get a specific name, write one partition to a staging path and rename with `dbutils.fs.mv`, only for small source-like files, never for lake tables.

**Q3. Full snapshot vs change data: how does it change the load?**
Snapshots (vehicles) need MERGE or a full compare, and deletes are detected by absence. Change sets (dealers, customers) are applied incrementally using a sequence column such as `updated_at`.

## 10. My notes
_Write your own 3-line explanation here._
