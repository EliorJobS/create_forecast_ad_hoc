from pathlib import Path

LIVE_NOTEBOOKS = [
    "main.ipynb",
    "create_forecast_basic/run_basic.ipynb",
    "create_forecast_basic/current/run_current.ipynb",
    "create_forecast_basic/current/fix_cbs_data_230717.ipynb",
    "create_forecast_basic/current/from_sa_cbs_to_ta_jtmt.ipynb",
    "create_forecast_basic/current/create_gov_student_num_by_muni.ipynb",
    "create_forecast_basic/current/prepare_students.ipynb",
    "create_forecast_basic/current/students_current_year.ipynb",
    "create_forecast_basic/current/emp_current_year.ipynb",
    "create_forecast_basic/current/add_geo_info_and_export.ipynb",
    "create_forecast_basic/arab_and_palestinian/run_arab_and_palestinian.ipynb",
    "create_forecast_basic/arab_and_palestinian/palestinian_from_demo_230622.ipynb",
    "create_forecast_basic/arab_and_palestinian/arab_growth_till_2050_from_demo_230618.ipynb",
    "create_forecast_basic/arab_and_palestinian/230709_arab_growth_vs_kibolt.ipynb",
    "create_potential_aprt/create_potential_aprt.ipynb",
]


def test_live_notebooks_remain_in_place(repo_root):
    missing = [name for name in LIVE_NOTEBOOKS if not (repo_root / name).exists()]
    assert missing == []


def test_original_helpers_remain_oracle(repo_root):
    assert (repo_root / "global_functions.py").exists()
    assert (repo_root / "project_scenario_checks.py").exists()
    assert (repo_root / "create_forecast_basic" / "global_functions.py").exists()
