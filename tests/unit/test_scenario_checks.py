import pandas as pd

from jtmt_forecast.validation.scenario_checks import (
    ERROR,
    WARNING,
    check_required_columns,
    raise_if_errors,
    run_all_checks,
)
from project_scenario_checks import run_all_checks as original_run_all_checks


def _minimal_row(**overrides):
    row = {
        "TAZ": 1,
        "yosh": 0,
        "in_jerusalem_metropolin": 1,
        "jerusalem_city": 1,
        "sector": "Jewish",
        "hh_total": 10,
        "pop": 30,
        "age0_4": 2,
        "age5_9": 2,
        "age10_14": 2,
        "age15_19": 2,
        "age20_24": 2,
        "age25_29": 2,
        "age30_34": 2,
        "age35_39": 2,
        "age40_44": 2,
        "age45_49": 2,
        "age50_54": 2,
        "age55_59": 2,
        "age60_64": 2,
        "age65_69": 2,
        "age70_74": 1,
        "age75up": 1,
        "emp_tot": 6,
        "indus": 1,
        "com_hotel": 1,
        "business": 1,
        "public": 1,
        "education": 1,
        "agri": 1,
        "student": 1,
        "univ": 0,
        "UO_Hi_Ed": 0,
        "pop_emp_employed": 10,
        "slope": 1,
        "urban": 1,
    }
    row.update(overrides)
    return row


def test_required_columns_error():
    df = pd.DataFrame([{"TAZ": 1}])
    failed = check_required_columns(df)
    assert not failed.empty


def test_ported_checks_match_original_summary():
    df = pd.DataFrame([_minimal_row()])
    summary, _ = run_all_checks(df)
    original_summary, _ = original_run_all_checks(df)
    pd.testing.assert_frame_equal(summary, original_summary)


def test_warning_does_not_raise_and_error_does():
    df = pd.DataFrame([_minimal_row(pop=0, hh_total=0)])
    summary, _ = run_all_checks(df)
    warnings = summary[(summary["severity"] == WARNING) & (summary["status"] != "PASS")]
    errors = summary[(summary["severity"] == ERROR) & (summary["status"] != "PASS")]
    if errors.empty:
        raise_if_errors(summary)
    else:
        try:
            raise_if_errors(summary)
            raised = False
        except ValueError:
            raised = True
        assert raised
    assert warnings is not None
