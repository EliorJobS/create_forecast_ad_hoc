# Forecast engine behavioral equivalence audit

This document records the read-only audit of 23 December 2026 and the approved correction pass that followed it.

Original source of truth: commit `722d2c0288d3e1ffe7374225bf58b15c1bc48372`.
Refactored implementation: branch `refactor/forecast-engine`, package `src/jtmt_forecast`.

The original audit did not modify code, notebooks, customer files, or configuration. The later correction pass implemented only the approved items listed below. Customer files were not modified. Nothing was committed, pushed, or deployed.

## How to use this document

Treat this as the audit and correction record, not as proof of full equivalence.

- Requirement: strictly technical refactor, with zero unapproved changes to business logic or output contracts
- Passing Kfar Oranim regression, or the external golden tests, does not prove complete behavioral equivalence
- Synthetic tests and customer golden regression are separate evidence classes

## Verdict

**Not full equivalence.**

Kfar Oranim 2040 ad-hoc with TAZ rebuild matches the original engine on independently compared workspace outputs, including all 136 baseline workbook columns after the check-column restore.

That run does not prove the remaining workflows. Potential apartments, `index_with_poten=1`, `adhoc_with_optional_steps`, years 2030/2050, `kollim_factor>0`, CBS recomputation, ad-hoc without a `TAZ_V*` rebuild, other customer packages, and S3 publication remain unverified by customer golden comparison.

## Approved correction pass

Implemented:

1. **D2.** Missing shapefile directory now fails, matching original `os.listdir` behavior. An existing directory with no `TAZ_V*.shp` still returns an empty list and may use the packaged baseline. A missing directory never falls back to the packaged baseline.
2. **D12.** Every attempt starts from a clean workspace, including retries that reuse the same `attempt_id`. Stale intermediates, caches, inputs, and outputs cannot leak into a retry. Previous attempt logs and candidate outputs are copied to `{work_root}/{job_id}/diagnostics/{attempt_id}/`. Published artifacts under `{output_root}` are preserved. `job_id` and `attempt_id` must be single safe path segments. `attempt_id` values that case-fold to `diagnostics` are reserved. `work_root` and `output_root` must keep the attempt workspace and published outputs separate, including case aliases on case-insensitive volumes. Symlinked job or attempt directories are rejected so a retry wipe cannot delete published files or preserved diagnostics.
3. **D10.** The verified `pop_check` and `check_emp_sum` restore is preserved. The source comment now cites live `emp_current_year.ipynb`.

Approved architectural decisions, documented and left unchanged:

- **D1.** Keep the publication gate. Failed validation must not publish results for approval.
- **D3.** Keep stricter archive error handling.
- **D4.** Keep stricter shapefile validation.
- **D5.** Keep configurable `file_date`.
- **D6.** Keep staged-file-only filename cleanup.
- **D7.** Do not restore manual notebook rerun parameters.
- **D11.** Keep isolated CBS cache behavior.

Pending customer confirmation, not implemented:

- **D8.** Whether `puma_checker` and `add_results_to_geo` are still required operational tools.
- **D9.** Whether packaged `mimoshim_jtmt.xlsx` matches the original Windows network source.

## Scope of the original audit

The audit covered original notebooks and Python helpers against the refactored package, including:

- formulas, coefficients, constants, and default values
- conditional branches, filters, loops, and execution order
- data transformations, joins, aggregations, and rounding
- null handling, fallback behavior, and edge cases
- GIS operations, CRS transformations, and spatial thresholds
- intermediate calculations and generated artifacts
- validation rules, warnings, and error conditions
- output schemas, columns, ordering, filenames, and formats
- ad-hoc, baseline rebuild, potential, and combined workflows

Classifications used:

- Equivalent
- Intentionally changed for technical compatibility
- Missing
- Behavior changed
- Unverified

## What was independently verified

### Check-column restore

The previously omitted baseline columns `pop_check` and `check_emp_sum` were independently rechecked against live `create_forecast_basic/current/emp_current_year.ipynb`, not against the unused split-by-building notebook.

Live formulas:

