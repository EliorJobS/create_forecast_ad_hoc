"""Allocate CBS statistical-area data to TAZ. From from_sa_cbs_to_ta_jtmt.ipynb."""

from __future__ import annotations

import geopandas as gpd
import pandas as pd

from jtmt_forecast.io.gis import load_excel, load_gdb, load_shp
from jtmt_forecast.spatial.points import make_point


def run_sa_to_taz(paths):
    cwd_bg = paths.current_bg
    stat = load_shp(cwd_bg / "stat_11_cbs_2020_with_jtmt_fix.shp")
    stat_in_taz = stat.loc[stat["type_stat"] == "in_taz"]
    stat = stat.loc[stat["type_stat"] != "in_taz"]
    taz = load_shp(paths.new_layer_path)
    bld = load_gdb(cwd_bg / "BNTL_2022.gdb", "BLDG_Clip")
    bld_poi = load_gdb(cwd_bg / "BNTL_2022.gdb", "POI_BLDG_Clip")
    taz_not_relevant = load_excel(cwd_bg, "taz_not_relevant_for_pop_2020")
    taz_not_relevant = list(taz_not_relevant.Taz_num)

    bld = bld.merge(
        bld_poi[["FCODE", "USG_GROUP", "USG_CODE", "USG_SP_NM_LTN", "BLDG_ID"]],
        how="left",
        left_on="UNIQ_ID",
        right_on="BLDG_ID",
    )
    bld = bld.loc[(bld["FCODE_y"].isna()) | (bld["USG_CODE"] == 7600)]
    bld["bld_area"] = bld.area
    bld_point = make_point(bld).fillna(0)
    bld_point.loc[bld_point["HEIGHT"] <= 0, "HEIGHT"] = bld_point["HI_PNT_Z"] - bld_point["HT_LAND"]
    ceiling_height = 3
    bld_point["bld_m3"] = (bld_point["HEIGHT"] / ceiling_height).astype(int) * bld_point["bld_area"].astype(int)
    bld_point.loc[(bld_point["HEIGHT"] - ceiling_height) <= 0, "bld_m3"] = bld_point["bld_area"]
    bld_point = gpd.sjoin(
        bld_point, taz.loc[(~taz["Taz_num"].isin(taz_not_relevant)) & (taz["main_secto"] != "Palestinian")]
    )
    bld_point = bld_point[["bld_m3", "centroid", "Taz_num"]]
    bld_point = gpd.sjoin(bld_point, stat[["STAT", "geometry"]])
    bld_point["bld_m3"] = bld_point["bld_m3"].astype(int)

    sum_bld_m3 = (
        pd.pivot_table(bld_point.drop(columns="centroid"), index=["Taz_num", "STAT"], aggfunc="sum")[["bld_m3"]]
        .reset_index()
    )
    sum_bld_m3_by_stat = (
        sum_bld_m3.pivot_table(index="STAT", aggfunc="sum")[["bld_m3"]]
        .rename(columns={"bld_m3": "bld_m3_stat"})
        .reset_index()
    )
    sum_bld_m3 = sum_bld_m3.merge(sum_bld_m3_by_stat, on="STAT")
    sum_bld_m3["precent_of_stat_data"] = sum_bld_m3["bld_m3"] / sum_bld_m3["bld_m3_stat"]
    sum_bld_m3 = sum_bld_m3.loc[(sum_bld_m3["precent_of_stat_data"] > 0.01) | (sum_bld_m3["Taz_num"] == 2001)]
    sum_bld_m3_by_stat = (
        sum_bld_m3.pivot_table(index="STAT", aggfunc="sum")[["bld_m3"]]
        .rename(columns={"bld_m3": "bld_m3_stat_new"})
        .reset_index()
    )
    sum_bld_m3 = sum_bld_m3.merge(sum_bld_m3_by_stat, on="STAT")
    sum_bld_m3["precent_of_stat_data"] = sum_bld_m3["bld_m3"] / sum_bld_m3["bld_m3_stat_new"]

    stat_in_taz = make_point(stat_in_taz).sjoin(taz[["Taz_num", "geometry"]])[["STAT", "Taz_num"]]
    stat_in_taz["precent_of_stat_data"] = 1
    col = ["Taz_num", "STAT", "precent_of_stat_data"]
    precent_of_stat_data = pd.concat([sum_bld_m3[col], stat_in_taz])
    precent_of_stat_data.to_excel(
        paths.current_monitoring / f"{paths.file_date}_precent_of_stat_data.xlsx", index=False
    )

    stat = pd.read_excel(paths.cbs_cache_path).dropna(how="all")
    col = [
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
    stat[col] = stat[col].multiply(stat["pop"], axis="index")
    stat["pop_hardi"] = stat["pop"] * (stat["pre_hardi"] / 100)
    taz_stat_conver = precent_of_stat_data
    col = [
        "STAT",
        "aprt_20",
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
        "pop",
        "pop_hardi",
    ]
    taz = pd.merge(taz_stat_conver, stat[col], on="STAT", how="left")
    col = [
        "aprt_20",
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
        "pop",
        "pop_hardi",
    ]
    taz[col] = taz[col].multiply(taz["precent_of_stat_data"], axis="index")
    taz = pd.pivot_table(taz, index="Taz_num", aggfunc="sum")
    taz["pre_hardi"] = taz["pop_hardi"] / taz["pop"]
    taz["hh_size"] = taz["pop"] / taz["aprt_20"]
    taz.to_excel(paths.current_intermediates / "taz_with_pop_info.xlsx")
    return taz
