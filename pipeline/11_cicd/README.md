# 11_cicd

## 1. Concept
A Declarative Automation Bundle (DAB) describes jobs and pipelines as YAML in Git, so the same code is deployed to dev and prod with one command and reviewed in pull requests.

## 2. Problem
The job `autopulse_daily_dev` and pipeline `autopulse_sdp_dev` were created by hand/API. Nobody can review changes, rebuild them in prod, or roll back.

## 3. Fix in one line
`databricks.yml` at the repo root + `pipeline/11_cicd/resources/*.yml` define both resources; `bundle validate` / `bundle deploy -t dev|prod`.

## 4. How it works
```
databricks.yml                         bundle name, variables (catalog, sdp_schema, day_number, email), targets dev/prod
pipeline/11_cicd/resources/
  autopulse_daily.job.yml              15 tasks: generate -> 6 bronze -> 6 silver -> build_gold -> reconcile
  autopulse_sdp.pipeline.yml           serverless SDP over 06_declarative_pipeline/transformations/**
```
* Paths in resource files are relative to that file (`../../05_gold_modeling/build_gold.ipynb`).
* YAML anchor `&load_task` keeps retry/timeout settings in one place.
* `dev` target = `mode: development`: names prefixed `[dev <user>]`, schedules paused, deployed under your home `.bundle` folder, so it never collides with the hand-made job.
* `prod` target = `mode: production`, catalog `autopulse_prod`, root `/Workspace/Shared/.bundle/autopulse/prod`. Run as a service principal (add `run_as`) before using it.
* Typical CI (GitHub Actions): on PR -> `databricks bundle validate -t dev`; on merge to main -> `databricks bundle deploy -t prod`, then `bundle run autopulse_daily -t prod`.

## 5. Reproduce
From the repo root (web terminal or local CLI):
```
databricks bundle validate --strict -t dev
databricks bundle deploy -t dev
databricks bundle run autopulse_daily -t dev --params day_number=6
```

## 6. Measure
| Check | Result |
| --- | --- |
| `bundle validate --strict -t dev` | Validation OK |
| resources | 1 job (15 tasks), 1 pipeline |
| deployed | not yet (the hand-made job and pipeline remain the running versions) |

## 7. Production checklist
- [ ] `run_as` service principal in prod.
- [ ] Prod catalog `autopulse_prod` + schemas created by 00_setup with catalog parameter.
- [ ] CI validates on every PR; deploy only from main.
- [ ] Permissions block (CAN_VIEW for analysts, CAN_MANAGE_RUN for on-call).
- [ ] Schedule or file-arrival trigger added in the job yml.

## 8. Common mistakes
* Absolute `/Workspace/...` notebook paths in bundles (breaks other targets); use relative paths.
* Deploying dev from a laptop with uncommitted changes and calling it prod.
* Hard-coded catalog names inside notebooks instead of bundle variables / widgets.
* Editing the deployed job in the UI; the next deploy overwrites it.

## 9. Interview questions
1. What is in a bundle and what does `mode: development` change?
2. How do you promote a job from dev to prod?
3. How do you pass different catalogs per environment?
4. Bundle vs Terraform vs REST API for job deployment?
5. How would your CI pipeline look for Databricks code?

## 10. My notes
