# Beit Shemesh compatibility assessment

This note records a separate assessment of the Beit Shemesh Lavi customer package. It is not a refactored-engine equivalence result.

Beit Shemesh is outside the verified standard regression scope. The `Beit_Shemesh` branch was not merged. No Beit Shemesh reference profile was added. Production code, business logic, and the standard reference catalog were not changed.

Related standard evidence:

- [REGRESSION_COVERAGE.md](REGRESSION_COVERAGE.md)
- [GOLDEN_REGRESSION_REMAINING_D8CB16D.md](GOLDEN_REGRESSION_REMAINING_D8CB16D.md)
- [SYNC_D8CB16D.md](SYNC_D8CB16D.md)

## Identity

| Item | Value |
| --- | --- |
| Customer package | `/Users/elior/Downloads/OneDrive_1_28-12-2026/בית_שמש_לביא_290` |
| Original branch | `Beit_Shemesh` |
| Original branch commit | `fe03b605e88cd71cecb3a470da34dddcb800d8b1` |
| Isolated worktree | detached checkout of `Beit_Shemesh` |
| Standard oracle | `d8cb16d6bd4114231fb773e0fe31a98a8426ed25` |
| Refactored commit | `d597c60fb6d39579f2e38a197b6072d38181b8cb` |
| Common flags used | `new_taz_made=1`, `index_with_poten=0`, `kollim_factor=0` |

Nitai stated that Beit Shemesh must be executed on the separate `Beit_Shemesh` branch because its baseline datasets differ. The current index filenames confirm the four scenario settings. `file_date` was not supplied and was pinned to the historical output date of each scenario.

| Scenario | `forecast_version` | `v_date` | `target_year` | `file_date` |
| --- | --- | --- | --- | --- |
| Base 2050 | `beit_shemesh_Lavi_base` | `261108` | `2050` | `261108` |
| Full 2050 | `beit_shemesh_Lavi_full` | `261108` | `2050` | `261108` |
| Realistic 2040 | `beit_shemesh_Lavi_realistic` | `261108` | `2040` | `261108` |
| Base 2040 | `beit_shemesh_Lavi_base_2040` | `261126` | `2040` | `261126` |

Current indexes:

- base 2050: `F2050=0`
- full 2050: `F2050=1`
- realistic 2040: `F2040=1`
- base 2040: `F2040=0`

The package also contains later `261112` indexes. Those later files were not used.

## Original branch execution

The isolated `Beit_Shemesh` worktree ran all four scenarios to exit `0`. Each run rebuilt a dated 2020 workbook of 914 rows and 138 columns, including `Shape_Leng` and `Shape_Area`.

The branch has no `project_scenario_checks.py`. No validation reports were produced. That is branch-specific behavior, not a standard-engine result.

The live branch notebook loads:

- `background_files/poly_pumas_v1.shp`
- `background_files/BaseProjections2040_261105_beit_shemesh.csv`
- `background_files/BaseProjections2050_261105_beit_shemesh.csv`
- `background_files/puma2040_beit_shemesh_261105.csv`
- `background_files/puma2050_beit_shemesh_261105.csv`

If a root `TAZ_V*.shp` is present, the branch rebuilds the 2020 workbook. The customer package has `For_approval/Reference_tabels/shp/TAZ_V4_update_bait_shemesh.shp` at that root, so rebuild ran. If no such layer is present, the live notebook falls back to packaged `2020_jtmt_forcast_full_250226.xlsx`. The branch also contains `2020_jtmt_forcast_full_261105_with_beit_shemesh.xlsx`, 914 x 138, but the live notebook does not load that file as the packaged fallback.

macOS execution used only path shims and a pinned `file_date`. Nested Papermill needed a kernel bound to the Beit worktree so it would not reuse the `d8cb16d` oracle root.

## Dataset differences

These files must not be labeled `722d2c0` or `d8cb16d`. Their contents differ from both standard profiles.

| Item | `Beit_Shemesh` `fe03b60` | Standard `d8cb16d` | Standard `722d2c0` |
| --- | --- | --- | --- |
| Ad-hoc PUMA layer | `poly_pumas_v1.shp` | `poly_pumas.shp` | `poly_pumas_v1.shp` |
| BaseProjections 2040 / 2050 | `*_261105_beit_shemesh.csv`, 912 TAZ | `*_241029_jtmt.csv`, 905 TAZ | `*_241029_jtmt.csv`, 905 TAZ |
| PUMA templates | `puma*_beit_shemesh_261105.csv`, 912 TAZ | `puma*_261224.csv`, 905 TAZ | `puma*_fixed.csv`, 905 TAZ |
| Packaged 2020 workbook | `250226` 905 x 136, plus Beit 914 x 138 workbook | `250226` 905 x 136 | `250226` 905 x 136 |
| Checks module | absent | present | present after later notebook history; original `722d2c0` already had checks |

`reference_dataset_version` currently remaps only the ad-hoc PUMA layer and year templates. BaseProjections remain `BaseProjections{year}_241029_jtmt.csv`. Running the Beit Shemesh package on `d8cb16d` or `722d2c0` would load the 905-TAZ standard bases.

The refactored engine was not executed against these packages. A comparison would have required a new reference profile or silent dataset substitution.

## Notebook-level differences versus `d8cb16d`

