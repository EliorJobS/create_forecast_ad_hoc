"""2020 employment. Labor-force rates and dorm divisor 1.5 stay distinct from ad-hoc."""

from __future__ import annotations

import geopandas as gpd

from jtmt_forecast.baseline.students_current_year import run_students_current_year
from jtmt_forecast.io.gis import drop_geo, load_excel, load_gdb, load_shp

# Column lists and formulas match live emp_current_year.ipynb.
POP_CHECK_COLS = [
    "pop_0",
    "pop_10",
    "pop_15",
    "pop_20",
    "pop_25",
    "pop_30",
    "pop_35",
    "pop_40",
    "pop_45",
    "pop_5",
    "pop_50",
    "pop_55",
    "pop_60",
    "pop_65",
    "pop_70",
    "pop_75up",
]
EMP_CHECK_COLS = ["Indus", "Com_hotel", "Business", "Public", "agri"]


def compute_pop_check(taz):
    """Legacy pop_check: round(sum(age bands) - pop)."""
    return round(taz[POP_CHECK_COLS].sum(axis=1) - taz["pop"])


def compute_check_emp_sum(taz):
    """Legacy check_emp_sum: sector employment minus (emp_not_okev + emp_okev)."""
    return taz[EMP_CHECK_COLS].sum(axis=1) - (taz["emp_not_okev"] + taz["emp_okev"])


