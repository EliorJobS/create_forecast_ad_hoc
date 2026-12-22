"""Realization-year application from main.ipynb cell 51."""

from __future__ import annotations

import pandas as pd

from jtmt_forecast.jobs.status import ConfigError

CONVERT_DICT = {
    "add_old_age_home": float,
    "add_aprt": float,
    "Commerce_m2": float,
    "Business_m2": float,
    "Tourism_m2": float,
    "Public_m2": float,
    "Industry_m2": float,
    "emp_Public": float,
    "emp_Education": float,
    "emp_Commerce": float,
    "emp_Business": float,
    "emp_Industry": float,
    "emp_Tourism": float,
    "Classrooms": float,
    "F2025": float,
    "F2030": float,
    "F2035": float,
    "F2040": float,
    "F2045": float,
    "F2050": float,
    "F2050_plus": float,
    "Risk_factor": float,
    "emp_fill_factor": float,
}

YEAR_COLUMNS = {
    2050: ["F2025", "F2030", "F2035", "F2040", "F2045", "F2050"],
    2040: ["F2025", "F2030", "F2035", "F2040"],
    2030: ["F2025", "F2030"],
}


def load_promoters(path):
    promoteres_df = pd.read_excel(path)
    values = {
        "Industry_precent_per_hh": promoteres_df["value"][0],
        "Commerce_precent_per_hh": promoteres_df["value"][1],
        "Business_precent_per_hh": promoteres_df["value"][2],
        "Public_precent_per_hh": promoteres_df["value"][3],
        "Agriculture_precent_per_hh": promoteres_df["value"][4],
        "precent_emp_per_hh": promoteres_df["value"][5],
        "m2_Industry_to_emp": promoteres_df["value"][6],
        "m2_Commerce_Hotel_to_emp": promoteres_df["value"][7],
        "m2_Business_to_emp": promoteres_df["value"][8],
        "m2_Public_to_emp": promoteres_df["value"][9],
        "m2_Agriculture_to_emp": promoteres_df["value"][10],
        "m2_Education_to_emp": promoteres_df["value"][11],
        "m2_Tourism_to_emp": promoteres_df["value"][13],
        "old_age_home_fill": promoteres_df["value"][14],
        "uni_student_dorm_fill": promoteres_df["value"][15],
        "emp_education_per_student": promoteres_df["value"][16],
        "emp_Education_per_uni_student": promoteres_df["value"][17],
        "emp_Education_per_Yeshiva_student": promoteres_df["value"][18],
    }
    values["m2_Commerce_to_emp"] = values["m2_Commerce_Hotel_to_emp"]
    return promoteres_df, values


def apply_realization(index, year, promoters):
    index = index.fillna(0)
    index = index.astype(CONVERT_DICT)
    if year not in YEAR_COLUMNS:
        raise ConfigError("Year must be 2030 or 2040 or 2050.")
    col_to_sum = YEAR_COLUMNS[year]
    index["precent_till_tar_year"] = index[col_to_sum].sum(axis=1)
    index["add_aprt_nominally"] = index["add_aprt"]
    index["add_aprt"] = index["add_aprt"] * index["precent_till_tar_year"] * index["Risk_factor"]
    index["Classrooms_nominally"] = index["Classrooms"]
    index["Classrooms"] = index["Classrooms"] * index["precent_till_tar_year"] * index["Risk_factor"]
    index["add_old_age_home_nominally"] = index["add_old_age_home"]
    index["add_old_age_home"] = (
        index["add_old_age_home"] * index["precent_till_tar_year"] * index["Risk_factor"]
    )
    index["add_uni_students_nominally"] = index["add_uni_students"]
    index["add_uni_students"] = (
        index["add_uni_students"] * index["precent_till_tar_year"] * index["Risk_factor"]
    )
    index["add_uni_dorms_nominally"] = index["add_uni_dorms"]
    index["add_uni_dorms"] = (
        index["add_uni_dorms"] * index["precent_till_tar_year"] * index["Risk_factor"]
    )
    list_category = ["Commerce", "Business", "Industry", "Tourism", "Public"]
    for c in list_category:
        index["{}_m2_nominally".format(c)] = index["{}_m2".format(c)]
        index["{}_m2".format(c)] = (
            index["{}_m2".format(c)]
            * index["Risk_factor"]
            * index["emp_fill_factor"]
            * index["precent_till_tar_year"]
        )
        index["emp_{}_nominally".format(c)] = index["emp_{}".format(c)]
        index["emp_{}".format(c)] = (
            index["emp_{}".format(c)]
            * index["precent_till_tar_year"]
            * index["Risk_factor"]
            * index["emp_fill_factor"]
        )
        index["add_emp_{}".format(c)] = (
            index["emp_{}".format(c)]
            + index["{}_m2".format(c)] / promoters["m2_{}_to_emp".format(c)]
        )
    return index