- `pop_check = round(sum(pop_0, pop_10, pop_15, pop_20, pop_25, pop_30, pop_35, pop_40, pop_45, pop_5, pop_50, pop_55, pop_60, pop_65, pop_70, pop_75up) - pop)`
- First assignment is after student-dorm adjustments (notebook cell 22). The value is recomputed after Ultra-Orthodox yeshiva additions (cell 26). Later non-UO yeshiva and Palestinian `pop` updates do not recompute it.
- `check_emp_sum = Indus + Com_hotel + Business + Public + agri - (emp_not_okev + emp_okev)`, after the sector employment split and before `hh` (cell 62).

`src/jtmt_forecast/baseline/employment_2020.py` writes both columns at those insertion points.

- `pop_check` is column 119 (index 118), after `pop_25_just_from_aprt` and before `pop_15_just_from_aprt`
- `check_emp_sum` is column 132 (index 131), after `total_emp` and before `hh`

### Kfar Oranim comparison

Independent comparison used original-engine outputs under `/tmp/kfar_oranim_legacy` and refactored workspace outputs under `/tmp/kfar_oranim_regression/work`. The folders `/tmp/kfar_oranim_regression/client_with_proj` and `client_without_proj` are customer packages, not engine outputs. Comparing those customer folders to the oracle produces false mismatches.

Settings: `forecast_version` `kfar_oranim_with_proj` / `kfar_oranim_without_proj`, `v_date` `261217`, `new_taz_made` `1`, `index_with_poten` `0`, `kollim_factor` `0`, `target_year` `2040`, `file_date` `261220`.

The jobs were rerun after the approved corrections. Both scenarios again exited `2` on `categorical_new_taz`. Workspace outputs were written. The publish directory remained empty.

| Artifact | with_proj | without_proj |
| --- | --- | --- |
| Project scenario CSV | match, 911 x 36 | match, 911 x 36 |
| PUMA CSV | match, 911 x 6 | match, 911 x 6 |
| Approval workbook, 3 sheets | match | match |
| Approval summary and explanation | match | match |
| for_us CSV stored as `.xlsx` | match | match |
| TAZ / plans shapefiles and zip | match | match |
| 2020 workbook, 136 columns | match, including `pop_check` and `check_emp_sum` | match |
| Checks report | match; ERROR `categorical_new_taz` on TAZ 8651/8655 | match; plus WARNING `all_zero_row` on TAZ 8657/8654/8658 |
| Publication | workspace outputs exist; publish root empty; exit 2 | same |

On this rebuild, `pop_check` is `0` for every TAZ. `check_emp_sum` max absolute difference versus the original workbook is `0`. `Muni_Heb` matches the original engine, including the stored newline.

### Preserved original behavior on Kfar Oranim

These results match the original engine and are not refactoring defects.

- TAZ 8659 remains in the scenario CSV. The rebuilt 2020 workbook keeps `pop` `201.2187948765193`. Approval files keep 2020 apartments `35.30154296079287` and 2020 population `201.2187948765193`.
- ERROR `categorical_new_taz` still fails for TAZ 8651 and 8655 in both scenarios.
- `without_proj` still has WARNING `all_zero_row` on TAZ 8657, 8654, and 8658. The golden harness now asserts this warning.

### Customer-package differences that are not refactoring defects

The customer package differs from both engines. The original macOS run and the refactored rerun agree with each other.

- Customer approval workbook zeros TAZ 8659 baseline apartments and population. Both engines keep the rebuilt 2020 values.
- Customer 2020 workbook has an extra newline on 10 `Muni_Heb` names: `7826, 8121, 8131, 8141, 8142, 8143, 8144, 8861, 8863, 8864`.

## Live original chain

Original live ad-hoc chain:

1. `main.ipynb` orchestrates the forecast.
2. If a `TAZ_V*.shp` layer exists, `run_basic` rebuilds the 2020 baseline through `run_current`, then the arab/palestinian notebooks.
3. Live employment notebook is `emp_current_year.ipynb`, which `%run`s `students_current_year.ipynb`.
4. CBS cleanup is skipped if `create_forecast_basic/current/background_files/stat_cbs_jtmt_2020.xlsx` exists.
5. `Determining_type_of_age_distribution_230719.ipynb` is commented out of live `run_current`.

