import pandas as pd

from jtmt_forecast.forecast.realization import apply_realization


def test_realization_2030_uses_f2025_f2030_only():
    index = pd.DataFrame(
        {
            "add_old_age_home": [0],
            "add_aprt": [100.0],
            "Commerce_m2": [0.0],
            "Business_m2": [0.0],
            "Tourism_m2": [0.0],
            "Public_m2": [0.0],
            "Industry_m2": [0.0],
            "emp_Public": [0.0],
            "emp_Education": [0.0],
            "emp_Commerce": [0.0],
            "emp_Business": [0.0],
            "emp_Industry": [0.0],
            "emp_Tourism": [0.0],
            "Classrooms": [2.0],
            "F2025": [0.2],
            "F2030": [0.3],
            "F2035": [0.9],
            "F2040": [0.9],
            "F2045": [0.9],
            "F2050": [0.9],
            "F2050_plus": [0.0],
            "Risk_factor": [1.0],
            "emp_fill_factor": [1.0],
            "add_uni_students": [0.0],
            "add_uni_dorms": [0.0],
        }
    )
    promoters = {
        "m2_Commerce_to_emp": 1,
        "m2_Business_to_emp": 1,
        "m2_Industry_to_emp": 1,
        "m2_Tourism_to_emp": 1,
        "m2_Public_to_emp": 1,
    }
    out = apply_realization(index, 2030, promoters)
    assert out.loc[0, "precent_till_tar_year"] == 0.5
    assert out.loc[0, "add_aprt"] == 50.0
    assert out.loc[0, "Classrooms"] == 1.0
