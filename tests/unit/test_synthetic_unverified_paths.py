"""Synthetic coverage for paths that have no customer golden fixture.

These tests use deterministic in-memory or temporary fixtures. They are not
customer golden regression coverage and do not prove full equivalence.
"""

from types import SimpleNamespace

import pandas as pd
import pytest

from jtmt_forecast.baseline.cbs_cleanup import run_cbs_cleanup
from jtmt_forecast.forecast.baseline_merge import NEEDED_COLS_20, select_baseline_2020
from jtmt_forecast.forecast.population import apply_students_and_yeshiva
from jtmt_forecast.forecast.realization import YEAR_COLUMNS
from jtmt_forecast.jobs.workspace import create_workspace


def test_year_columns_cover_2030_and_2050():
    assert YEAR_COLUMNS[2030] == ["F2025", "F2030"]
    assert YEAR_COLUMNS[2050][-1] == "F2050"
    assert "F2045" in YEAR_COLUMNS[2050]


def test_kollim_factor_replaces_default_yeshiva_growth():
    forecast = pd.DataFrame(
        [
            {
                "student_demand": 10,
                "student_20": 4,
                "Student_by_Classrooms": 0,
                "Classrooms": 0,
                "add_uni_dorms": 0,
                "student_dorms_20": 0,
                "uni_students_20": 0,
                "add_uni_students": 0,
                "student_yeshiva_and_kollim_20": 10,
                "pop_20": 100,
                "pop_25": 100,
                "pop_30": 100,
                "pop_35": 100,
                "pop_40": 100,
                "pop_45": 100,
                "pop_50": 100,
                "pop_55": 100,
                "pop_60": 100,
            }
        ]
    )
    promoters = {
        "emp_education_per_student": 10,
        "uni_student_dorm_fill": 1,
        "emp_Education_per_uni_student": 0.1,
    }
    defaulted = apply_students_and_yeshiva(forecast.copy(), promoters, 0)
    weighted = apply_students_and_yeshiva(forecast.copy(), promoters, 1)
    assert defaulted.loc[0, "student_yeshiva_and_kollim"] == pytest.approx(11.5)
    expected = 10 + (100 * 0.8 + 100 * 0.65 + 100 * 0.30 * 3 + 100 * 0.20 * 4) * 0.5 * 1
    assert weighted.loc[0, "student_yeshiva_and_kollim"] == pytest.approx(expected)
    assert weighted.loc[0, "student_yeshiva_and_kollim"] != defaulted.loc[0, "student_yeshiva_and_kollim"]


def test_existing_shp_dir_without_taz_v_loads_packaged_baseline(tmp_path):
    shp_dir = tmp_path / "shp"
    shp_dir.mkdir()
    packaged = tmp_path / "2020_jtmt_forcast_full_250226.xlsx"
    row = {col: 1 for col in NEEDED_COLS_20}
    row["Taz_num"] = 11
    pd.DataFrame([row]).to_excel(packaged, index=False)
    catalog = SimpleNamespace(path=lambda key: packaged)
    forecast = pd.DataFrame({"Taz_num": [11, 12]})
    aligned, matching, layer, warning, full = select_baseline_2020(
        forecast, catalog, shp_dir, tmp_path, "261220"
    )
    assert matching == []
    assert layer is None
    assert warning is None
    assert list(aligned["Taz_num"]) == [11, 12]
    assert aligned.loc[aligned["Taz_num"] == 11, "aprt_20"].iloc[0] == 1
    assert aligned.loc[aligned["Taz_num"] == 12, "aprt_20"].iloc[0] == 0
    assert len(full) == 1


def test_cbs_skip_copies_packaged_cache_into_job_workspace(tmp_path):
    packaged = tmp_path / "stat_cbs_jtmt_2020.xlsx"
    pd.DataFrame({"STAT": [1], "pop": [10]}).to_excel(packaged, index=False)
    workspace = create_workspace(tmp_path / "work", "job-a", "1")
    catalog = SimpleNamespace(path=lambda key: packaged)
    paths = SimpleNamespace(cbs_cache_path=workspace.cache / "stat_cbs_jtmt_2020.xlsx")
    out = run_cbs_cleanup(paths, catalog)
    assert paths.cbs_cache_path.exists()
    assert list(out["STAT"]) == [1]
    packaged.unlink()
    assert paths.cbs_cache_path.exists()
