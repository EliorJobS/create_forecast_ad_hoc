# Golden regression: remaining standard customer scenarios versus `d8cb16d`

This note records the remaining standard customer-package comparison of the refactored engine against a fresh original `d8cb16d` oracle. It does not replace:

- the historical `722d2c0` Kfar Oranim evidence in [GOLDEN_REGRESSION.md](GOLDEN_REGRESSION.md)
- the earlier eight-scenario `d8cb16d` evidence in [SYNC_D8CB16D.md](SYNC_D8CB16D.md) and [golden_regression_report_d8cb16d.json](golden_regression_report_d8cb16d.json)

Customer packages and generated forecast artifacts are not stored in Git. The machine-readable comparison summary is [golden_regression_report_remaining_d8cb16d.json](golden_regression_report_remaining_d8cb16d.json).

Cumulative coverage is in [REGRESSION_COVERAGE.md](REGRESSION_COVERAGE.md). Beit Shemesh is assessed separately in [BEIT_SHEMESH_COMPATIBILITY.md](BEIT_SHEMESH_COMPATIBILITY.md).

## Identity

| Item | Value |
| --- | --- |
| Refactored branch | `refactor/forecast-engine` |
| Refactored commit | `d597c60fb6d39579f2e38a197b6072d38181b8cb` |
| Oracle commit | `d8cb16d6bd4114231fb773e0fe31a98a8426ed25` |
| Oracle worktree | isolated detached checkout of `d8cb16d` |
| `reference_dataset_version` | `d8cb16d` |
| Ad-hoc PUMA layer | `background_files/poly_pumas.shp` |
| PUMA template | `background_files/puma2040_261224.csv` |
| Comparison tolerances | `rtol = 1e-9`, `atol = 1e-8` |
| Comparison helpers | `tests/golden/compare.py` |

The original `d8cb16d` notebooks were executed only in the isolated oracle worktree. Compatibility changes there are path I/O and a pinned `file_date`. Business logic, formulas, and reference data were not edited.

Customer source packages under `/Users/elior/Downloads/OneDrive_1_28-12-2026` were not modified. Each engine ran on a separate isolated copy.

## Scope

Verified in this pass:

- Original Mitzpe Talpiot scenario 1 (`מצפה_תלפיות_284`)
- Original Mitzpe Talpiot scenario 2
- Emek Tzion without the project
- Emek Tzion with the project

The experimental Mitzpe Talpiot package (`מצפה_תלפיות_ניסוי`, version `metzpe_talpiot`) was already compared earlier and was not re-run. Original Mitzpe GDB TAZ values are `3202`, `3203`, `3204`, `3208`, and `3209`. The experimental package also contains TAZ `3201` and a root `TAZ_V` layer.

Not in this pass: Beit Shemesh, potential apartments, `index_with_poten=1`, `kollim_factor>0`, and `adhoc_with_optional_steps`.

## Execution settings

Nitai supplied the common flags and the scenario-specific `forecast_version`, `v_date`, and `base_year` values. Those values match the current index filenames.

`file_date` was not supplied. Both engines were pinned to the historical output date of each scenario. That assumption is recorded here and was applied identically to both engines.

| Scenario | `forecast_version` | `v_date` | `target_year` | `file_date` | `new_taz_made` | `index_with_poten` | `kollim_factor` |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Mitzpe Talpiot 1 | `mitzpe_talpiot1` | `260809` | `2040` | `260809` | `1` | `0` | `0` |
| Mitzpe Talpiot 2 | `mitzpe_talpiot2` | `260809` | `2040` | `260809` | `1` | `0` | `0` |
| Emek Tzion without project | `emek_tzion0` | `260810` | `2040` | `260810` | `1` | `0` | `0` |
| Emek Tzion with project | `emek_tzion` | `260809` | `2040` | `260809` | `1` | `0` | `0` |

Index confirmation:

- Mitzpe 1 and 2 share apartments. `F2040` is `0` on plans 2 and 3 in scenario 1 and `1` in scenario 2.
- Emek `F2040` is `0` without the project and `1` with the project.

