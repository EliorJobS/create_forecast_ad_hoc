"""Urban density multiplier potential."""

from __future__ import annotations

import geopandas as gpd
import pandas as pd


def build_urban_density(machpil, rakal, plans_shp, new_bld, taz_for_proj, bld_point):
    machpil = machpil.overlay(
        pd.concat([rakal[["type", "geometry"]], plans_shp[["type", "geometry"]], new_bld[["type", "geometry"]]]),
        how="union",
    ).query("type.isna()")
    machpil["machpil"] = 1
    machpil = machpil.overlay(taz_for_proj[["taz", "geometry"]], how="union").query("machpil==1")
    machpil["id"] = machpil.index
    bld_point_for_plans_need_add_aprt = gpd.sjoin(bld_point, machpil)
    bld_point_for_plans_need_add_aprt = (
        bld_point_for_plans_need_add_aprt.drop(columns="centroid")
        .pivot_table(index="id", aggfunc=sum)[["aprt_in_bld_from_pre_of_taz"]]
    )
    machpil = machpil.set_index("id")
    machpil["aprt_20"] = bld_point_for_plans_need_add_aprt["aprt_in_bld_from_pre_of_taz"]
    machpil = machpil.fillna(0)
    machpil["add_potential_aprt"] = machpil["aprt_20"] * machpil["coefficient"]
    machpil = machpil.loc[machpil["add_potential_aprt"] > 25]
    return machpil