Live `run_current` order: skip CBS if cache exists; `from_sa_cbs_to_ta_jtmt`; `create_gov_student_num_by_muni`; `prepare_students`; arab chain; `emp_current_year`; `add_geo_info_and_export`.

Potential is a separate notebook. It uses `2020_jtmt_forcast_full_240226.xlsx` and `TAZ_V4_230518_Published.shp`. Original mimoshim input was on `W:`. Ad-hoc uses packaged `2020_jtmt_forcast_full_250226.xlsx` when no new TAZ layer is present.

Ad-hoc PUMA layer is `poly_pumas_v1.shp`. Baseline export uses `poly_pumas.shp`. Divergent `age_des_types.xlsx` copies exist at repo root versus baseline. Labor-force rates differ between ad-hoc and 2020 baseline. Those original splits were preserved.

Unused original notebooks, not in the live chain: `emp_current_year_backup.ipynb`, `emp_current_year_with_split_by_bld.ipynb`, `*_output.ipynb` Papermill artifacts.

## Traceability matrix

| Original component | Refactored implementation | Classification | Evidence |
| --- | --- | --- | --- |
| `main.ipynb` live ad-hoc chain | `pipeline/adhoc.py` + `forecast/*` | Equivalent | Kfar 2040 rebuild outputs match; formulas and source match |
| `global_functions.py` | `io/gis.py`, `spatial/*`, `forecast/helpers.py`, `io/archive.py`, `validation/inputs.py` | Intentionally changed | Same split/join math; missing-folder failure restored; stricter IO kept |
| `project_scenario_checks.py` | `validation/scenario_checks.py` | Equivalent | AST-equal after docstring strip; Kfar check reports match |
| `puma_checker.ipynb` | not ported | Missing | Standalone validator; pending customer confirmation (D8) |
| `add_results_to_geo.ipynb` | not ported | Missing | Standalone map notebook; pending customer confirmation (D8) |
| `create_forecast_basic/run_basic.ipynb` + `run_basic.py` | `pipeline/baseline.py` + `baseline/orchestrate.py` | Intentionally changed | Papermill/`os.chdir` replaced by isolated job paths |
| `create_forecast_basic/notebook_runner.py` | `baseline/orchestrate.py` StageError wrapping | Intentionally changed | Notebook execution replaced by Python modules |
| `create_forecast_basic/global_functions.py` | `io/gis.py`, `spatial/overlay.py`; unused helpers not ported | Intentionally changed | Live helpers ported; `save_last_run_params` omitted by approval (D7) |
| `current/run_current.ipynb` + `run_current.py` | `baseline/orchestrate.py` | Intentionally changed | Same live order: CBS skip, SA, gov, prepare, arab, emp, export |
| `current/fix_cbs_data_230717.ipynb` | `baseline/cbs_cleanup.py` | Unverified | Source matches; Kfar skipped CBS because cache exists |
| `current/from_sa_cbs_to_ta_jtmt.ipynb` | `baseline/sa_to_taz.py` | Equivalent | 0.01 threshold, TAZ 2001, ceiling 3; Kfar 2020 workbook matches |
| `current/create_gov_student_num_by_muni.ipynb` | `baseline/gov_students.py` | Equivalent | Same concat/merge; output unused by later live notebooks |
| `current/prepare_students.ipynb` | `baseline/prepare_students.py` | Equivalent | Municipality add-ons 3000/10000/20000/5000 and kollim demand match |
| `current/students_current_year.ipynb` | `baseline/students_current_year.py` | Equivalent | `51.1*1000` calibration, CRS 2039/4326, Palestinian zeros match |
| `current/emp_current_year.ipynb` (live) | `baseline/employment_2020.py` | Equivalent | `pop_check` and `check_emp_sum` restored; comment cites live notebook |
| `current/add_geo_info_and_export.ipynb` | `baseline/export_2020.py` | Equivalent | `poly_pumas.shp`, PUMA/DISTRICT rules; 136-col workbook matches |
| `current/Determining_type_of_age_distribution_230719.ipynb` | not ported | Intentionally changed | Commented out of live `run_current`; output unused |
| `current/background_files/education.ipynb` | not ported | Missing | Background prep notebook; live chain reads `education.shp` |
| `emp_current_year_backup.ipynb` | not used | Intentionally changed | Not in live `run_current` chain |
| `emp_current_year_with_split_by_bld.ipynb` | not used | Intentionally changed | Not live |
| `arab_and_palestinian/run_arab_and_palestinian.*` | `baseline/arab_palestinian/orchestrate.py` | Intentionally changed | Same order: palestinian, arab growth, kibolet |
| `palestinian_from_demo_230622.ipynb` | `baseline/arab_palestinian/palestinian.py` | Equivalent | CRS to 2039; `fillna` without assignment preserved |
| `arab_growth_till_2050_from_demo_230618.ipynb` | `baseline/arab_palestinian/arab_growth.py` | Equivalent | Age shares round 2; dissolve shapefiles; `fillna` quirk preserved |
| `230709_arab_growth_vs_kibolt.ipynb` | `baseline/arab_palestinian/arab_kibolet.py` | Equivalent | TAZ 7651/7652, household divisor 4.5, kibolet loop preserved |
| `create_potential_aprt.ipynb` | `potential/*` + `pipeline/potential.py` | Unverified | Source constants match; no golden customer run |
| `*_output.ipynb` Papermill artifacts | not applicable | Intentionally changed | Execution logs, not source of truth |

