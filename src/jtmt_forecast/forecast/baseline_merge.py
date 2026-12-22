"""2020 baseline selection and column fallbacks from main.ipynb cells 35-37."""

from __future__ import annotations

import pandas as pd

from jtmt_forecast.forecast.helpers import find_geographic_layers, load_packaged_2020
from jtmt_forecast.io.gis import load_excel
from jtmt_forecast.validation.inputs import validate_layer


NEEDED_COLS_20 = [
    "Taz_num",
    "aprt_20",
    "pop_without_dorms_yeshiva",
    "student",
    "uni_students",
    "student_dorms",
    "student_yeshiva",
    "emp_not_okev",
]


def find_taz_rebuild_layers(shp_dir):
    matching_files = find_geographic_layers(shp_dir, "TAZ_V", ".shp")
    warning = None
    if len(matching_files) > 1:
        warning = {
            "code": "multiple_taz_v_layers",
            "selected": matching_files[0],
            "candidates": matching_files,
        }
    return matching_files, warning


def normalize_2020_columns(forecast_2020):
    forecast_2020 = forecast_2020.copy()
    forecast_2020["uni_students"] = forecast_2020.get("uni_students", forecast_2020.get("univ", 0))
    forecast_2020["student_yeshiva"] = forecast_2020.get(
        "student_yeshiva", forecast_2020.get("student_yeshiva_and_kollim", 0)
    )
    return forecast_2020


def align_2020_to_forecast(forecast, forecast_2020):
    forecast_2020 = normalize_2020_columns(forecast_2020)
    return pd.merge(
        forecast[["Taz_num"]].reset_index(drop=True),
        forecast_2020[NEEDED_COLS_20],
        how="left",
        on="Taz_num",
    ).fillna(0)


def select_baseline_2020(forecast, catalog, shp_dir, output_folder_path, file_date, rebuilt_path=None):
    matching_files, warning = find_taz_rebuild_layers(shp_dir)
    if matching_files:
        new_layer_path = matching_files[0]
        validate_layer(new_layer_path)
        if rebuilt_path is None:
            rebuilt_path = output_folder_path / f"2020_jtmt_forcast_full_{file_date}_with_taz_changes.xlsx"
        forecast_2020 = load_excel(rebuilt_path.parent, rebuilt_path.stem)
        aligned = align_2020_to_forecast(forecast, forecast_2020)
        return aligned, matching_files, new_layer_path, warning, forecast_2020
    forecast_2020_full = load_packaged_2020(catalog.path("adhoc.forecast_2020").parent)
    aligned = align_2020_to_forecast(forecast, forecast_2020_full)
    return aligned, matching_files, None, warning, forecast_2020_full
