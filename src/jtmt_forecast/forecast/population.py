"""Population, household, and labor-force calculations from main.ipynb."""

from __future__ import annotations

from jtmt_forecast.io.gis import load_excel

AGE_COLS = [
    "pop_0",
    "pop_5",
    "pop_10",
    "pop_15",
    "pop_20",
    "pop_25",
    "pop_30",
    "pop_35",
    "pop_40",
    "pop_45",
    "pop_50",
    "pop_55",
    "pop_60",
    "pop_65",
    "pop_70",
    "pop_75up",
]

PIVOT_COLS = [
    "Taz_num",
    "id",
    "add_aprt",
    "add_aprt_nominally",
    "add_old_age_home",
    "add_old_age_home_nominally",
    "add_uni_dorms",
    "add_uni_dorms_nominally",
    "add_uni_students",
    "add_uni_students_nominally",
    "Classrooms",
    "Classrooms_nominally",
    "Commerce_m2",
    "Commerce_m2_nominally",
    "add_emp_Commerce",
    "Tourism_m2",
    "Tourism_m2_nominally",
    "add_emp_Tourism",
    "Business_m2",
    "Business_m2_nominally",
    "add_emp_Business",
    "Public_m2",
    "Public_m2_nominally",
    "add_emp_Public",
    "Industry_m2",
    "Industry_m2_nominally",
    "add_emp_Industry",
]


def merge_index_and_2020(forecast, index, forecast_2020, age_des_types_dir):
    index = index[PIVOT_COLS].pivot_table(index="Taz_num", aggfunc="sum").fillna(0)
    col = [
        "add_aprt",
        "add_uni_dorms",
        "add_emp_Business",
        "add_emp_Commerce",
        "add_emp_Industry",
        "add_emp_Public",
        "add_emp_Tourism",
        "add_uni_students",
        "add_old_age_home",
        "Classrooms",
    ]
    forecast = forecast.merge(index[col], left_index=True, right_index=True, how="left")
    forecast = forecast.fillna(0)
    col = [
        "aprt_20",
        "pop_without_dorms_yeshiva",
        "student",
        "uni_students",
        "student_dorms",
        "student_yeshiva",
        "emp_not_okev",
    ]
    forecast_2020 = forecast_2020.set_index("Taz_num")
    forecast = forecast.merge(forecast_2020[col], left_index=True, right_index=True, how="left")
    forecast["slope"] = 1
    forecast = forecast.rename(
        columns={
            "pop_without_dorms_yeshiva": "pop_without_dorms_yeshiva_20",
            "student": "student_20",
            "uni_students": "uni_students_20",
            "student_dorms": "student_dorms_20",
            "student_yeshiva": "student_yeshiva_and_kollim_20",
            "emp_not_okev": "emp_not_okev_20",
        }
    )
    age_des_types = load_excel(age_des_types_dir, "age_des_types")
    forecast = forecast.merge(age_des_types, on="classification_name", how="left").fillna(0)
    forecast["aprt"] = forecast["aprt_20"] + forecast["add_aprt"]
    forecast["pop_without_dorms_yeshiva"] = forecast["aprt"] * forecast["hh_size"]
    forecast["student_demand_pre"] = (
        forecast["pop_0"] / 5 * 2
        + forecast["pop_5"]
        + forecast["pop_10"]
        + forecast["pop_15"] / 5 * 3
        + forecast["pop_0"] / 5 * 3 * 0.5
    )
    forecast["student_demand"] = forecast["student_demand_pre"] * forecast["pop_without_dorms_yeshiva"]
    forecast[AGE_COLS] = forecast[AGE_COLS].multiply(forecast["pop_without_dorms_yeshiva"], axis="index")
    return forecast