Arab/Palestinian source ports also preserved these original quirks:

- `fillna(0)` without assignment on `precent_add_pop_*`
- shapefile field truncation `precent_add_pop_*` to `precent_ad`
- in-Jerusalem household increment uses divisor `4.5` even when `hh_size > 0`

Potential source ports match these original constants: LRT apartment size 130, LRT formula `area * 7.2 * 0.5 / 130`, LRT threshold `> 50`, new-build threshold `> 50`, machpil threshold `> 25`, mimoshim years 2030/2035/2040, and the original loop that does not write `F2025`.

## Workflow coverage

| Workflow | Source port | Golden verification | Synthetic coverage | Status |
| --- | --- | --- | --- | --- |
| Ad-hoc 2040 with TAZ_V rebuild, Kfar Oranim | yes | independent work-output match after correction rerun | n/a | Verified for this package |
| Ad-hoc without TAZ_V, packaged 250226 baseline | yes | not run | `select_baseline_2020` loads packaged workbook when shp dir exists and has no `TAZ_V` | Unverified by customer golden |
| Baseline rebuild internals / CBS recompute | yes | CBS skipped via cache | skip path copies packaged cache into job workspace | Unverified recompute path |
| Arab/Palestinian intermediates | yes | indirect via matching 2020 workbook | none beyond source review | Source equivalent; intermediates not dumped |
| Potential apartments | yes | not run | LRT/new-construction unit tests | Unverified by customer golden |
| `index_with_poten=1` / `adhoc_with_optional_steps` | yes | not run | isolation handoff tests | Unverified by customer golden |
| Target years 2030 and 2050 | yes | not run | `YEAR_COLUMNS` constants | Unverified by customer golden |
| `kollim_factor > 0` | yes | Kfar used 0 | formula unit test | Unverified by customer golden |
| Other customer packages | n/a | not run | none | Unverified |
| Docker GIS stack | yes | not a customer golden | image rebuilt; `tests/docker`, unit, spatial, isolation passed in container | Container tests passed; not a customer golden |
| S3 publication | yes | not rerun | S3 adapter unit tests | Unverified live S3 |

Do not declare full equivalence for any workflow that lacks customer golden verification.

## Findings after the correction pass

### D1. ERROR checks block publication

