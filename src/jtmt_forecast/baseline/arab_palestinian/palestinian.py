"""Palestinian demographer allocation. Reprojects buildings EPSG:32636 -> 2039."""

from __future__ import annotations

import pandas as pd

from jtmt_forecast.io.gis import drop_geo, load_excel_path, load_shp
from jtmt_forecast.io.paths import find_file_by_stem
from jtmt_forecast.spatial.crs import to_itm


def run_palestinian(paths):
    demo_path = find_file_by_stem(paths.arab_bg, "PalestiniansResults_forecast_zone")
    demo = load_excel_path(demo_path)
    col = [
        "male_2020",
        "female_2020",
        "male_2025",
        "female_2025",
        "male_2030",
        "female_2030",
        "male_2035",
        "female_2035",
        "male_2040",
        "female_2040",
        "male_2045",
        "female_2045",
        "male_2050",
        "female_2050",
    ]
    demo = demo.pivot_table(index="Proj_Area", aggfunc="sum")[col]
    year = ["2020", "2025", "2030", "2035", "2040", "2045", "2050"]
    for x in year:
        demo["pop_{}".format(x)] = demo["female_{}".format(x)] + demo["male_{}".format(x)]

    proj_zones = load_shp(paths.arab_bg / "proj_zones_pls.shp")
    proj_zones["Proj_Area"] = proj_zones["projection"]
    proj_zones = proj_zones[["Proj_Area", "geometry"]]
    proj_zones = pd.merge(proj_zones, demo, on="Proj_Area", how="left")

    taz = load_shp(paths.new_layer_path)
    taz = taz.query('main_secto=="Palestinian"')[["Taz_num", "geometry"]]
    bld = load_shp(paths.arab_bg / "palestinian_bld_area_pcbs_220710.shp")
    bld = to_itm(bld)
    bld = bld.dissolve()
    bld = bld[["geometry"]]

    col = ["Proj_Area", "geometry", "pop_2020", "pop_2025", "pop_2030", "pop_2035", "pop_2040", "pop_2045", "pop_2050"]
    demo_taz_bld = bld.overlay(taz).overlay(proj_zones[col])
    demo_taz_bld["small_area"] = demo_taz_bld.area
    demo_taz_bld = demo_taz_bld.set_index("Proj_Area")
    demo_taz_bld["proj_sum_area"] = drop_geo(demo_taz_bld).groupby(by="Proj_Area").sum()[["small_area"]]
    demo_taz_bld["pre_from_proj"] = demo_taz_bld["small_area"] / demo_taz_bld["proj_sum_area"]
    pop_year = ["pop_2020", "pop_2025", "pop_2030", "pop_2035", "pop_2040", "pop_2045", "pop_2050"]
    for y in pop_year:
        demo_taz_bld["{}".format(y)] = demo_taz_bld["{}".format(y)] * demo_taz_bld["pre_from_proj"]

    taz_demo_pls = drop_geo(demo_taz_bld).pivot_table(index="Taz_num", aggfunc="sum")
    add_year = ["2025", "2030", "2035", "2040", "2045", "2050"]
    x = 2020
    for y in add_year:
        taz_demo_pls["precent_add_pop_{}".format(y)] = taz_demo_pls["pop_{}".format(y)] / taz_demo_pls[
            "pop_{}".format(str(x))
        ]
        taz_demo_pls["precent_add_pop_{}".format(y)] = taz_demo_pls["precent_add_pop_{}".format(y)].round(2)
        taz_demo_pls["precent_add_pop_{}".format(y)].fillna(0)
        x += 5
    col = [
        "pop_2020",
        "precent_add_pop_2025",
        "precent_add_pop_2030",
        "precent_add_pop_2035",
        "precent_add_pop_2040",
        "precent_add_pop_2045",
        "precent_add_pop_2050",
    ]
    taz_demo_pls[col].to_excel(paths.arab_intermediates / "taz_demo_pls_2020_and_pre_growth_till_2050.xlsx")
    return taz_demo_pls
