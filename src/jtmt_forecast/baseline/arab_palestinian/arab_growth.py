"""Arab growth rates from the demographer table."""

from __future__ import annotations

import pandas as pd

from jtmt_forecast.io.gis import load_excel_path, load_shp
from jtmt_forecast.io.paths import find_file_by_stem


def run_arab_growth(paths):
    taz16 = load_shp(paths.arab_bg / "ezorey_tnua_600_2015_ITM.shp")
    taz16["taz"] = taz16["TAZ_Num"].astype(str).astype(int)
    demo_path = find_file_by_stem(paths.arab_bg, "ArabTAZ_in_jeru_dis_after_jtmt")
    taz_arab_demo = load_excel_path(demo_path)
    year = ["2020", "2025", "2030", "2035", "2040", "2045", "2050"]
    age_tables = {}
    for y in year:
        taz_arab_demo["pop_{}".format(y)] = taz_arab_demo["זכרים {}".format(y)] + taz_arab_demo[
            "נקבות {}".format(y)
        ]
        age_tables[y] = pd.pivot_table(
            taz_arab_demo, columns="Age", values="pop_{}".format(y), index="taz", aggfunc="sum"
        )
        age_tables[y] = (
            age_tables[y].apply(lambda row: row / row.sum(), axis=1).round(2).fillna(0).reset_index()
        )
        age_tables[y].columns = [
            "taz",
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

    taz_arab_demo = pd.pivot_table(taz_arab_demo, index="taz", aggfunc="sum")[
        ["pop_2020", "pop_2025", "pop_2030", "pop_2035", "pop_2040", "pop_2045", "pop_2050"]
    ]
    add_year = ["2025", "2030", "2035", "2040", "2045", "2050"]
    x = 2020
    for y in add_year:
        taz_arab_demo["precent_add_pop_{}".format(y)] = taz_arab_demo["pop_{}".format(y)] / taz_arab_demo[
            "pop_{}".format(str(x))
        ]
        taz_arab_demo["precent_add_pop_{}".format(y)] = taz_arab_demo["precent_add_pop_{}".format(y)].round(2)
        taz_arab_demo["precent_add_pop_{}".format(y)].fillna(0)
        x += 5
    taz_arab_demo = taz_arab_demo.fillna(0).reset_index()
    taz16_info = pd.merge(taz16[["taz", "geometry"]], taz_arab_demo, on="taz")
    col_age = [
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
    for y in add_year:
        col_age_new = col_age[:]
        col_age_new.append("precent_add_pop_{}".format(y))
        pd.merge(taz16_info, age_tables[y], how="left", on="taz").dissolve(by=col_age_new)[
            ["geometry"]
        ].reset_index().to_file(paths.arab_intermediates / f"pre_demo_growth_dislov_{y}.shp")
    return taz_arab_demo