def run_employment_2020(paths):
    taz = run_students_current_year(paths)
    if "Taz_num" not in taz.columns:
        taz = taz.reset_index()
    EMP_kibolet = load_gdb(paths.basic_bg / "EMP_KIBOLET.gdb", "EMP_kibolet")
    EMP_kibolet = EMP_kibolet.fillna(0)
    EMP_kibolet["emp_without_palestin"] = EMP_kibolet["kayim_emp"] - EMP_kibolet["Palestinians"]
    emp_without_palestin_not_okev = EMP_kibolet["emp_without_palestin"].sum().item()
    emp_Education = taz.query('main_secto!="Palestinian"')["emp_Education"].sum().item()

    student_dorms = load_shp(paths.current_bg / "student_dorms.shp")
    taz_with_pop = load_excel(paths.current_intermediates, "taz_with_pop_info")
    col_needed = [
        "Taz_num",
        "aprt_20",
        "pop",
        "pop_0",
        "pop_10",
        "pop_15",
        "pop_20",
        "pop_25",
        "pop_30",
        "pop_35",
        "pop_40",
        "pop_45",
        "pop_5",
        "pop_50",
        "pop_55",
        "pop_60",
        "pop_65",
        "pop_70",
        "pop_75up",
        "hh_size",
    ]
    taz = taz.merge(taz_with_pop[col_needed], on="Taz_num", how="left")
    taz = taz.set_index("Taz_num")
    taz["student_dorms"] = gpd.sjoin(taz[["geometry"]].reset_index(), student_dorms)[
        ["Taz_num", "student_nu"]
    ].pivot_table(index="Taz_num", aggfunc="sum")
    taz = taz.fillna(0)
    taz["pop_without_dorms_yeshiva"] = taz["pop"]
    taz["pop"] = taz["pop"] + taz["student_dorms"]
    taz["pop_20_just_from_aprt"] = taz["pop_20"]
    taz["pop_25_just_from_aprt"] = taz["pop_25"]
    taz["pop_20"] = taz["pop_20"] + taz["student_dorms"] * 0.6
    taz["pop_25"] = taz["pop_25"] + taz["student_dorms"] * 0.4
    taz["pop_check"] = compute_pop_check(taz)

    taz["pop_15_just_from_aprt"] = taz["pop_15"]
    taz.loc[taz["main_secto"] == "U_Orthodox", "pop"] = taz["pop"] + taz["yeshiva_dorms_pop_sum"]
    taz.loc[taz["main_secto"] == "U_Orthodox", "pop_15"] = taz["pop_15"] + taz["yeshiva_dorms_pop_15"]
    taz.loc[taz["main_secto"] == "U_Orthodox", "pop_20"] = taz["pop_20"] + taz["yeshiva_dorms_pop_20"]
    taz.loc[taz["main_secto"] == "U_Orthodox", "pop_25"] = taz["pop_25"] + taz["yeshiva_dorms_pop_25"]
    taz["pop_check"] = compute_pop_check(taz)

    pre_woman = 0.5
    pre_man = 1 - pre_woman
    work_age = ["pop_25", "pop_30", "pop_35", "pop_40", "pop_45", "pop_50", "pop_55", "pop_60"]
    under_work_age = ["pop_15", "pop_20"]
    over_work_age = ["pop_65", "pop_70", "pop_75up"]
    taz["work_age"] = taz[work_age].sum(axis=1)
    taz["under_work_age"] = taz[under_work_age].sum(axis=1)
    taz["over_work_age"] = taz[over_work_age].sum(axis=1)

    sector = "U_Orthodox"
    taz.loc[taz["main_secto"] == sector, "pop_emp"] = (
        taz["work_age"] * pre_woman * 0.75 + taz["work_age"] * pre_man * 0.55
    )
    taz.loc[taz["main_secto"] == sector, "pop_emp"] = (
        taz["pop_emp"] + taz["under_work_age"] * pre_woman * 0.07 + taz["under_work_age"] * pre_man * 0.09
    )
    taz.loc[taz["main_secto"] == sector, "pop_emp"] = (
        taz["pop_emp"] + taz["over_work_age"] * pre_woman * 0.05 + taz["over_work_age"] * pre_man * 0.09
    )
    sector = "Jewish"
    taz.loc[taz["main_secto"] == sector, "pop_emp"] = (
        taz["work_age"] * pre_woman * 0.9 + taz["work_age"] * pre_man * 0.92
    )
    taz.loc[taz["main_secto"] == sector, "pop_emp"] = (
        taz["pop_emp"] + taz["under_work_age"] * pre_woman * 0.20 + taz["under_work_age"] * pre_man * 0.15
    )
    taz.loc[taz["main_secto"] == sector, "pop_emp"] = (
        taz["pop_emp"] + taz["over_work_age"] * pre_woman * 0.2 + taz["over_work_age"] * pre_man * 0.15
    )
    sector = "Arab"
    taz.loc[taz["main_secto"] == sector, "pop_emp"] = (
        taz["work_age"] * pre_woman * 0.25 + taz["work_age"] * pre_man * 0.7
    )
    taz.loc[taz["main_secto"] == sector, "pop_emp"] = (
        taz["pop_emp"] + taz["under_work_age"] * pre_woman * 0.2 + taz["under_work_age"] * pre_man * 0.15
    )
    taz.loc[taz["main_secto"] == sector, "pop_emp"] = (
        taz["pop_emp"] + taz["over_work_age"] * pre_woman * 0.05 + taz["over_work_age"] * pre_man * 0.09
    )
    sector = "arabs_behined_seperation_wall"
    taz.loc[taz["main_secto"] == sector, "pop_emp"] = (
        taz["work_age"] * pre_woman * 0.25 + taz["work_age"] * pre_man * 0.7
    )
    taz.loc[taz["main_secto"] == sector, "pop_emp"] = (
        taz["pop_emp"] + taz["under_work_age"] * pre_woman * 0.2 + taz["under_work_age"] * pre_man * 0.15
    )
    taz.loc[taz["main_secto"] == sector, "pop_emp"] = (
        taz["pop_emp"] + taz["over_work_age"] * pre_woman * 0.05 + taz["over_work_age"] * pre_man * 0.09
    )

    taz["pop_emp_employed"] = 0
    taz.loc[taz["main_secto"] == "U_Orthodox", "pop_emp_employed"] = taz["pop_emp"] * 0.97
    taz.loc[taz["main_secto"] == "Jewish", "pop_emp_employed"] = taz["pop_emp"] * 0.98
    taz.loc[taz["jew"] == 0, "pop_emp_employed"] = taz["pop_emp"] * 0.95

    taz["pop_emp_employed_out_of_jtmt_area"] = taz["pop_emp_employed"] * taz["commuting"]
    emp_left_jtmt_area = taz["pop_emp_employed_out_of_jtmt_area"].sum().item()
    emp_from_jtmt_area = taz["pop_emp_employed"].sum().item() - emp_left_jtmt_area
    emp_in_jtmt_area = emp_from_jtmt_area * 1.07
    emp_in_jtmt_area_without_mobile = emp_in_jtmt_area * 0.95
    emp_okev = emp_in_jtmt_area_without_mobile - emp_Education - emp_without_palestin_not_okev

    EMP_kibolet["geometry_buff"] = EMP_kibolet.buffer(250)
    EMP_buffer = EMP_kibolet.set_geometry("geometry_buff").query("kayim_emp>0 & effects_okev==1")
    EMP_buffer = EMP_buffer.dissolve()[["geometry_buff"]]
    taz["taz_area"] = taz.area
    emp_buffer_taz = gpd.overlay(EMP_buffer, taz.reset_index())
    emp_buffer_taz["emp_samll_area"] = emp_buffer_taz.area
    emp_buffer_taz["emp_pre_from_taz"] = emp_buffer_taz["emp_samll_area"] / emp_buffer_taz["taz_area"]
    taz_num_no_need_okev = emp_buffer_taz.loc[emp_buffer_taz["emp_pre_from_taz"] > 0.4].Taz_num.to_list()
    taz["okev"] = 0
    taz.loc[
        (~taz.index.isin(taz_num_no_need_okev)) & (taz["pop"] > 0) & (taz["main_secto"] != "Palestinian"),
        "okev",
    ] = 1
    taz.loc[taz["main_secto"] == "arabs_behined_seperation_wall", "okev"] = 1
    taz["emp_okev"] = 0
    taz.loc[(taz["jew"] == 0) & (taz["okev"] == 1), "emp_okev"] = taz["aprt_20"] * 0.3
    taz.loc[(taz["main_secto"] == "U_Orthodox") & (taz["okev"] == 1), "emp_okev"] = taz["aprt_20"] * 0.3
    taz.loc[(taz["main_secto"] == "Jewish") & (taz["okev"] == 1), "emp_okev"] = taz["aprt_20"] * 0.2

    EMP_kibolet["emp_area"] = EMP_kibolet.area
    EMP_kibolet["ID"] = EMP_kibolet.index
    EMP_kibolet_by_taz = gpd.overlay(taz.reset_index()[["Taz_num", "taz_area", "geometry"]], EMP_kibolet)
    EMP_kibolet_by_taz["small_area"] = EMP_kibolet_by_taz.area
    EMP_kibolet_by_taz["pre_small_area_emp"] = EMP_kibolet_by_taz["small_area"] / EMP_kibolet_by_taz["emp_area"]
    EMP_kibolet_by_taz["pre_small_area_taz"] = EMP_kibolet_by_taz["small_area"] / EMP_kibolet_by_taz["taz_area"]
    EMP_kibolet_by_taz = EMP_kibolet_by_taz.query("(pre_small_area_taz >0.7) | (pre_small_area_emp >0.1)").drop(
        columns="geometry_buff"
    )
    EMP_kibolet_by_taz = EMP_kibolet_by_taz.set_index("ID")
    EMP_kibolet_by_taz["id_area_for_pre"] = EMP_kibolet_by_taz.reset_index().groupby(by="ID")["small_area"].sum()
    EMP_kibolet_by_taz["prec_from_id"] = EMP_kibolet_by_taz["small_area"] / EMP_kibolet_by_taz["id_area_for_pre"]
    pre_for_dis_emp_by_taz_v3 = load_excel(paths.current_bg, "pre_for_dis_emp_by_taz_v3")
    EMP_kibolet_by_taz = EMP_kibolet_by_taz.merge(
        pre_for_dis_emp_by_taz_v3[["Taz_num", "pre_dis_emp"]], on="Taz_num", how="left"
    ).fillna(0)
    EMP_kibolet_by_taz.loc[
        EMP_kibolet_by_taz["name"].isin(list(pre_for_dis_emp_by_taz_v3["name"])), "prec_from_id"
    ] = 0
    EMP_kibolet_by_taz["emp_without_palestin_in_taz"] = (
        EMP_kibolet_by_taz["emp_without_palestin"] * EMP_kibolet_by_taz["prec_from_id"]
    )
    EMP_kibolet_by_taz.loc[
        EMP_kibolet_by_taz["name"].isin(list(pre_for_dis_emp_by_taz_v3["name"])),
        "emp_without_palestin_in_taz",
    ] = EMP_kibolet_by_taz["emp_without_palestin"] * EMP_kibolet_by_taz["pre_dis_emp"]
    taz["emp_not_okev"] = drop_geo(EMP_kibolet_by_taz).pivot_table(index="Taz_num", aggfunc="sum")[
        ["emp_without_palestin_in_taz"]
    ]
    taz = taz.fillna(0)
    taz["total_emp"] = taz["emp_not_okev"] + taz["emp_okev"] + taz["emp_Education"]
    col = EMP_CHECK_COLS
    for i in col:
        taz["{}".format(i)] = taz["{}".format(i)] * (taz["emp_not_okev"] + taz["emp_okev"])
    taz["check_emp_sum"] = compute_check_emp_sum(taz)
    taz["hh"] = taz["aprt_20"] + taz["student_dorms"] / 1.5
    taz["hh"] = taz["hh"] + taz["yeshiva_dorms_pop_sum"]
    taz.loc[taz["main_secto"] != "U_Orthodox", "pop"] = taz["pop"] + taz["yeshiva_dorms_pop_sum"]
    taz.loc[taz["main_secto"] != "U_Orthodox", "pop_15"] = taz["pop_15"] + taz["yeshiva_dorms_pop_15"]
    taz.loc[taz["main_secto"] != "U_Orthodox", "pop_20"] = taz["pop_20"] + taz["yeshiva_dorms_pop_20"]
    taz.loc[taz["main_secto"] != "U_Orthodox", "pop_25"] = taz["pop_25"] + taz["yeshiva_dorms_pop_25"]

    taz_demo_pls_2020 = load_excel(paths.arab_intermediates, "taz_demo_pls_2020_and_pre_growth_till_2050")[
        ["Taz_num", "pop_2020"]
    ].set_index("Taz_num")
    taz.loc[taz["main_secto"] == "Palestinian", "pop"] = taz["pop"] + taz_demo_pls_2020["pop_2020"]
    taz.to_excel(paths.current_intermediates / "taz_before_add_geo.xlsx")
    return taz