- Status: approved architectural difference
- Severity: Medium
- Original: `main.ipynb` cell 87 writes client files, then `raise_if_errors`
- Refactored: `pipeline/run_job.py` publishes only after `run_adhoc` succeeds
- Difference: Original leaves dated outputs in the client folder even when ERROR checks fail. Refactor writes workspace outputs, exits 2, and leaves the publish directory empty.
- Decision: Keep the publication gate. Failed validation must not publish results for approval.
- Evidence: Kfar rerun wrote workspace outputs, exited 2, and left `/tmp/kfar_oranim_regression/published` empty. Golden publication-gate tests passed.

### D2. Missing shp folder no longer raises

- Status: resolved
- Severity: Medium
- Original: `global_functions.find_geographic_layers` uses `os.listdir` and raises if the folder is missing
- Refactored: `forecast/helpers.find_geographic_layers` now uses `os.listdir` with no missing-directory fallback
- Difference after correction: a missing `Reference_tabels/shp` directory raises `FileNotFoundError`. An existing directory with no `TAZ_V*.shp` still returns `[]` and may use packaged `2020_jtmt_forcast_full_250226`.
- Evidence: `tests/unit/test_workflow_activation.py`

### D3. Archive move errors are stricter

- Status: approved architectural difference
- Severity: Low
- Original: `global_functions.archive_old_outputs` catches `Exception`, prints, and continues
- Refactored: `io/archive.archive_old_outputs` catches only `PermissionError` and otherwise raises
- Decision: Keep stricter archive error handling.

### D4. Shapefile sidecar checks are stricter

- Status: approved architectural difference
- Severity: Low
- Original: `up_load_shp` calls `gpd.read_file` with no sidecar pre-check
- Refactored: `io/gis.load_shp` requires `.shp/.shx/.dbf/.prj`
- Decision: Keep stricter shapefile validation.

### D5. `file_date` is a job parameter

- Status: approved architectural difference
- Severity: Low
- Original: `main.ipynb` and baseline notebooks use `pd.Timestamp.today()`
- Refactored: `JobConfig.file_date`, defaulting to today
- Decision: Keep configurable `file_date`. Kfar used `261220` on both sides.

### D6. Invisible-mark cleanup scope narrowed

- Status: approved architectural difference
- Severity: Low
- Original: `main.ipynb` cells 11-12 rename files in notebook cwd, then cell 44 cleans `Reference_tabels`
- Refactored: cleanup runs only on staged `Reference_tabels`
- Decision: Keep staged-file-only filename cleanup.

### D7. Manual notebook rerun params not ported

- Status: approved omission
- Severity: Low
- Original: `main.ipynb` `save_last_run_params`; notebooks call `load_last_run_params`
- Refactored: jobs are CLI/JSON only
- Decision: Do not restore manual notebook rerun parameters.

### D8. `puma_checker` and `add_results_to_geo` not ported

- Status: pending customer confirmation
- Severity: Low
- Original: `puma_checker.ipynb`; `add_results_to_geo.ipynb`
- Refactored: not present in `src/jtmt_forecast`
- Decision: Do not implement a speculative port. Confirm whether these remain required operational tools.

### D9. Potential mimoshim path moved off `W:`

- Status: pending customer confirmation
- Severity: Low
- Original: `create_potential_aprt.ipynb` cell 113 reads `W:\Data\Forecast\Tools\...\mimoshim_jtmt`
- Refactored: catalog `potential.mimoshim` -> `create_potential_aprt/mimoshim_jtmt.xlsx`
- Decision: Do not implement a speculative replacement. Confirm whether the packaged workbook matches the original Windows network source.

### D10. `pop_check` and `check_emp_sum` restored

- Status: resolved
- Severity: Info
- Original: `emp_current_year.ipynb` cells 22, 26, 62
- Refactored: `baseline/employment_2020.py` `compute_pop_check` / `compute_check_emp_sum`
- Correction: restore preserved; source comment now cites live `emp_current_year.ipynb`
- Evidence: unit check-column tests and Kfar 136-column golden compare

### D11. CBS recompute does not rewrite the packaged cache

