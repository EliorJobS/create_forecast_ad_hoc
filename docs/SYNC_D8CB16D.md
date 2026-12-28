# Upstream synchronization: `d8cb16d`

This note records the targeted synchronization of the refactored engine with upstream `dev` commit `d8cb16d`. It does not replace the historical `722d2c0` evidence in [GOLDEN_REGRESSION.md](GOLDEN_REGRESSION.md) or [README_EQUIVALENCE_AUDIT.md](../README_EQUIVALENCE_AUDIT.md).

Work was done on `sync/forecast-engine-d8cb16d`, created from `refactor/forecast-engine` at `25c9063`.

## Upstream coverage

`722d2c0` → `d8cb16d` is one commit and 15 paths:

- `background_files/poly_pumas_v1.*` moved unchanged to `background_files/old/`
- `background_files/puma*_fixed.csv` moved unchanged to `background_files/old/puma*_fixed_261201.csv`
- added `background_files/puma{2030,2040,2050}_261224.csv`
- `main.ipynb` now loads `poly_pumas.shp` and `puma*_261224.csv`

No formula, coefficient, validation, BaseProjection, or baseline-layer changes. `puma_checker.ipynb` still references `puma2050_fixed.csv` upstream and was not ported.

The refactor branch keeps `poly_pumas_v1.*` and `puma*_fixed.csv` in place. The new `261224` templates were added. Root `poly_pumas.shp` was already present and byte-identical to `d8cb16d`. Baseline export still uses `create_forecast_basic/background_files/poly_pumas.shp`.

`main.ipynb` on this branch remains the `722d2c0` oracle copy. The live `d8cb16d` notebook oracle is the isolated worktree `/Users/elior/TechProjects/JTProjects/create_forecast_ad_hoc-legacy-d8cb16d`.

Beit_Shemesh was not merged. PostGIS was not introduced. Legacy files were not removed.

## Runtime dataset identity

`reference_dataset_version` selects the ad-hoc PUMA files actually loaded:

| Version | Ad-hoc PUMA layer | Templates |
| --- | --- | --- |
| `722d2c0` | `background_files/poly_pumas_v1.shp` | `puma*_fixed.csv` |
| `d8cb16d` (default) | `background_files/poly_pumas.shp` | `puma*_261224.csv` |

An older identifier does not resolve to the newer files. Unknown versions are rejected. This is a two-version path remap, not a full versioned catalog.

Job `logs/status.json` and `logs/job.log` record the effective `reference_dataset_version` and the resolved ad-hoc PUMA spatial layer and year template. The same fields are written for successful jobs and for failed jobs, including validation failures. Customer forecast artifacts and business output schemas are unchanged.

## Behavioral PUMA changes

- Polygon 8 `F2` is 16 on `poly_pumas_v1.shp` and 15 on `poly_pumas.shp`. An Ultra-Orthodox TAZ in that polygon is assigned PUMA 16 under `722d2c0` and PUMA 15 under `d8cb16d`.
- Polygon 13 is one feature with `F3=13` on v1, and two features on `poly_pumas.shp`: one keeps `F3=13`, the other has `F3=16`. A Jewish TAZ in the split piece is assigned PUMA 13 under `722d2c0` and PUMA 16 under `d8cb16d`.
- Template corrections appear in model PUMA CSVs for untouched TAZ 7731 / 8881 / 8882 in all years, and TAZ 7721 in 2030.

These assignments are covered by `tests/unit/test_puma_assignment.py`, including `enrich_forecast_geography`.

## Oracle compatibility

The original `d8cb16d` notebooks were executed only in the isolated worktree. Compatibility changes are path I/O and a pinned `file_date`. They are listed in that worktree's `COMPATIBILITY.md`. Business logic, formulas, and reference data were not edited.

The existing `722d2c0` worktree was left untouched.

## Regression identity

Each comparison used:

- the same isolated copy of the customer package
- `reference_dataset_version=d8cb16d` on the refactored engine
- matching `forecast_version`, `v_date`, `target_year`, `file_date`, `new_taz_made`, `index_with_poten`, and `kollim_factor`
- byte-identical PUMA shapefile/templates, BaseProjections, baseline `poly_pumas.shp`, and packaged CBS cache

Default runs used the packaged `stat_cbs_jtmt_2020.xlsx` skip-if-exists path. The Givat Ram CBS scenario hid or omitted that cache so both engines recomputed CBS.

Historical customer outputs were supporting evidence only. Fresh `d8cb16d` notebook outputs were the oracle.

## Results

Comparisons used `tests/golden/compare.py` tolerances `rtol 1e-9` / `atol 1e-8`. Scenario CSV, PUMA CSV, approval workbook, summary, 2020 workbook, and For_approval checks reports matched for every required scenario.

| Scenario | Oracle exit | Refactored exit | Checks | Publication |
| --- | --- | --- | --- | --- |
| Kfar Oranim with_proj | 1 (`categorical_new_taz`) | 2 | 16/17, same ERROR fail | not published |
| Kfar Oranim without_proj | 1 (`categorical_new_taz`) | 2 | 15/17, same ERROR and `all_zero_row` | not published |
| Givat Ram | 0 | 0 | 17/17 | published |
| Givat Ram CBS recompute | 0 | 0 | 17/17 | published |
| Givat Zeev 2030 / 2040 / 2050 | 0 | 0 | 14/17, same WARNING fails | published |
| Mitzpe Talpiot experimental | 0 | 0 | 14/17, same WARNING fails on TAZ 3201 | published |

Givat Ram CBS recomputation produced a 136-column 2020 workbook with `pop_check = 0` and `check_emp_sum` residual around `9e-13`. The recomputed CBS cache matched the packaged cache.

Automated tests: `pytest tests --ignore=tests/golden` → 74 passed. Docker `tests/docker tests/unit tests/spatial tests/isolation` → 63 passed, 1 skipped.

This note remains the record of the first eight `d8cb16d` scenarios. Later remaining standard scenarios are in [GOLDEN_REGRESSION_REMAINING_D8CB16D.md](GOLDEN_REGRESSION_REMAINING_D8CB16D.md). Cumulative coverage is in [REGRESSION_COVERAGE.md](REGRESSION_COVERAGE.md). Beit Shemesh is assessed separately in [BEIT_SHEMESH_COMPATIBILITY.md](BEIT_SHEMESH_COMPATIBILITY.md). Potential workflow, `index_with_poten=1`, `kollim_factor>0`, and Beit Shemesh remain outside the verified standard scope.