`main.ipynb` source differs in dataset paths and in later validation:

- Beit Shemesh loads `poly_pumas_v1.shp` and the Beit-specific BaseProjections and PUMA templates.
- `d8cb16d` loads `poly_pumas.shp`, `*_241029_jtmt.csv`, and `puma*_261224.csv`.
- `d8cb16d` adds `project_scenario_checks` and stops on ERROR checks.
- The forecast write is structurally equivalent: Beit Shemesh writes `delete_and_add_by_TAZ(...)` directly; `d8cb16d` assigns that result, writes it, then runs checks.

`create_forecast_basic/current/add_geo_info_and_export.ipynb` also differs: `d8cb16d` prints TAZ with null `pop` and fills those values with `0`. The Beit Shemesh notebook does not.

These are branch and dataset differences. They are not evidence that the current refactored engine already supports Beit Shemesh.

## Historical customer output discrepancies

Fresh original-branch outputs are the Beit Shemesh oracle for this assessment. Historical customer files are supporting evidence only. Current 2020 workbooks, both customer and fresh, store `0` employment on TAZ 8423 and 8424.

| Scenario | Fresh versus historical scenario CSV | Notes |
| --- | --- | --- |
| base 2050 / `261108` | `emp_tot`, `indus`, and `public` differ on TAZ 8423 and 8424 | Current index `F2050=0`; fresh employment is 0. Historical scenario CSV has 4,000 on 8423 and 800 on 8424. Historical approval current employment is 0, with public addition 400 on 8424. |
| full 2050 / `261108` | `emp_tot` differs by 4,000 and 400 | Added offices, commerce, industry, and public match. Historical approval current employment is 4,000 / 400. |
| realistic 2040 / `261108` | `emp_tot` differs by 4,000 and 400 | Same current-employment gap as full. Added employment matches. |
| base 2040 / `261126` | scenario CSV match | Approval still differs: historical current employment 4,000 / 400 and public addition 300 on 8424. Fresh approval current employment and additions are 0. |

Additional historical differences:

- Fresh 2020 workbook versus customer `2020_jtmt_forcast_full_261108_with_taz_changes.xlsx`: 10 `Muni_Heb` newline differences. Other shared columns match.
- Historical 2040 PUMA CSVs versus fresh: `SCHOOLDISTRICT` differs on 98 TAZ. Historical 2050 PUMA CSVs match fresh.
- Historical base scenario employment and historical base approval employment are internally inconsistent.

The source of the historical 4,000 / 400 current employees is not present in the current 2020 workbooks. That source needs customer confirmation before historical Beit totals can be treated as an oracle.

## Can the current refactored engine support these datasets?

Not with the existing supported configuration.

A separate reference profile would be required. Relabeling the Beit files as `722d2c0` or `d8cb16d` would be incorrect. Copying Beit files over the standard catalog would contaminate the verified standard profiles.

A profile alone is not the whole decision. The following still need explicit approval:

1. Catalog keys for Beit Shemesh 2040/2050 BaseProjections and `puma*_beit_shemesh_261105.csv`.
2. Whether ad-hoc PUMA assignment should use `poly_pumas_v1.shp` for this profile.
3. Whether 138-column baseline export is required, including `Shape_Leng` and `Shape_Area`.
4. Whether current checks should run, even though the original Beit Shemesh branch predates them.
5. Whether the `d8cb16d` null-`pop` fill belongs in a Beit Shemesh rebuild path.
6. Confirmation of the historical current-employment source.

Until those decisions are approved, Beit Shemesh support must not be implemented.

## Proposed reference-profile approach

This is a proposal only. It is not implemented.

1. Add a new `reference_dataset_version` identifier whose contents are the Beit Shemesh files, not a remap of `722d2c0` or `d8cb16d`.
2. Bind that identifier to isolated BaseProjections, PUMA templates, and the chosen PUMA layer.
3. Keep the standard `722d2c0` and `d8cb16d` profiles unchanged.
4. Record the effective Beit profile, resolved files, and baseline column schema in job status.
5. Reproduce the four original-branch scenarios first, then compare the refactored engine only after the profile exists and the customer confirms current-employment inputs.
6. Do not merge `Beit_Shemesh` into `refactor/forecast-engine`.

## Reproducibility

Do not copy the customer package or generated forecast artifacts into Git.

1. Create an isolated worktree at `fe03b605e88cd71cecb3a470da34dddcb800d8b1`.
2. Apply only macOS path shims and a pinned `file_date`. Bind nested kernels to that worktree.
3. Copy `בית_שמש_לביא_290/קבצי עבודה/תחזיות_דמוגרפיות` into a clean isolated client directory.
4. Confirm root `TAZ_V4_update_bait_shemesh.shp` is present if the historical rebuild path is required.
5. Run the four scenarios with the settings table above.
6. Compare fresh outputs with historical customer files only as supporting evidence.
7. Do not run the current refactored engine on these packages until a Beit Shemesh profile is approved and added.

## Verdict

The original `Beit_Shemesh` branch can execute the four customer scenarios. Those fresh outputs do not fully match the historical customer files. The current refactored engine cannot support the Beit Shemesh datasets without a new reference profile and an approved implementation plan. Beit Shemesh remains unverified versus the refactored engine.
