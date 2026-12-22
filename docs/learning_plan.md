# AutoPulse Learning Plan (6 weeks, practical)

Goal: after 6 weeks you can **build, break, debug and explain** every part of AutoPulse in an interview, using numbers from your own runs.

Time: about 2 hours a day, 5 days a week. One lab or module per session.

---

## 1. The routine (every lab and every module)

| Step | What you do | Proof you did it |
| --- | --- | --- |
| 1. Predict | Read the README sections 1-4. Write in the notebook's **Predict** cell what you expect (files, seconds, plan shape). | Prediction written before running |
| 2. Run | Run the notebook top to bottom. Each lab ends with a **Check** cell that must print `PASS`. | `PASS` printed |
| 3. Observe | Open the evidence in the UI (README section 6 tells you exactly where): Spark UI stage, Query Profile node, `DESCRIBE HISTORY`. | Numbers copied into README section 10 |
| 4. Break | Do the **Break it** exercise: change one setting, predict, run, compare. | Before/after row in `autopulse_dev.ops.lab_metrics` |
| 5. Explain | Answer the 3 interview questions **out loud** without looking, then write your 3-line answer in README section 10. | `My notes` filled |

Rule: never move on with an empty **My notes** section. That section is what you revise before interviews.

---

## 2. Compute: which cluster for which lab

| Need | Use | Why |
| --- | --- | --- |
| Spark UI (stages, tasks, spill, executors) | `carsync_cluster` (classic, DBR 17.3) | Serverless has no Spark UI and blocks many `spark.conf` settings and `df.cache()` |
| Query Profile, Query History | Serverless Starter Warehouse (SQL) or serverless notebook | Query Profile is the main tool on serverless |
| Everything else | Either | Labs detect serverless and tell you if a step needs classic |

Every lab notebook prints `compute: serverless` or `compute: classic` in its setup cell.

---

## 3. Week by week

| Week | Theme | Do | Labs / modules | Done when |
| --- | --- | --- | --- | --- |
| 1 | Own the pipeline | Read `pipeline/00`-`05` READMEs. Rebuild `silver_merge` for `sales_orders` in a blank notebook without copying. Run days 6-8 through the job; fix what breaks. | pipeline 00-05, labs 16, 15, 11 | You can draw bronze -> silver -> gold and explain every audit column |
| 2 | Spark engine and performance | One lab per session on `carsync_cluster`. Read every result in the Spark UI. | labs 05, 09, 08, 10, 04, 26, 27, 07, 06 | You can point at skew, shuffle and spill in the Spark UI |
| 3 | Delta internals | Open `_delta_log` files, run `DESCRIBE HISTORY` after every step. | labs 13, 01, 02, 17, 03, 14, 24, 20, 28 | You can explain OPTIMIZE vs ZORDER vs liquid clustering vs VACUUM with your own numbers |
| 4 | Root cause analysis | 10 RCA cases: run the problem notebook, find the cause in the UI **before** opening the answer, log it. | `labs/rca_cases` 01-10, pipeline 10 | Each case solved in under 15 minutes, 10 rows in `ops.rca_log` |
| 5 | Production incidents | Failure scenarios and the labs behind them. Write a runbook for each. | pipeline 12, labs 21, 22, 25, 30, 18, 19 | You can repair a failed job run without duplicates |
| 6 | Production-ready + interview | Streaming, governance, CI/CD; mock interviews on your own work. | pipeline 04, 06-09, 11, labs 12, 23, 29 | 2-minute pitch + 30 questions answered from your own notes |

---

## 4. Daily session template (2 hours)

| Minutes | Activity |
| --- | --- |
| 0-15 | Read README sections 1-4, write the prediction |
| 15-60 | Run the notebook, observe the evidence in the UI |
| 60-90 | Break-it exercise, record the numbers |
| 90-110 | Interview questions out loud, fill `My notes` |
| 110-120 | Commit: `git commit -m "lab(<NN>): <one thing learned>"` |

---

## 5. Milestones (self test, no notes)

| End of week | You can |
| --- | --- |
| 1 | Explain Auto Loader, checkpoint, MERGE, SCD2 and the star schema of AutoPulse |
| 2 | Explain why a stage is slow from task metrics (max vs median duration, shuffle read, spill) |
| 3 | Explain what is inside `_delta_log` and what OPTIMIZE, VACUUM and RESTORE change there |
| 4 | Find the root cause of a slow query from Query Profile alone |
| 5 | Run, break, repair and document a failed daily job |
| 6 | Give the 2-minute project pitch and defend every design choice |

---

## 6. Where results go

| Table | What you write there |
| --- | --- |
| `autopulse_dev.ops.lab_metrics` | Every before/after measurement (labs write it automatically) |
| `autopulse_dev.ops.rca_log` | One row per RCA case: symptom, evidence, cause, fix, before/after |

Useful query for revision:

```sql
SELECT lab, scenario, metric, before_value, after_value, unit, notes
FROM autopulse_dev.ops.lab_metrics
ORDER BY measured_at DESC;
```

---

## 7. Cleanup

All lab tables live in schema `autopulse_dev.lab`. It is safe to drop at any time; every lab recreates what it needs.
