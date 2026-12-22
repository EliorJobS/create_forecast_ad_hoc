"""Prepare government students by TAZ. From prepare_students.ipynb."""

from __future__ import annotations

import geopandas as gpd

from jtmt_forecast.io.gis import drop_geo, load_excel, load_shp


def run_prepare_students(paths):
    col = ["sector", "geometry", "ele_stu", "mid_stu", "high_stu"]
    shcl = load_shp(paths.current_bg / "education.shp")[col]
    taz = load_shp(paths.new_layer_path)
    taz["sector_for_students"] = taz["main_secto"]
    sector_of_arabs = ["arabs_behined_seperation_wall", "Arab"]
    taz.loc[taz["main_secto"].isin(sector_of_arabs), "sector_for_students"] = "arab"
    taz_without_palestinian = taz.loc[taz["main_secto"] != "Palestinian"]
    shcl_with_taz = gpd.sjoin(taz_without_palestinian, shcl).drop(columns="geometry")
    old_col = ["ele_stu", "mid_stu", "high_stu"]
    shcl_with_taz_arab = shcl_with_taz.loc[shcl_with_taz["sector"] == 1].pivot_table(
        index="Taz_num", aggfunc="sum"
    )[old_col]
    shcl_with_taz_arab.columns = ["ARA1", "ARA2", "ARA3"]
    shcl_with_taz_hardi = shcl_with_taz.loc[shcl_with_taz["sector"] == 2].pivot_table(
        index="Taz_num", aggfunc="sum"
    )[old_col]
    shcl_with_taz_hardi.columns = ["UOA1", "UOA2", "UOA3"]
    shcl_with_taz_Jewish = shcl_with_taz.loc[shcl_with_taz["sector"] == 3].pivot_table(
        index="Taz_num", aggfunc="sum"
    )[old_col]
    shcl_with_taz_Jewish.columns = ["SEA1", "SEA2", "SEA3"]
    taz_students = (
        taz.merge(shcl_with_taz_Jewish.reset_index(), on="Taz_num", how="left")
        .merge(shcl_with_taz_hardi.reset_index(), on="Taz_num", how="left")
        .merge(shcl_with_taz_arab.reset_index(), on="Taz_num", how="left")
    )
    taz_students = taz_students.fillna(0)
    columns_to_sum = ["SEA1", "SEA2", "SEA3", "UOA1", "UOA2", "UOA3", "ARA1", "ARA2", "ARA3"]
    taz_students["student_gov"] = taz_students[columns_to_sum].sum(axis=1)

    taz_with_pop = load_excel(paths.current_intermediates, "taz_with_pop_info")
    taz_with_pop["student_demand"] = (
        taz_with_pop["pop_5"] / 5 * 4 + taz_with_pop["pop_10"] + taz_with_pop["pop_15"] / 5 * 3
    )
    taz_students_with_demand = taz_students.merge(
        taz_with_pop[["Taz_num", "student_demand"]], on="Taz_num", how="left"
    )
    taz_students_with_demand = taz_students_with_demand.fillna(0)
    taz_students_with_demand["student_demand_left"] = (
        taz_students_with_demand["student_demand"] - taz_students_with_demand["student_gov"]
    )
    taz_students_with_demand.loc[
        taz_students_with_demand["student_demand_left"] < 0, "student_demand_left"
    ] = 0
    sum_students_by_demand_by_muni_sector = (
        drop_geo(taz_students_with_demand)
        .groupby(by=["Muni_Heb", "sector_for_students"])[["student_demand_left"]]
        .sum()
        .reset_index()
    )
    muni_to_keep = ["ביתר עילית", "מודיעין עילית", "ירושלים"]
    sum_students_by_muni_sector_demand_add_from_gov_by_muni = sum_students_by_demand_by_muni_sector.loc[
        sum_students_by_demand_by_muni_sector["Muni_Heb"].isin(muni_to_keep)
    ]
    filter_condition = sum_students_by_muni_sector_demand_add_from_gov_by_muni["Muni_Heb"] == "ביתר עילית"
    sum_students_by_muni_sector_demand_add_from_gov_by_muni.loc[filter_condition, "sum_add_students"] = 3000
    filter_condition = sum_students_by_muni_sector_demand_add_from_gov_by_muni["Muni_Heb"] == "מודיעין עילית"
    sum_students_by_muni_sector_demand_add_from_gov_by_muni.loc[filter_condition, "sum_add_students"] = 10000
    filter_condition = (
        sum_students_by_muni_sector_demand_add_from_gov_by_muni["Muni_Heb"] == "ירושלים"
    ) & (sum_students_by_muni_sector_demand_add_from_gov_by_muni["sector_for_students"] == "U_Orthodox")
    sum_students_by_muni_sector_demand_add_from_gov_by_muni.loc[filter_condition, "sum_add_students"] = 20000
    filter_condition = (
        sum_students_by_muni_sector_demand_add_from_gov_by_muni["Muni_Heb"] == "ירושלים"
    ) & (sum_students_by_muni_sector_demand_add_from_gov_by_muni["sector_for_students"] == "arab")
    sum_students_by_muni_sector_demand_add_from_gov_by_muni.loc[filter_condition, "sum_add_students"] = 5000
    sum_students_by_muni_sector_demand_add_from_gov_by_muni = (
        sum_students_by_muni_sector_demand_add_from_gov_by_muni.fillna(0)
    )
    sum_students_by_muni_sector_demand_add_from_gov_by_muni.rename(
        columns={"student_demand_left": "sum_student_demand_left"}, inplace=True
    )
    taz_students = taz_students.merge(
        sum_students_by_muni_sector_demand_add_from_gov_by_muni,
        on=["Muni_Heb", "sector_for_students"],
        how="left",
    ).fillna(0)
    taz_students = taz_students.merge(
        taz_students_with_demand[["Taz_num", "student_demand_left"]], on="Taz_num", how="left"
    ).fillna(0)
    taz_students["add_students_from_gov_by_muni"] = (
        taz_students["student_demand_left"]
        / taz_students["sum_student_demand_left"]
        * taz_students["sum_add_students"]
    )
    taz_students = taz_students.fillna(0)
    sector_filter = taz_students["sector_for_students"] == "arab"
    for column in ["ARA1", "ARA2", "ARA3"]:
        taz_students.loc[sector_filter, column] += taz_students["add_students_from_gov_by_muni"] / 3
    sector_filter = taz_students["sector_for_students"] == "U_Orthodox"
    for column in ["UOA1", "UOA2", "UOA3"]:
        taz_students.loc[sector_filter, column] += taz_students["add_students_from_gov_by_muni"] / 3
    taz_students.to_excel(paths.current_intermediates / "taz_with_gov_students.xlsx")

    taz_with_pop["kollim_demand"] = (
        taz_with_pop["pop_20"] * 0.8
        + taz_with_pop["pop_25"] * 0.65
        + taz_with_pop["pop_30"] * 0.30
        + taz_with_pop["pop_35"] * 0.30
        + taz_with_pop["pop_40"] * 0.30
        + taz_with_pop["pop_45"] * 0.20
        + taz_with_pop["pop_50"] * 0.20
        + taz_with_pop["pop_55"] * 0.20
        + taz_with_pop["pop_60"] * 0.20
    ) * 0.5
    taz_with_pop.to_excel(paths.current_intermediates / "taz_with_kollim_demand.xlsx")
    return taz_students, taz_with_pop
