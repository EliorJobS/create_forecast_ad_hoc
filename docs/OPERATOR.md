# JTMT forecast engine operator guide

This package is a technical refactor of the notebook pipeline. The original notebooks and helpers remain in the repository as regression oracles. Default `reference_dataset_version` is `d8cb16d`. Version `722d2c0` remains available and resolves to the previous PUMA layer and templates.

Twelve standard customer scenarios were compared with a fresh original `d8cb16d` oracle. See [REGRESSION_COVERAGE.md](REGRESSION_COVERAGE.md). Beit Shemesh, the potential workflow, `index_with_poten=1`, and `kollim_factor>0` remain outside that verified scope.

## Runtime

- Python 3.12
- GIS stack: GeoPandas, pyogrio, Fiona, Shapely, PROJ, GDAL with OpenFileGDB
- Local runs need no AWS credentials

## CLI

```bash
python -m jtmt_forecast run --job-spec job.json
```

Legacy Excel compatibility:

```bash
python -m jtmt_forecast run --excel inputs_outputs.xlsx --job-id local-excel --target-year 2040
```

Required job fields: `job_id`, `workflow`, `target_year` (`2030`/`2040`/`2050`), `forecast_version`, `v_date`, `index_with_poten`, `new_taz_made`, `kollim_factor`, `file_date`, `reference_dataset_version`, `client_data_folder`, `output_root`. Optional: `prior_output_root`, pointing at one previous potential publish folder.

Workflows:

- `adhoc` — default ad-hoc forecast. Uses packaged `2020_jtmt_forcast_full_250226.xlsx` unless a prepared `TAZ_V*.shp` is present.
- `baseline` — 2020 rebuild. Requires a prepared geo-enriched TAZ shapefile.
- `potential` — optional housing potential. Not auto-invoked by `adhoc`. Publishes `gvul_index_with_ponten.shp` and `*_with_poten_jtmt.xlsx` under `{output_root}/{job_id}/{attempt_id}`.
- `adhoc_with_optional_steps` — runs potential only when `index_with_poten=1`, then ad-hoc.

A later `adhoc` job with `index_with_poten=1` stages the client package, then overlays potential products only when `prior_output_root` names that previous potential publish folder. The engine does not scan the shared `output_root` for another job's products. The original client folder is not rewritten. The combined `adhoc_with_optional_steps` workflow can generate potential in the same job.

If more than one `TAZ_V*.shp` exists, the engine keeps `matching_files[0]` and logs a warning.

## Isolation

Each run writes `{work_root}/{job_id}/{attempt_id}/{inputs,intermediates,outputs,logs,monitoring,cache}`. `logs/status.json` and `logs/job.log` record the effective `reference_dataset_version` and the resolved PUMA spatial layer and year template. Every attempt starts from a clean workspace, including retries that reuse the same `attempt_id` under Step Functions or ECS Fargate. Previous attempt logs and candidate outputs are copied to `{work_root}/{job_id}/diagnostics/{attempt_id}/` before the retry wipe. Published artifacts under `{output_root}/{job_id}/{attempt_id}` are left in place. `job_id` and `attempt_id` must be a single safe path segment. Any `attempt_id` that case-folds to `diagnostics` is reserved. `work_root` must not overlap the published attempt directory, including case aliases such as `Shared` and `shared`. Job and attempt directories must not be symlinks.

Ad-hoc success is published only after ERROR-level checks pass. WARNING checks do not fail the job. Potential and baseline jobs publish after the workflow completes.

A missing `For_approval/Reference_tabels/shp` directory fails the job. An existing shp directory with no `TAZ_V*.shp` still uses the packaged `2020_jtmt_forcast_full_250226.xlsx` baseline.

## Approved architectural differences from `722d2c0`

These differences are intentional and are not treated as business-logic changes:

- ERROR checks block publication. Failed validation does not publish results for approval.
- Archive move errors other than `PermissionError` fail the job.
- Shapefile loads require `.shp/.shx/.dbf/.prj`.
- `file_date` is a job parameter and defaults to today.
- Invisible-mark cleanup runs only on staged job files.
- Manual notebook rerun parameters are not restored.
- CBS recompute writes the job cache and does not rewrite the packaged `background_files/stat_cbs_jtmt_2020.xlsx`.

Pending customer confirmation, and not implemented as speculative fixes:

- Whether `puma_checker.ipynb` and `add_results_to_geo.ipynb` are still required operational tools.
- Whether packaged `create_potential_aprt/mimoshim_jtmt.xlsx` matches the original Windows network source.

Published outputs keep the current dated filenames, including the Hebrew mark in the PUMA CSV name and the `for_us_*.xlsx` file that is actually CSV.

## Docker

```bash
docker build -f docker/Dockerfile -t jtmt-forecast:local .
docker run --rm jtmt-forecast:local --help
docker run --rm -e JTMT_IN_DOCKER=1 --entrypoint pytest jtmt-forecast:local tests/docker tests/unit tests/spatial tests/isolation
```

## AWS boundary

The engine owns job execution, forecast math, file validation, local/S3 staging, logs, and exit status.

- Exit `0`: success after validation
- Exit `2`: validation ERROR
- Exit `1`: other failure

The surrounding platform owns auth, upload API, SQS/Step Functions/SNS, PostGIS job status, and frontend. Configure `storage_backend=s3`, `s3_bucket`, and `s3_prefix` in the job spec. When the backend is S3, `client_data_folder` is the object-key prefix of the staged client tree. Do not hardcode account-specific names.

## Golden regression

Customer packages and original-engine outputs stay outside the repository. Point the golden harness at those directories:

```bash
pytest tests/golden -m golden \
  --customer-fixture /path/to/customer/תחזיות_דמוגרפיות \
  --legacy-outputs /path/to/legacy/outputs \
  --refactored-outputs /path/to/refactored/outputs \
  --published-root /path/to/published \
  --golden-report /tmp/golden_regression_report.json
```

Equivalent environment variables: `JTMT_GOLDEN_CUSTOMER_DIR`, `JTMT_GOLDEN_LEGACY_OUTPUTS`, `JTMT_GOLDEN_REFACTORED_OUTPUTS`, `JTMT_GOLDEN_PUBLISHED_DIR`, `JTMT_GOLDEN_REPORT_PATH`.

The historical harness compares the refactored engine to original `722d2c0` outputs. A `d8cb16d` comparison must use the matching dataset version, identical inputs, and a fresh original-engine run. Customer-package discrepancies are written to the report and documented separately from refactoring defects. Durable comparison records are under `docs/`; customer packages and generated forecast artifacts stay outside Git. Recreate runs from the reproducibility notes in [REGRESSION_COVERAGE.md](REGRESSION_COVERAGE.md) and [GOLDEN_REGRESSION_REMAINING_D8CB16D.md](GOLDEN_REGRESSION_REMAINING_D8CB16D.md).

## What this refactor does not do

- It does not edit TAZ geometry, build index polygons, or invoke ArcGIS.
- It does not unify divergent formulas (ad-hoc vs 2020 labor-force rates, dorm divisors, education employment, PUMA layers, split implementations).
- It does not delete notebooks, datasets, or rewrite Git history.