- Status: approved architectural difference
- Severity: Low
- Original: skip if packaged cache exists; after recompute, rewrite that packaged file
- Refactored: skip copies the same packaged file into the job cache; recompute writes only the job cache
- Decision: Keep isolated CBS cache behavior. Operators who delete the packaged cache should expect later jobs to recompute until that packaged file is restored.

### D12. Reused job workspace is not wiped

- Status: resolved
- Severity: Low
- Original: `run_current.ipynb` and `run_arab_and_palestinian.ipynb` delete `./Intermediates` contents at the start of each run
- Refactored: `jobs/workspace.create_workspace` now resets a reused `job_id`/`attempt_id` tree after preserving diagnostics
- Difference after correction: retries, including Step Functions and ECS Fargate retries that reuse `attempt_id`, start clean. Published artifacts are not deleted. Previous logs and candidate outputs are kept under `diagnostics/`. Case-aliased roots, reserved `diagnostics` names, and symlinked job directories are rejected.
- Evidence: `tests/isolation/test_workspaces.py`. Kfar rerun of attempt `1` preserved the previous attempt under `/tmp/kfar_oranim_regression/work/kfar_oranim_with_proj/diagnostics/1/`.

## Test evidence

Customer golden regression and synthetic coverage are separate.

### Customer golden regression

Reran both Kfar Oranim jobs after the corrections, then ran:

```bash
pytest tests/golden -m golden \
  --customer-fixture "/Users/elior/Downloads/כפר_אורנים_298/קבצי עבודה/תחזיות_דמוגרפיות" \
  --legacy-outputs /tmp/kfar_oranim_legacy \
  --refactored-outputs /tmp/kfar_oranim_regression \
  --published-root /tmp/kfar_oranim_regression/published \
  --golden-report /tmp/kfar_oranim_regression/work/golden_regression_report.json
```

Result: 17 golden tests passed, including the new `all_zero_row` assertions.

### Local automated suite

`pytest tests` without golden fixture paths: 62 local tests passed; 17 golden tests skipped because the external directories were not supplied.

Covered locally:

- D2 missing-directory versus empty-directory behavior
- D12 clean retry, preserved diagnostics, preserved published artifacts, reserved `diagnostics` names, case-aliased roots, and symlink rejection
- D10 check-column formulas and live-notebook comment
- synthetic packaged-baseline, CBS skip, year-column, and `kollim_factor>0` fixtures

### Docker

Rebuilt `jtmt-forecast:local` from `docker/Dockerfile`.

```bash
docker run --rm jtmt-forecast:local --help
docker run --rm -e JTMT_IN_DOCKER=1 --entrypoint pytest jtmt-forecast:local tests/docker tests/unit tests/spatial tests/isolation
```

Result: help succeeded; 51 container tests passed and 1 case-alias test skipped on the Linux container filesystem.

## Remaining gaps

- Full equivalence is still not claimed.
- Potential, `index_with_poten=1`, `adhoc_with_optional_steps`, 2030/2050, and `kollim_factor>0` have synthetic or source-port coverage only.
- CBS recomputation was not golden-run. Kfar skipped CBS because the packaged cache exists.
- Ad-hoc without a `TAZ_V*` rebuild has a synthetic packaged-baseline test, not a customer golden run.
- Other customer packages were not compared.
- Live S3 publication was not rerun.
- D8 and D9 still need customer confirmation.
- `education.ipynb` remains an offline prep notebook; the live chain reads `education.shp`.

## Readiness assessment

The approved corrections are in place. Kfar Oranim 2040 with TAZ rebuild still matches the original engine, including the 136-column baseline workbook and the `all_zero_row` warning. The missing-directory fallback and reused-workspace leak are closed, including case-aliased roots and reserved diagnostics names on this Darwin volume.

The engine is ready for continued isolated Kfar-style ad-hoc runs with TAZ rebuild, subject to the approved publication gate. It is not ready to be declared fully equivalent to commit `722d2c0` for every workflow or customer package. Remaining customer golden gaps are listed above. D8 and D9 still need customer confirmation.

Do not treat this correction pass as authorization to commit, push, deploy, enable PostGIS, or remove legacy notebooks.
