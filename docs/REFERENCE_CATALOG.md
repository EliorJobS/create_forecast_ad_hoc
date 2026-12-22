# Reference catalog `722d2c0`

Runtime reads these live datasets from a configurable reference root. Duplicate FileGDBs stay in Git; the catalog records the duplicate relationship instead of deleting source files.

Divergent copies that must stay separate:

- `background_files/poly_pumas_v1.shp` (ad-hoc) vs `create_forecast_basic/background_files/poly_pumas.shp` (baseline export)
- `background_files/age_des_types.xlsx` vs `create_forecast_basic/background_files/age_des_types.xlsx`
- `background_files/2020_jtmt_forcast_full_250226.xlsx` (ad-hoc packaged baseline) vs `create_potential_aprt/background_files/2020_jtmt_forcast_full_240226.xlsx` (potential)

Identical duplicates recorded in the catalog:

- `BNTL_2022.gdb` under baseline current and potential
- `MUNI_border.gdb` under root and baseline current

The machine-readable inventory is `jtmt_forecast.reference.catalog.LIVE_DATASETS`.