def apply_students_and_yeshiva(forecast, promoters, kollim_factor):
    forecast["student_to_fill_demand"] = forecast["student_demand"] - forecast["student_20"]
    forecast.loc[forecast["student_to_fill_demand"] < 0, "student_to_fill_demand"] = 0
    forecast["student"] = forecast["student_to_fill_demand"] + forecast["student_20"]
    forecast.loc[forecast["Student_by_Classrooms"] == 1, "student"] = forecast["Classrooms"] * 30
    forecast.loc[forecast["Student_by_Classrooms"] == 1, "student"] = forecast["Classrooms"] * 30
    forecast["emp_from_student"] = forecast["student"] / promoters["emp_education_per_student"]
    forecast["student_dorms"] = (
        forecast["add_uni_dorms"] * promoters["uni_student_dorm_fill"] + forecast["student_dorms_20"]
    )
    forecast["uni_students"] = forecast["uni_students_20"] + forecast["add_uni_students"]
    forecast["emp_from_uni_student"] = (
        forecast["uni_students"] * promoters["emp_Education_per_uni_student"]
    )
    forecast["student_yeshiva_and_kollim"] = forecast["student_yeshiva_and_kollim_20"] * 1.15
    if kollim_factor > 0:
        forecast["student_yeshiva_and_kollim"] = forecast["student_yeshiva_and_kollim_20"] + (
            forecast["pop_20"] * 0.8
            + forecast["pop_25"] * 0.65
            + forecast["pop_30"] * 0.30
            + forecast["pop_35"] * 0.30
            + forecast["pop_40"] * 0.30
            + forecast["pop_45"] * 0.20
            + forecast["pop_50"] * 0.20
            + forecast["pop_55"] * 0.20
            + forecast["pop_60"] * 0.20
        ) * 0.5 * kollim_factor
    return forecast


