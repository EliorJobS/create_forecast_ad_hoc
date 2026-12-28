"""Legacy 2020 baseline check columns: formulas, insertion points, and schema."""

import pandas as pd

from jtmt_forecast.baseline.employment_2020 import (
    EMP_CHECK_COLS,
    POP_CHECK_COLS,
    compute_check_emp_sum,
    compute_pop_check,
)
from tests.golden.compare import BASELINE_2020_COLUMNS


def test_employment_comment_cites_live_notebook(repo_root):
    source = (repo_root / "src/jtmt_forecast/baseline/employment_2020.py").read_text(encoding="utf-8")
    assert "emp_current_year.ipynb" in source
    assert "emp_current_year_with_split_by_bld.ipynb" not in source


def test_baseline_schema_has_136_columns_in_legacy_order():
    assert len(BASELINE_2020_COLUMNS) == 136
    assert BASELINE_2020_COLUMNS.index("pop_check") == 118
    assert BASELINE_2020_COLUMNS[117] == "pop_25_just_from_aprt"
    assert BASELINE_2020_COLUMNS[119] == "pop_15_just_from_aprt"
    assert BASELINE_2020_COLUMNS.index("check_emp_sum") == 131
    assert BASELINE_2020_COLUMNS[130] == "total_emp"
    assert BASELINE_2020_COLUMNS[132] == "hh"


def test_pop_check_matches_legacy_round_of_age_sum_minus_pop():
    row = {col: 1.4 for col in POP_CHECK_COLS}
    row["pop"] = 20.0
    taz = pd.DataFrame([row])
    expected = round(taz[POP_CHECK_COLS].sum(axis=1) - taz["pop"])
    actual = compute_pop_check(taz)
    pd.testing.assert_series_equal(actual, expected, check_names=False)
    assert actual.iloc[0] == 2


def test_pop_check_is_not_recomputed_after_later_pop_updates():
    row = {col: 1.0 for col in POP_CHECK_COLS}
    row["pop"] = 16.0
    taz = pd.DataFrame([row])
    taz["pop_check"] = compute_pop_check(taz)
    taz["pop"] = taz["pop"] + 5
    assert taz["pop_check"].iloc[0] == 0
    recomputed = compute_pop_check(taz)
    assert recomputed.iloc[0] != taz["pop_check"].iloc[0]


def test_check_emp_sum_matches_legacy_sector_minus_okev_totals():
    taz = pd.DataFrame(
        [
            {
                "Indus": 1.5,
                "Com_hotel": 2.5,
                "Business": 3.0,
                "Public": 4.0,
                "agri": 0.5,
                "emp_Education": 9.0,
                "emp_not_okev": 7.0,
                "emp_okev": 4.5,
            }
        ]
    )
    expected = taz[EMP_CHECK_COLS].sum(axis=1) - (taz["emp_not_okev"] + taz["emp_okev"])
    actual = compute_check_emp_sum(taz)
    pd.testing.assert_series_equal(actual, expected, check_names=False)
    assert actual.iloc[0] == 0
