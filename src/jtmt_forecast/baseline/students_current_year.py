"""Current-year students. Returns the taz frame instead of leaving kernel state."""

from __future__ import annotations

import geopandas as gpd

from jtmt_forecast.io.gis import drop_geo, load_excel, load_excel_path, load_shp


def _spilt_student_to_3(df, columns_to_split, columns_to_update):
    for i in columns_to_update:
        df["{}".format(i)] += df["{}".format(columns_to_split)] / 3
    return df


def run_students_current_year(paths):
    student_chardi_not_gov = load_excel_path(paths.current_bg / "מוסדות חינוך של המתבדלים _מעובד.xlsx")
    student_chardi_not_gov = gpd.GeoDataFrame(
        student_chardi_not_gov,
        geometry=gpd.points_from_xy(student_chardi_not_gov["x"], student_chardi_not_gov["y"], crs=2039),
    )
    student_chardi_not_gov = student_chardi_not_gov[["num_students", "geometry"]]
    taz = load_shp(paths.new_layer_path)
    student_arab_not_gov = load_excel_path(paths.current_bg / "מוסדות_חינוך_270616.xlsx")
    student_arab_not_gov = student_arab_not_gov.pivot_table(index="Taz_num", aggfunc="sum")[["num_student"]]
    needed_col = ["Taz_num", "SEA1", "SEA2", "SEA3", "UOA1", "UOA2", "UOA3", "ARA1", "ARA2", "ARA3"]
    taz_students_gov = load_excel(paths.current_intermediates, "taz_with_gov_students")[needed_col]
    taz = taz.merge(taz_students_gov, on="Taz_num", how="left")
    taz = taz.set_index("Taz_num")
    student_chardi_not_gov_with_taz = gpd.sjoin(taz.reset_index(), student_chardi_not_gov)
    taz["student_chardi_not_gov"] = drop_geo(student_chardi_not_gov_with_taz).pivot_table(
        index="Taz_num", aggfunc="sum"
    )[["num_students"]]
    taz["student_arab_not_gov"] = student_arab_not_gov[["num_student"]]
    taz = taz.fillna(0)
    taz = _spilt_student_to_3(taz, "student_arab_not_gov", ["ARA1", "ARA2", "ARA3"])
    taz = _spilt_student_to_3(taz, "student_chardi_not_gov", ["UOA1", "UOA2", "UOA3"])
    taz = taz.fillna(0)
    taz["TOA1"] = taz["SEA1"] + taz["UOA1"] + taz["ARA1"]
    taz["TOA2"] = taz["SEA2"] + taz["UOA2"] + taz["ARA2"]
    taz["TOA3"] = taz["SEA3"] + taz["UOA3"] + taz["ARA3"]
    taz["sector_for_chinuc"] = taz["main_secto"]
    taz.loc[taz["sector_for_chinuc"] == "arabs_behined_seperation_wall", "sector_for_chinuc"] = "Arab"
    sector_for_loop = ["SE", "AR", "UO"]
    sector_for_chinuc_for_loop = ["Jewish", "Arab", "U_Orthodox"]
    num_for_loop = ["A1", "A2", "A3"]
    for sc, s in zip(sector_for_chinuc_for_loop, sector_for_loop):
        for n in num_for_loop:
            taz.loc[taz["sector_for_chinuc"] == sc, "{}{}".format(s, n)] = taz["TO{}".format(n)]
    taz["student"] = taz[["TOA1", "TOA2", "TOA3"]].sum(axis=1)

    emp_Education_per_uni_student = 0.15
    uni = load_excel(paths.current_bg, "uni_students")
    uni = gpd.GeoDataFrame(uni, geometry=gpd.GeoSeries.from_wkt(uni["geometry"]), crs=4326)
    uni = uni.to_crs(crs=2039)
    uni = uni.fillna(0)
    employ_high_edu = load_excel(paths.current_bg, "employ_high_edu")
    employ_high_edu["emp_uni"] = employ_high_edu[["edu_employ", "bussines_employ", "comm_employ"]].sum(axis=1)
    uni = uni.merge(employ_high_edu, on="ID_camp", how="left")
    uni["univ"] = uni[["Univ_AR", "Univ_SE", "Univ_UO"]].sum(axis=1)
    uni.loc[uni["emp_uni"].isna(), "emp_uni"] = uni["univ"] * emp_Education_per_uni_student
    uni_students_with_taz = gpd.sjoin(taz[["geometry"]].reset_index(), uni)
    col = ["Taz_num", "Univ_AR", "Univ_SE", "Univ_UO", "univ", "emp_uni"]
    uni_students_sum_by_taz = uni_students_with_taz[col].pivot_table(index="Taz_num", aggfunc="sum").reset_index()
    if "Taz_num" not in taz.columns:
        taz = taz.reset_index()
    taz = taz.merge(uni_students_sum_by_taz, on="Taz_num", how="left").fillna(0)
    taz.loc[taz["main_secto"] == "Palestinian", ["Univ_AR", "Univ_SE", "Univ_UO", "emp_uni", "univ"]] = 0

    student_yeshiva = load_shp(paths.current_bg / "yeshiva.shp")
    student_yeshiva = gpd.sjoin(taz[["Taz_num", "geometry"]], student_yeshiva)
    student_yeshiva_by_gender_taz = drop_geo(student_yeshiva).pivot_table(
        index=["Taz_num", "gender"], aggfunc="sum"
    ).reset_index()
    col = ["Taz_num", "dorms_p00-", "dorms_p21-", "dorms_p26-", "dorms_tota", "emp", "students"]
    student_yeshiva_by_taz = student_yeshiva_by_gender_taz.loc[
        student_yeshiva_by_gender_taz["gender"] == "male"
    ][col]
    student_Seminar_by_taz = student_yeshiva_by_gender_taz.loc[
        student_yeshiva_by_gender_taz["gender"] == "female"
    ][col]
    student_yeshiva_by_taz.columns = [
        "Taz_num",
        "yeshiva_dorms_pop_15",
        "yeshiva_dorms_pop_20",
        "yeshiva_dorms_pop_25",
        "yeshiva_dorms_pop_sum",
        "emp_from_Yeshiva_student",
        "Yeshiva",
    ]
    student_Seminar_by_taz.columns = [
        "Taz_num",
        "Seminar_dorms_pop_15",
        "Seminar_dorms_pop_20",
        "Seminar_dorms_pop_25",
        "Seminar_dorms_pop_sum",
        "emp_from_Seminar_student",
        "Seminar",
    ]
    taz = taz.merge(student_yeshiva_by_taz, on="Taz_num", how="left").fillna(0)
    taz = taz.merge(student_Seminar_by_taz, on="Taz_num", how="left").fillna(0)
    taz_with_kollim_demand = load_excel(paths.current_intermediates, "taz_with_kollim_demand")[
        ["Taz_num", "kollim_demand"]
    ]
    taz = taz.merge(taz_with_kollim_demand, on="Taz_num", how="left").fillna(0)
    taz.loc[taz["main_secto"] != "U_Orthodox", "kollim_demand"] = 0
    taz["add_from_kollim_demand"] = 0
    taz.loc[
        (taz["main_secto"] == "U_Orthodox") & (taz["kollim_demand"] > taz["Yeshiva"]),
        "add_from_kollim_demand",
    ] = taz["kollim_demand"] - taz["Yeshiva"]
    taz = taz.fillna(0)
    taz["student_yeshiva_and_kollim"] = taz["add_from_kollim_demand"] + taz["Yeshiva"]
    taz["UO_Hi_Ed"] = taz["student_yeshiva_and_kollim"] + taz["Seminar"]
    taz["emp_UO_Hi_Ed"] = taz["emp_from_Seminar_student"] + taz["emp_from_Yeshiva_student"]
    taz = taz.fillna(0)
    taz["UNIVENRORTHFEMALE"] = taz["Univ_UO"] / 2 + taz["Seminar"]
    taz["UNIVENRORTHMALE"] = taz["Univ_UO"] / 2 + taz["student_yeshiva_and_kollim"]
    taz["jew"] = 0
    taz.loc[(taz["main_secto"] == "Jewish") | (taz["main_secto"] == "U_Orthodox"), "jew"] = 1
    emp_from_uni_student_jeru = taz.query('Muni_Heb=="ירושלים" & jew==1 ')[["emp_uni"]].sum().item()
    emp_from_Yeshiva_student_jeru = taz.query('Muni_Heb=="ירושלים" & jew==1 ')[["emp_UO_Hi_Ed"]].sum().item()
    emp_for_student_jeru_jew = 51.1 * 1000 - emp_from_Yeshiva_student_jeru - emp_from_uni_student_jeru
    emp_education_per_student = round(
        taz.query('Muni_Heb=="ירושלים" & jew==1 ')[["student"]].sum().item() / emp_for_student_jeru_jew, 2
    )
    taz["emp_from_student"] = taz["student"] / emp_education_per_student
    taz.loc[taz["main_secto"] == "Palestinian", "emp_from_student"] = 0
    taz["emp_Education"] = taz["emp_from_student"] + taz["emp_UO_Hi_Ed"] + taz["emp_uni"]
    return taz