## Verified execution path without 2020 rebuild

Both original Mitzpe and Emek packages store `TAZ_V4_241103_with_geo_info.shp` only under `For_approval/Reference_tabels/shp/taz_v4_if_needed/`. There is no `TAZ_V*.shp` at the `shp` directory root.

`find_geographic_layers` lists only the given directory. It does not recurse into `taz_v4_if_needed`. With no root `TAZ_V` layer, both engines skip baseline rebuild and load packaged `background_files/2020_jtmt_forcast_full_250226.xlsx`.

Neither engine wrote a dated `2020_jtmt_forcast_full_{file_date}_with_taz_changes.xlsx`. That matching absence is part of the verified path. `new_taz_made=1` still caused both engines to write `new_taz_for_project`.

This is the first customer golden comparison of the packaged-baseline ad-hoc path against `d8cb16d`. Earlier `d8cb16d` scenarios rebuilt the 2020 workbook.

## Results versus original engine

Fresh original-engine outputs were the oracle. Historical customer outputs were supporting evidence only.

| Scenario | Oracle exit | Refactored exit | Checks | Publication |
| --- | --- | --- | --- | --- |
| Mitzpe Talpiot 1 | `0` | `0` | 16/17, WARNING `all_zero_row` on TAZ 3208 and 3209 | published, 23 files |
| Mitzpe Talpiot 2 | `0` | `0` | 17/17 | published, 23 files |
| Emek Tzion without project | `0` | `0` | 16/17, WARNING `all_zero_row` on TAZ 4106, 4107, and 4108 | published, 23 files |
| Emek Tzion with project | `0` | `0` | 17/17 | published, 23 files |

Matching WARNING failures are original-engine behavior. They are not computational mismatches. No ERROR check failed. Historical validation reports were unavailable because those checks were introduced later; both current engines generated fresh matching reports.

### Artifact comparison

All four scenarios matched.

| Artifact | Mitzpe 1 | Mitzpe 2 | Emek 0 | Emek with project |
| --- | --- | --- | --- | --- |
| Project scenario CSV | match, 907 x 36 | match, 907 x 36 | match, 908 x 36 | match, 908 x 36 |
| PUMA CSV | match, 907 x 6 | match, 907 x 6 | match, 908 x 6 | match, 908 x 6 |
| Approval workbook, all 3 sheets | match | match | match | match |
| Summary text | match | match | match | match |
| Checks report and findings | match | match | match | match |
| `for_us` file | match, 5 rows | match, 5 rows | match, 3 rows | match, 3 rows |
| `taz_for_approval` shapefile | match, 5 rows | match, 5 rows | match, 3 rows | match, 3 rows |
| `new_taz_for_project` shapefile | match, 5 rows | match, 5 rows | match, 3 rows | match, 3 rows |
| Plans polygons shapefile | match, 6 rows | match, 6 rows | match, 3 rows | match, 3 rows |
| Dated 2020 rebuild workbook | neither engine wrote one | neither engine wrote one | neither engine wrote one | neither engine wrote one |

Approval sheets compared: `נתונים`, `חלוקה לאזורי תנועה`, `מקדמי חישוב`. GIS comparison covered attributes, row counts, and geometry.

Intentional technical difference: the original engine writes `taz_for_approval.shp` under `For_approval/` or a scenario subfolder. The refactored engine writes it under `For_approval/local_output/`. Attributes and geometry still match.

No genuine refactoring defect was found.

## Historical customer output discrepancies

These differences are between the customer package and both current engines. They are not refactoring defects. The original `d8cb16d` run and the refactored rerun agree with each other.

Original Mitzpe and Emek packages do not contain `project_scenario` filenames. The historical forecast CSVs are stored as `BaseProjections` files with the same 36-column schema.

