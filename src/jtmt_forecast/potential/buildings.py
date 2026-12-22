"""Existing apartments per building from the potential notebook."""

from __future__ import annotations

import geopandas as gpd
import pandas as pd

from jtmt_forecast.io.gis import load_excel, load_gdb, load_shp
from jtmt_forecast.spatial.points import make_point


def allocate_existing_apartments(catalog):
    forecast_2020 = load_excel(catalog.path("potential.forecast_2020").parent, "2020_jtmt_forcast_full_240226")
    taz = load_shp(catalog.require("potential.taz"))
    taz = pd.merge(taz, forecast_2020[["Taz_num", "aprt_20"]].query("aprt_20>0"), on="Taz_num")
    bld = load_gdb(catalog.require("potential.bntl"), "BLDG_Clip")
    bld_poi = load_gdb(catalog.require("potential.bntl"), "POI_BLDG_Clip")
    bld = bld.merge(
        bld_poi[["FCODE", "USG_GROUP", "USG_CODE", "USG_SP_NM_LTN", "BLDG_ID"]],
        how="left",
        left_on="UNIQ_ID",
        right_on="BLDG_ID",
    )
    bld = bld.loc[bld["FCODE_y"].isna()]
    bld["bld_area"] = bld.area
    bld_point = make_point(bld).fillna(0)
    bld_point.loc[bld_point["HEIGHT"] <= 0, "HEIGHT"] = bld_point["HI_PNT_Z"] - bld_point["HT_LAND"]
    ceiling_height = 3
    bld_point["bld_m3"] = (bld_point["HEIGHT"] / ceiling_height).astype(int) * bld_point["bld_area"].astype(int)
    bld_point.loc[(bld_point["HEIGHT"] - ceiling_height) <= 0, "bld_m3"] = bld_point["bld_area"]
    bld_point = gpd.sjoin(bld_point, taz)
    bld_point = bld_point[["bld_m3", "centroid", "Taz_num", "aprt_20"]]
    bld_point["bld_m3"] = bld_point["bld_m3"].astype(int)
    sum_bld_m3 = (
        pd.pivot_table(bld_point.drop(columns="centroid"), index="Taz_num", aggfunc=sum)[["bld_m3"]]
        .reset_index()
        .rename(columns={"bld_m3": "bld_m3_taz"})
    )
    bld_point = bld_point.merge(sum_bld_m3, on="Taz_num")
    bld_point["aprt_in_bld_from_pre_of_taz"] = (
        bld_point["bld_m3"] / bld_point["bld_m3_taz"] * bld_point["aprt_20"]
    )
    bld_point["aprt_in_bld_from_pre_of_taz"] = bld_point["aprt_in_bld_from_pre_of_taz"].astype(int)
    return bld_point
