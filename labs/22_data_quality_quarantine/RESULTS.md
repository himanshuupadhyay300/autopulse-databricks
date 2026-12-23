# Lab 22 Data quality quarantine: results

Run: 23 Dec 2026, serverless, notebook `lab_22_data_quality_quarantine` top to bottom: 6 checks PASS. Explanation: [README.md](README.md). Data files: [OUTPUTS.md](OUTPUTS.md).

## What the results prove
| Approach | Good rows loaded | Bad rows traceable |
| --- | --- | --- |
| silent filter | 49,400 | 0 (750 lost) |
| CHECK constraint on raw batch | 0 (`DELTA_VIOLATE_CONSTRAINT_WITH_VALUES`) | n/a |
| split + quarantine | 49,400 | 750, reasons 300 / 200 / 100 / 150 = injected |

## Exact cell outputs
```
===== 2. Setup
batch: 50,150 rows | injected: 300 null vin, 200 speed 350, 100 future ts, 150 duplicates = 750 bad

===== 3. Break 1: silent filter
silent filter loads 49,400 rows; 750 rows are gone with no record of which or why

===== 4. Break 2: CHECK constraint, all or nothing
append of the raw batch: DELTA_VIOLATE_CONSTRAINT_WITH_VALUES -> target has 0 rows (49,400 good rows not loaded either)

===== 5. Fix: split valid / quarantine, metrics, gate
valid 49,400 + quarantine 750 = 50,150 (batch 50,150)
failed rows per rule: {'duplicate_event_id': 150, 'speed_in_range': 200, 'ts_not_future': 100, 'vin_not_null': 300}
gate (max 2.0%): this batch ('PASS', 1.5) | bad day ('FAIL', 6.0) -> raise in the job so the task fails

===== 6. Check and log
PASS: batch has 50,150 rows (50,000 + 150 re-sent)
PASS: problem 1 reproduced: silent filter loads 49,400 and loses 750 rows without a trace
PASS: problem 2 reproduced: CHECK constraint rejects the whole batch (DELTA_VIOLATE_CONSTRAINT_WITH_VALUES), 0 rows loaded
PASS: split: 49,400 valid + 750 quarantined = 50,150, nothing lost
PASS: quarantine reasons match the injected defects exactly
PASS: gate: 1.5% passes, 6% fails
logged 22_data_quality_quarantine | 750 bad rows in 50,150 | good_rows_loaded: 0 -> 49400 rows
logged 22_data_quality_quarantine | 750 bad rows in 50,150 | bad_rows_traceable: 0 -> 750 rows
```

## Notes
* Window-without-partition UserWarning: from numbering 50,000 rows in setup; harmless at this size.
* The base 50,000 events were checked clean before injecting defects (0 null vin, speed 0-140, no future ts, 50,000 distinct event_id).
* Related: [Lab 16 medallion](../16_medallion/README.md), `pipeline/03_silver_transform/silver_common` (AutoPulse quarantine).

## Revision notes
* 
