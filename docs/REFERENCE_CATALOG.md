# Reference catalog

Runtime reads live datasets from a configurable reference root. Duplicate FileGDBs stay in Git; the catalog records the duplicate relationship instead of deleting source files.

`reference_dataset_version` selects the ad-hoc PUMA layer and PUMA templates actually used at runtime:

- `722d2c0`: `background_files/poly_pumas_v1.shp` and `puma{2030,2040,2050}_fixed.csv`
- `d8cb16d` (default): `background_files/poly_pumas.shp` and `puma{2030,2040,2050}_261224.csv`

An older version identifier does not resolve to the newer files. Unknown versions are rejected. Baseline export still uses `create_forecast_basic/background_files/poly_pumas.shp` for both versions.

Beit Shemesh datasets are not a supported `reference_dataset_version`. They differ from both `722d2c0` and `d8cb16d` and must not be labeled as either version. See [BEIT_SHEMESH_COMPATIBILITY.md](BEIT_SHEMESH_COMPATIBILITY.md).

Divergent copies that must stay separate:

- Ad-hoc PUMA layer vs `create_forecast_basic/background_files/poly_pumas.shp` (baseline export)
- `background_files/poly_pumas_v1.shp` is retained for `722d2c0` and historical comparison
- `background_files/puma*_fixed.csv` is retained for `722d2c0` and historical comparison
- `background_files/age_des_types.xlsx` vs `create_forecast_basic/background_files/age_des_types.xlsx`
- `background_files/2020_jtmt_forcast_full_250226.xlsx` (ad-hoc packaged baseline) vs `create_potential_aprt/background_files/2020_jtmt_forcast_full_240226.xlsx` (potential)

Identical duplicates recorded in the catalog:

- `BNTL_2022.gdb` under baseline current and potential
- `MUNI_border.gdb` under root and baseline current

The machine-readable inventory is `jtmt_forecast.reference.catalog.LIVE_DATASETS`. Version remaps are `VERSIONED_DATASET_PATHS`.