| Comparison | Result | Classification |
| --- | --- | --- |
| Mitzpe 1 historical BaseProjections versus fresh scenario CSV | exact match, 907 rows; historical `for_us` also matches | supporting match |
| Mitzpe 2 historical versus fresh | employment differences on TAZ 3208 and 3209 | historical customer output difference |
| Emek 0 historical BaseProjections versus fresh scenario CSV | exact match, 908 rows; historical `for_us` also matches | supporting match |
| Emek with-project historical versus fresh | employment differences on TAZ 4107 and 4108 | historical customer output difference |
| All four historical PUMA CSVs | TAZ 7731 PUMA `9` to `15` and DISTRICT `5` to `6` | reference dataset difference |
| Historical approval files | older Sheet1 `for_us` layout, not the current 3-sheet workbook | historical customer output difference |

Mitzpe 2 historical versus fresh values:

- TAZ 3208 `emp_tot` `171.535649` versus `205.350194`; `com_hotel` `95.23` versus `129.044545`
- TAZ 3209 `emp_tot` `172.629771` versus `292.084316`; `com_hotel` `46.50` versus `65.354545`; `business` `104.20` versus `204.80`

Emek with-project historical versus fresh values:

- TAZ 4107 `emp_tot` `5811.60` versus `5696.009091`
- TAZ 4108 `emp_tot` `964.942595` versus `1790.785020`

The TAZ 7731 PUMA correction is the documented `d8cb16d` template change. See [SYNC_D8CB16D.md](SYNC_D8CB16D.md).

Package completeness notes that did not block execution:

- Emek with-project folder has no current `new_taz_for_project` shapefile. Both engines generated it from GIS.
- Historical 2020 approval files for new TAZ rows are supporting evidence only.

## Reproducibility

Temporary directories such as `/tmp/jtmt_remaining_reg` are execution workspaces only. They are not the durable record. Recreate the comparison as follows.

1. Check out the refactored engine at `d597c60fb6d39579f2e38a197b6072d38181b8cb` on `refactor/forecast-engine`.
2. Create an isolated oracle worktree at `d8cb16d6bd4114231fb773e0fe31a98a8426ed25`. Apply only macOS path shims and a pinned `file_date`. Do not edit notebook formulas or reference datasets.
3. Copy each customer package `קבצי עבודה/תחזיות_דמוגרפיות` tree into a clean isolated client directory. Do not run against the Downloads originals.
4. Confirm that `For_approval/Reference_tabels/shp` has no root `TAZ_V*.shp`. Leave `taz_v4_if_needed` in place.
5. Run the original notebook with the settings table above, including the recorded `file_date` pin.
6. Run the refactored engine with the same settings and `reference_dataset_version=d8cb16d`:

```bash
python -m jtmt_forecast run --job-spec job.json
```

Example job spec fields: `workflow=adhoc`, `target_year`, `forecast_version`, `v_date`, `file_date`, `new_taz_made=1`, `index_with_poten=0`, `kollim_factor=0`, `reference_dataset_version=d8cb16d`, isolated `client_data_folder`, `work_root`, and `output_root`.

7. Compare scenario CSV, PUMA CSV, all approval sheets, summary, checks, `for_us`, and GIS outputs with `tests/golden/compare.py` tolerances `rtol=1e-9` and `atol=1e-8`. Treat a missing dated 2020 workbook on both sides as the expected packaged-baseline path.
8. Confirm job `logs/status.json` records `reference_dataset_version=d8cb16d`, `poly_pumas.shp`, and `puma2040_261224.csv`.
9. Keep historical customer files as supporting evidence only. Do not change tolerances or expected results to force a match.

The existing golden pytest harness can be pointed at the regenerated directories:

```bash
pytest tests/golden -m golden \
  --customer-fixture /path/to/isolated/תחזיות_דמוגרפיות \
  --legacy-outputs /path/to/legacy/outputs \
  --refactored-outputs /path/to/refactored/outputs \
  --published-root /path/to/published \
  --golden-report /path/to/golden_regression_report.json
```

## Verdict

Within this remaining standard scope, the refactored engine is computationally equivalent to original `d8cb16d`. Full equivalence is not claimed for Beit Shemesh or unused optional workflows.
