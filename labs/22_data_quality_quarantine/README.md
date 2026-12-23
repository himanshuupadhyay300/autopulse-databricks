# Lab 22: Data quality rules and quarantine

Notebook: `lab_22_data_quality_quarantine` | Compute: serverless or carsync_cluster | Time: ~1 min | Week 5

## 1. Concept
* Define rules once (name -> SQL condition a good row satisfies), evaluate per row, keep the names of the failed rules.
* Good rows go to silver, bad rows to a quarantine table with `failed_rules`, `batch_id`, `quarantined_at`. Nothing is lost, everything is countable.
* A threshold gate decides: small % bad -> load + alert; above threshold -> fail the task so gold is not built from a broken day.
* Table `CHECK` / `NOT NULL` constraints stay as a last safety net (they are all-or-nothing).
* SDP: `expect` (warn), `expect_or_drop`, `expect_or_fail`, `expect_all_*(RULES)`; counts in the event log.

## 2. Problem it solves / production symptoms
* Row counts silver < bronze and nobody can say why (silent filter).
* One bad row fails the whole daily load (constraint) - 99% good data delayed.
* Downstream KPIs drift because garbage (speed 350 km/h, future timestamps) got in.

## 3. Fix in one line
Split each batch into valid and quarantine using named rules, and gate the job on the bad-row percentage.

## 4. Why it happens (internals) - my run
* Batch: 50,000 events + 150 re-sent = 50,150; injected 300 null vin, 200 speed 350, 100 future ts, 150 duplicates.
* Silent filter: 49,400 loaded, 750 gone without a trace.
* CHECK constraint (`speed_kmph BETWEEN 0 AND 250`, `vin NOT NULL`): `DELTA_VIOLATE_CONSTRAINT_WITH_VALUES`, **0 rows** loaded - Delta validates during the write and aborts the commit.
* Split: 49,400 valid + 750 quarantined = 50,150; per rule exactly 300 / 200 / 100 / 150. Valid rows passed the constraint.
* Gate (max 2%): this batch 1.5% PASS; a 6% day FAIL.
* NULL rule results are treated as failed (`coalesce(cond, false)`) - otherwise a row with NULL speed is dropped by `filter(cond)` AND missed by `filter(~cond)`, so it lands nowhere.

## 5. Reproduce
Cells 2-5 in order (cell 2 rebuilds the batch, cell 4 recreates the target).

## 6. Measure (serverless, 23 Dec 2026)
| Metric | Before | After |
| --- | --- | --- |
| good rows loaded: CHECK constraint on raw batch vs split | 0 | 49,400 |
| bad rows traceable: silent filter vs quarantine | 0 | 750 |

## 7. Production checklist
* Rules in one config (YAML / table), versioned, reused by batch, streaming and SDP.
* Quarantine table per source with `failed_rules`, raw payload, batch id; retention + a replay path after fixing upstream.
* DQ metrics per rule per batch into an ops table; alert on % change, not only on > 0.
* Gate threshold per table (critical tables 0%, telemetry 1-2%).
* Keep constraints for invariants that must never break (keys NOT NULL).

## 8. Common mistakes
* `filter(cond)` drops NULL results silently and also the rows you wanted to investigate.
* Evaluating rules twice (once for valid, once for quarantine) with different code -> rows counted in both or neither.
* Treating duplicates as "bad" and deleting the first copy too.
* Failing the whole job on 1 bad row, or never failing at all.

## 9. Interview questions
1. **How do you handle bad records in a pipeline?** Named rules, split to quarantine, metrics, threshold gate.
2. **Expectations in SDP?** expect / expect_or_drop / expect_or_fail; metrics in the event log.
3. **CHECK constraint vs expectation?** Constraint rejects the whole write; expectation is per row with a chosen action.
4. **How do you prove nothing was lost?** valid + quarantine = input per batch (reconciliation, lab 16).
5. **What do you do with quarantined rows?** Alert, fix upstream or rule, replay through the same pipeline idempotently.

## 10. My notes
* My prediction:
* Rows per rule:
* My 3-line interview answer:
