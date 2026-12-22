# JTMT forecast engine operator guide

This package is a technical refactor of the `722d2c0` notebook pipeline. The original notebooks and helpers remain in the repository as the regression oracle.

Full behavioral equivalence is **not** claimed until the requested customer input/output datasets, any remaining external reference files, and the original environment specification are received and compared.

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

Each run writes `{work_root}/{job_id}/{attempt_id}/{inputs,intermediates,outputs,logs}`. Retries should use a new `attempt_id`. Ad-hoc success is published only after ERROR-level checks pass. WARNING checks do not fail the job. Potential and baseline jobs publish after the workflow completes.

Published outputs keep the current dated filenames, including the Hebrew mark in the PUMA CSV name and the `for_us_*.xlsx` file that is actually CSV.

## Docker

```bash
docker build -f docker/Dockerfile -t jtmt-forecast:local .
docker run --rm jtmt-forecast:local --help
docker run --rm -e JTMT_IN_DOCKER=1 --entrypoint pytest jtmt-forecast:local tests/docker tests/unit tests/spatial
```

## AWS boundary

The engine owns job execution, forecast math, file validation, local/S3 staging, logs, and exit status.

- Exit `0`: success after validation
- Exit `2`: validation ERROR
- Exit `1`: other failure

The surrounding platform owns auth, upload API, SQS/Step Functions/SNS, PostGIS job status, and frontend. Configure `storage_backend=s3`, `s3_bucket`, and `s3_prefix` in the job spec. When the backend is S3, `client_data_folder` is the object-key prefix of the staged client tree. Do not hardcode account-specific names.

## What this refactor does not do

- It does not edit TAZ geometry, build index polygons, or invoke ArcGIS.
- It does not unify divergent formulas (ad-hoc vs 2020 labor-force rates, dorm divisors, education employment, PUMA layers, split implementations).
- It does not delete notebooks, datasets, or rewrite Git history.