def apply_employment_and_population(forecast, promoters):
    forecast["emp_from_Yeshiva_student"] = (
        forecast["student_yeshiva_and_kollim"] * promoters["emp_Education_per_Yeshiva_student"]
    )
    forecast["emp_Education"] = (
        forecast["emp_from_student"]
        + forecast["emp_from_Yeshiva_student"]
        + forecast["emp_from_uni_student"]
    )
    forecast["Indus"] = forecast["add_emp_Industry"] + forecast["emp_not_okev_20"] * 0.0
    forecast["Com_hotel"] = (
        forecast["add_emp_Commerce"] + forecast["add_emp_Tourism"] + forecast["emp_not_okev_20"] * 0.5
    )
    forecast["Business"] = forecast["add_emp_Business"] + forecast["emp_not_okev_20"] * 0.5
    forecast["agri"] = 0
    forecast["Public"] = forecast["add_emp_Public"]
    forecast["emp_okev"] = forecast["aprt"] * promoters["precent_emp_per_hh"]
    list_category = ["Com_hotel", "Business", "Indus", "Public"]
    list_category_index = ["Commerce", "Business", "Industry", "Public"]
    for c, i in zip(list_category, list_category_index):
        forecast["{}".format(c)] = forecast["{}".format(c)].fillna(0) + forecast["emp_okev"] * promoters[
            "{}_precent_per_hh".format(i)
        ]
    col_to_sum_emp = ["Indus", "Com_hotel", "Business", "Public", "emp_Education", "agri"]
    forecast["total_emp"] = forecast[col_to_sum_emp].sum(axis=1)
    forecast["pop"] = forecast["pop_without_dorms_yeshiva"] + forecast["student_dorms"]
    forecast["pop_20"] = forecast["pop_20"] + forecast["student_dorms"] * 0.6
    forecast["pop_25"] = forecast["pop_25"] + forecast["student_dorms"] * 0.4
    forecast["hh"] = forecast["aprt"] + forecast["student_dorms"] / promoters["uni_student_dorm_fill"]
    forecast["pop"] = forecast["pop"] + forecast["add_old_age_home"] * promoters["old_age_home_fill"]
    forecast["pop_75up"] = (
        forecast["pop_75up"] + forecast["add_old_age_home"] * promoters["old_age_home_fill"]
    )
    forecast["hh"] = forecast["hh"] + forecast["add_old_age_home"]

    pre_woman = 0.5
    pre_man = 1 - pre_woman
    work_age = ["pop_25", "pop_30", "pop_35", "pop_40", "pop_45", "pop_50", "pop_55", "pop_60"]
    under_work_age = ["pop_15", "pop_20"]
    over_work_age = ["pop_65", "pop_70", "pop_75up"]
    forecast["work_age"] = forecast[work_age].sum(axis=1)
    forecast["under_work_age"] = forecast[under_work_age].sum(axis=1)
    forecast["over_work_age"] = forecast[over_work_age].sum(axis=1)

    sector = "U_Orthodox"
    forecast.loc[forecast["main_sector"] == sector, "pop_emp"] = (
        forecast["work_age"] * pre_woman * 0.75 + forecast["work_age"] * pre_man * 0.44
    )
    forecast.loc[forecast["main_sector"] == sector, "pop_emp"] = (
        forecast["pop_emp"]
        + forecast["under_work_age"] * pre_woman * 0.07
        + forecast["under_work_age"] * pre_man * 0.09
    )
    forecast.loc[forecast["main_sector"] == sector, "pop_emp"] = (
        forecast["pop_emp"]
        + forecast["over_work_age"] * pre_woman * 0.05
        + forecast["over_work_age"] * pre_man * 0.09
    )

    sector = "Jewish"
    forecast.loc[forecast["main_sector"] == sector, "pop_emp"] = (
        forecast["work_age"] * pre_woman * 0.84 + forecast["work_age"] * pre_man * 0.87
    )
    forecast.loc[forecast["main_sector"] == sector, "pop_emp"] = (
        forecast["pop_emp"]
        + forecast["under_work_age"] * pre_woman * 0.20
        + forecast["under_work_age"] * pre_man * 0.15
    )
    forecast.loc[forecast["main_sector"] == sector, "pop_emp"] = (
        forecast["pop_emp"]
        + forecast["over_work_age"] * pre_woman * 0.05
        + forecast["over_work_age"] * pre_man * 0.09
    )

    sector = "Arab"
    forecast.loc[forecast["main_sector"] == sector, "pop_emp"] = (
        forecast["work_age"] * pre_woman * 0.23 + forecast["work_age"] * pre_man * 0.78
    )
    forecast.loc[forecast["main_sector"] == sector, "pop_emp"] = (
        forecast["pop_emp"]
        + forecast["under_work_age"] * pre_woman * 0.2
        + forecast["under_work_age"] * pre_man * 0.15
    )
    forecast.loc[forecast["main_sector"] == sector, "pop_emp"] = (
        forecast["pop_emp"]
        + forecast["over_work_age"] * pre_woman * 0.05
        + forecast["over_work_age"] * pre_man * 0.09
    )

    sector = "arabs_behined_seperation_wall"
    forecast.loc[forecast["main_sector"] == sector, "pop_emp"] = (
        forecast["work_age"] * pre_woman * 0.23 + forecast["work_age"] * pre_man * 0.78
    )
    forecast.loc[forecast["main_sector"] == sector, "pop_emp"] = (
        forecast["pop_emp"]
        + forecast["under_work_age"] * pre_woman * 0.2
        + forecast["under_work_age"] * pre_man * 0.15
    )
    forecast.loc[forecast["main_sector"] == sector, "pop_emp"] = (
        forecast["pop_emp"]
        + forecast["over_work_age"] * pre_woman * 0.05
        + forecast["over_work_age"] * pre_man * 0.09
    )

    forecast["pop_emp_employed"] = 0
    forecast.loc[forecast["main_sector"] == "U_Orthodox", "pop_emp_employed"] = forecast["pop_emp"] * 0.95
    forecast.loc[forecast["main_sector"] == "Jewish", "pop_emp_employed"] = forecast["pop_emp"] * 0.96
    arab_sector = ["arabs_behined_seperation_wall", "Arab"]
    forecast.loc[forecast["main_sector"].isin(arab_sector), "pop_emp_employed"] = forecast["pop_emp"] * 0.98

    forecast["hh"] = forecast["hh"] + forecast["student_yeshiva_and_kollim"]
    forecast["pop"] = forecast["pop"] + forecast["student_yeshiva_and_kollim"]
    forecast["pop_15"] = forecast["pop_15"] + forecast["student_yeshiva_and_kollim"] * 0.7
    forecast["pop_20"] = forecast["pop_20"] + forecast["student_yeshiva_and_kollim"] * 0.3
    return forecast
