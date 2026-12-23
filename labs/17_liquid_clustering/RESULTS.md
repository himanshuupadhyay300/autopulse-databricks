# Lab 17 Liquid clustering: results

Run: 23 Dec 2026, serverless, notebook `lab_17_liquid_clustering` top to bottom: 6 checks PASS. Explanation: [README.md](README.md). Data files: [OUTPUTS.md](OUTPUTS.md).

## What the results prove
| Result | Proves |
| --- | --- |
| plain 27 of 32 vs clustered 1 of 16 files | clustering makes per-file VIN ranges narrow, so stats skip files |
| `late-stage clustering triggered` on the WRITE | Databricks clustered while writing, no OPTIMIZE needed |
| liquid OPTIMIZE rewrote 0, ZORDER rewrote 32 | liquid maintenance is incremental, ZORDER is a full rewrite |
| ALTER CLUSTER BY: 17 files before and after | changing keys is metadata only |
| date query 16 -> 5 -> 3 files | OPTIMIZE / OPTIMIZE FULL apply the new key |
| ZORDER / PARTITIONED BY errors | liquid replaces both |

## Exact cell outputs

### 2. Build
```
plain: 32 files | clustered: 16 files
clustering columns: ['vin']
```
| version | operation | clusteringOnWriteStatus | numFiles |
| --- | --- | --- | --- |
| 0 | CREATE TABLE AS SELECT | Reason for skipping: No data to ingest | 0 |
| 1 | WRITE | late-stage clustering triggered | 16 |

### 3. Measure
```
WHERE vin = '1APEE19C000000001': plain 27 of 32 files | clustered 1 of 16 files
```
| min_vin | max_vin | rows |
| --- | --- | --- |
| 1APEE19C000000001 | 1APEE21P000008753 | 40875 |
| 1APEE21P000008944 | 1APEE23S000003333 | 35229 |
| 1APEE23S000003360 | 1APEE26S000011960 | 44879 |
| 1APEE26S000011961 | 1APME21C000001674 | 30943 |
| 1APME21C000001820 | 1APME23P000004619 | 37469 |
| 1APME23P000004758 | 1APME25S000009882 | 39463 |
| 1APME26C000010008 | 1APSG20S000003958 | 38791 |
| 1APSG20S000003991 | 1APSG22S000007507 | 32102 |

### 4. New data
```
after appending 20,000 random rows: plain 40 files, clustered 17 files
lookup after append: plain 22 files | clustered 2 files
OPTIMIZE clustered     : removed 0 files, added 0
OPTIMIZE ZORDER plain  : removed 32 files, added 13
lookup now: plain (z-ordered) 1 of 13 | clustered 2 of 17
```
Plain table history explains 40 -> 32: an automatic OPTIMIZE (version 3) merged 16 small files into 8 before the ZORDER (version 4: removed 32, added 13).

### 5. Change the clustering key
```
after ALTER CLUSTER BY (event_date): 17 files (unchanged), date query scans 16
OPTIMIZE after key change: removed 13, added 10 | date query scans 5 of 14
OPTIMIZE FULL: removed 3, added 2 | date query scans 3
clustering columns now: ['event_date']
```

### 6. Break it
```
ZORDER on a clustered table -> [DELTA_CLUSTERING_WITH_ZORDER_BY] OPTIMIZE command for Delta table with Liquid clustering cannot specify ZORDER BY. Please remove ZORDER BY (vin).
PARTITIONED BY + CLUSTER BY -> [SPECIFY_CLUSTER_BY_WITH_PARTITIONED_BY_IS_NOT_ALLOWED] Cannot specify both CLUSTER BY and PARTITIONED BY. SQLSTATE: 42908
```
(The first run printed an empty message for the second error because the text starts with a blank line; the notebook now prints the first non-empty line. The table `l17_bad` was not created.)

### 7. Check and log
```
PASS: problem reproduced: random layout scans 27 files for one VIN
PASS: clustered table scans 1 file(s) right after the write
PASS: ZORDER rewrote 32 files, liquid OPTIMIZE 0
PASS: ALTER CLUSTER BY is metadata only (17 files before and after)
PASS: after the key change + OPTIMIZE the date query scans 5 instead of 16 files
PASS: ZORDER and PARTITIONED BY are refused with liquid clustering
logged 17_liquid_clustering | vin point lookup | files_scanned: 27 -> 1 files
logged 17_liquid_clustering | maintenance after append | files_rewritten: 32 -> 0 files
logged 17_liquid_clustering | key change to event_date | files_scanned: 16 -> 5 files
```

## Findings while building the lab
* Serverless clustered on write (`late-stage clustering triggered`), so a separate OPTIMIZE was not needed for the first write; a prototype run gave the same 16 files / 1 file scanned.
* Automatic OPTIMIZE commits appear on the plain table too (also seen in lab 14).

## Related labs
* [Lab 02 ZORDER](../02_zorder/README.md) and [Lab 06 partitioning](../06_partitioning/README.md): the two older layouts liquid replaces.
* [Lab 01 OPTIMIZE](../01_optimize/README.md) and [Lab 28 predictive optimization](../28_predictive_optimization/README.md).

## Revision notes
* 
