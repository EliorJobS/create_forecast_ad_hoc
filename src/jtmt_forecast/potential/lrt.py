"""LRT potential polygons."""

from __future__ import annotations

import geopandas as gpd


def build_lrt_potential(rakal, plans_shp, taz_for_proj, bld_point):
    plans_shp["type"] = "plans"
    rakal = rakal.overlay(plans_shp[["type", "geometry"]], how="union").query("type.isna()")
    taz_for_proj["taz"] = 1
    rakal["rakal"] = 1
    rakal = rakal.overlay(taz_for_proj[["taz", "geometry"]], how="union").query("rakal==1 & taz==1")
    rakal["area"] = rakal.area
    aprt_size = 130
    rakal["potential_aprt"] = rakal["area"] * 7.2 * 0.5 / aprt_size
    rakal["id"] = rakal.index
    bld_point_for_plans_need_add_aprt = gpd.sjoin(bld_point, rakal)
    bld_point_for_plans_need_add_aprt = (
        bld_point_for_plans_need_add_aprt.drop(columns="centroid")
        .pivot_table(index="id", aggfunc=sum)[["aprt_in_bld_from_pre_of_taz"]]
    )
    rakal = rakal.set_index("id")
    rakal["aprt_20"] = bld_point_for_plans_need_add_aprt["aprt_in_bld_from_pre_of_taz"]
    rakal = rakal.fillna(0)
    rakal["add_potential_aprt"] = rakal["potential_aprt"] - rakal["aprt_20"]
    rakal = rakal.loc[rakal["add_potential_aprt"] > 50]
    rakal["Business_m2"] = rakal["area"] * 7.2 * 0.1
    rakal["Commerce_m2"] = rakal["area"] * 7.2 * 0.1
    rakal["type"] = "lrt"
    return rakal, plans_shp
