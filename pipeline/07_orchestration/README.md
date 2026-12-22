# 07_orchestration

## 1. Concept
A Lakeflow Job is a DAG of tasks. Each task runs a notebook (or pipeline, SQL, wheel...) with parameters; dependencies decide order, independent branches run in parallel.

## 2. Problem
Days 1-2 were run by hand, notebook by notebook. That does not scale, has no retries, no alerting and no single run id to trace a day end-to-end.

## 3. Fix in one line
One job `autopulse_daily_dev` (job id 229649189144010): generate -> 6 bronze tasks in parallel -> one silver task per entity -> build_gold, all on serverless.

## 4. How it works
```
generate_day
  -> bronze_{dealers, customers, vehicles, sales_orders, warranty_claims, telematics_events}
       -> silver_{same entity}   (scd2 for dealers/customers, merge for others, stream for telematics)
            -> build_gold        (waits for all 6 silver tasks)
```
* Job parameter `day_number` (default 3) is passed to the generator.
* Every task gets `run_id = {{job.run_id}}` and `job_name = {{job.name}}`, so `ops.pipeline_run_log` rows of one day share one run id.
* Each silver task depends only on its own bronze task: a slow telematics load does not delay dealers.
* `max_retries 1` (30 s gap) on load tasks: all loads are idempotent (Auto Loader checkpoints, MERGE, watermarks), so a retry is safe.
* `max_concurrent_runs 1`: two days never overlap on the same tables.
* Email on failure; job timeout 2 h, task timeout 30-60 min.
* Definition is also in the bundle (`11_cicd`), so the job can be redeployed from Git.

## 5. Reproduce
Jobs > autopulse_daily_dev > Run now with different parameters > `day_number = 4`. Do not re-run a day number: the generator would write new files for an already loaded day.

## 6. Measure (day 3 run 772824928827849)
| Task | Result |
| --- | --- |
| all 14 tasks | SUCCESS |
| fact_sales | +973 lines |
| fact_order_fulfillment | +579 orders |
| fact_warranty_claim | +201 |
| fact_telematics_daily | +11,173 vehicle-days |
| dim_vehicle | +600 new, 608 updated |
| gold checks | 0 failed |

Task run trace: `SELECT * FROM autopulse_dev.ops.pipeline_run_log WHERE run_id = '772824928827849'`.

## 7. Production checklist
- [ ] Tasks idempotent before enabling retries.
- [ ] Concurrency limit on jobs that write the same tables.
- [ ] Failure notifications to a group or on-call channel, not a person.
- [ ] Trigger: schedule or file arrival on the landing path (see labs).
- [ ] Run as a service principal in prod.

## 8. Common mistakes
* Chaining notebooks with `dbutils.notebook.run` inside one task instead of job tasks (no per-task retry, no parallelism view).
* Retrying non-idempotent tasks (duplicates on every retry).
* Concurrent MERGE into the same small table from parallel tasks (ConcurrentAppendException); keep shared ops tables append-only or retry.
* Hard-coding the date inside notebooks instead of passing a parameter.

## 9. Interview questions
1. How do you pass values between tasks (task values vs parameters)?
2. Repair run vs re-run: what is the difference?
3. How do you make a job safe to retry?
4. File arrival trigger vs schedule vs table update trigger?
5. Job cluster vs serverless vs all-purpose cluster for jobs?

## 10. My notes
