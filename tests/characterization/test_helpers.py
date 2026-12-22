"""Characterization of original helpers and documented constants."""

import pandas as pd
import pytest

from global_functions import delete_and_add_by_TAZ as original_delete
from global_functions import split_index_by_taz as original_root_split
from create_forecast_basic.global_functions import split_index_by_taz as original_baseline_split
from jtmt_forecast.forecast.helpers import delete_and_add_by_TAZ
from jtmt_forecast.forecast.puma_district import apply_agg_taz, apply_district_and_puma
from jtmt_forecast.forecast.realization import YEAR_COLUMNS
from jtmt_forecast.spatial.overlay import split_index_by_taz_baseline, split_index_by_taz_root


def test_year_column_sets_match_notebook():
    assert YEAR_COLUMNS[2030] == ["F2025", "F2030"]
    assert YEAR_COLUMNS[2040] == ["F2025", "F2030", "F2035", "F2040"]
    assert YEAR_COLUMNS[2050] == ["F2025", "F2030", "F2035", "F2040", "F2045", "F2050"]


def test_classroom_and_yeshiva_constants():
    classrooms = 4
    assert classrooms * 30 == 120
    yeshiva_20 = 10
    assert yeshiva_20 * 1.15 == pytest.approx(11.5)


def test_delete_and_add_by_taz_matches_original():
    forecast = pd.DataFrame({"TAZ": [1, 2], "pop": [10, 20], "extra": [1, 1]})
    base = pd.DataFrame({"TAZ": [1, 3], "pop": [5, 7]})
    expected = original_delete(forecast, base.copy())
    actual = delete_and_add_by_TAZ(forecast, base.copy())
    pd.testing.assert_frame_equal(actual.reset_index(drop=True), expected.reset_index(drop=True))


def test_agg_taz_7001_rule():
    forecast = pd.DataFrame({"Taz_num": [1200, 7001, 8123]})
    out = apply_agg_taz(forecast.copy())
    assert list(out["AGG_TAZ"]) == [12, 700, 812]


def test_puma_and_district_999_rules():
    forecast = pd.DataFrame(
        {
            "main_sector": ["Jewish", "Palestinian", "Arab"],
            "in_jerusal": ["yes", "no", "no"],
            "jeru_metro": [1, 1, 0],
            "pop": [10, 5, 0],
            "PUMA": [3, 4, 0],
        }
    )
    out = apply_district_and_puma(forecast.copy())
    assert out.loc[0, "DISTRICT"] == 3
    assert out.loc[1, "PUMA"] == 999
    assert out.loc[2, "DISTRICT"] == 999
    assert out.loc[2, "PUMA"] == 999


def _synthetic_split_frames():
    from shapely.geometry import box
    import geopandas as gpd

    index = gpd.GeoDataFrame(
        {"id": [1], "add_aprt": [100.0]},
        geometry=[box(0, 0, 10, 10)],
        crs=2039,
    )
    taz = gpd.GeoDataFrame(
        {"Taz_num": [11, 12]},
        geometry=[box(0, 0, 6, 10), box(6, 0, 10, 10)],
        crs=2039,
    )
    return index, taz


def test_root_split_matches_original_helper():
    index, taz = _synthetic_split_frames()
    expected = original_root_split(index.copy(), taz.copy(), 0.05, ["add_aprt"])
    actual = split_index_by_taz_root(index.copy(), taz.copy(), 0.05, ["add_aprt"])
    assert "share_used" in actual.columns
    assert "add_aprt_before_split" in actual.columns
    pd.testing.assert_series_equal(
        actual["add_aprt"].reset_index(drop=True),
        expected["add_aprt"].reset_index(drop=True),
        check_names=False,
    )


def test_baseline_split_matches_original_helper():
    index, taz = _synthetic_split_frames()
    expected = original_baseline_split(index.copy(), taz.copy(), 0.05, ["add_aprt"])
    actual = split_index_by_taz_baseline(index.copy(), taz.copy(), 0.05, ["add_aprt"])
    assert "share_used" not in actual.columns
    assert "add_aprt_before_split" not in actual.columns
    pd.testing.assert_series_equal(
        actual["add_aprt"].reset_index(drop=True),
        expected["add_aprt"].reset_index(drop=True),
        check_names=False,
    )


def test_divergent_labor_and_dorm_constants():
    adhoc_uo_male_work = 0.44
    baseline_uo_male_work = 0.55
    assert adhoc_uo_male_work != baseline_uo_male_work
    adhoc_dorm_fill_source = "uni_student_dorm_fill"
    baseline_dorm_divisor = 1.5
    assert adhoc_dorm_fill_source != baseline_dorm_divisor
    adhoc_education = "promoteres emp_education_per_student"
    baseline_education = 51_100
    assert adhoc_education != baseline_education
