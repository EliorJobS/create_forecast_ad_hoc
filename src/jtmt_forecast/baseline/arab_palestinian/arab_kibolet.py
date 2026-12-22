"""Arab growth versus kibolet. Preserves original loop and household divisor 4.5."""

from __future__ import annotations

import pandas as pd

from jtmt_forecast.io.gis import load_excel, load_shp
from jtmt_forecast.spatial.points import make_point


def run_arab_kibolet(paths):
    taz = load_shp(paths.new_layer_path)
    taz = taz.query('main_secto=="Arab" | main_secto=="arabs_behined_seperation_wall" ').set_index("Taz_num")
    taz_point = make_point(taz)
    kibolet_with_behind_wall = load_shp(paths.arab_bg / "kibolet_with_behind_wall_230709.shp").set_index("Taz_num")
    taz_kayim = load_excel(paths.current_intermediates, "taz_with_pop_info").set_index("Taz_num")
    hh_size_2050 = load_shp(paths.arab_bg / "hh_size_2050.shp")
    hh_size_2050 = taz_point.sjoin(hh_size_2050, how="left")[["2050_hh_si"]]
    taz["hh_size"] = hh_size_2050["2050_hh_si"]
    taz["current_pop"] = taz_kayim["pop"]
    taz["pop_2020"] = taz_kayim["pop"]
    taz["current_hh"] = taz_kayim["aprt_20"]
    taz["hh_2020"] = taz_kayim["aprt_20"]
    taz_out_of_jeru = taz.loc[taz.index.isin([7651.0, 7652.0])]
    taz = taz.loc[~taz.index.isin([7651.0, 7652.0])]
    taz["pop_kibolet"] = taz["hh_size"] * kibolet_with_behind_wall["kibolet"]
    taz_demo_pls = load_excel(paths.arab_intermediates, "taz_demo_pls_2020_and_pre_growth_till_2050")
    taz_demo_pls["current_pop"] = taz_demo_pls["pop_2020"]
    col_age = [
        "Taz_num",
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
    taz_out_of_jeru_point = make_point(taz_out_of_jeru)
    year = ["2025", "2030", "2035", "2040", "2045", "2050"]
    out_frames = {}
    for y in year:
        demo = load_shp(paths.arab_intermediates / f"pre_demo_growth_dislov_{y}.shp")
        demand = taz_out_of_jeru_point.sjoin(demo, how="left")
        taz_age = demand.reset_index()[col_age]
        taz_out_of_jeru_point["add_current_pop"] = (
            taz_out_of_jeru_point["current_pop"] * demand["precent_ad"] - taz_out_of_jeru_point["current_pop"]
        )
        taz_out_of_jeru_point["current_pop"] = (
            taz_out_of_jeru_point["current_pop"] + taz_out_of_jeru_point["add_current_pop"]
        )
        taz_out_of_jeru_point["current_hh"] = (
            taz_out_of_jeru_point["current_hh"]
            + taz_out_of_jeru_point["add_current_pop"] / taz_out_of_jeru_point["hh_size"]
        )
        taz_out_of_jeru_point["hh_{}".format(y)] = taz_out_of_jeru_point["current_hh"]
        taz_out_of_jeru_point["pop_{}".format(y)] = taz_out_of_jeru_point["current_pop"]
        col = ["Taz_num", "hh_{}".format(y), "pop_{}".format(y)]
        out_frames[y] = taz_out_of_jeru_point.reset_index()[col].merge(taz_age, how="left", on="Taz_num")

    age_dis = load_excel(paths.basic_bg, "age_des_types")
    age_col_catalog = [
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
    age_dis = age_dis.query('sector=="Arab" & age_cycle==2')[age_col_catalog]
    taz["precent_ad"] = 0
    x = 2020
    for y in year:
        demo = load_shp(paths.arab_intermediates / f"pre_demo_growth_dislov_{y}.shp")
        taz_point = make_point(taz.reset_index()[["Taz_num", "geometry"]])
        demand = taz_point.sjoin(demo, how="left")
        taz_age = demand.reset_index()[col_age]
        demand = demand[["Taz_num", "precent_ad"]].set_index("Taz_num")
        taz["precent_ad"] = demand["precent_ad"]
        taz["precent_ad"] = taz["precent_ad"].fillna(0)
        taz["precent_ad_{}".format(y)] = taz["precent_ad"]
        taz.loc[taz["precent_ad"] > 0, "pop_demand"] = taz["current_pop"] * taz["precent_ad"] - taz["current_pop"]
        taz.loc[taz["precent_ad"] <= 0, "pop_demand"] = 0
        taz["pop_demand_{}".format(y)] = taz["pop_demand"]
        taz["pop_kibolet_{}".format(y)] = taz["pop_kibolet"]
        taz["pop_delta"] = taz["pop_kibolet"] - taz["pop_demand"]
        taz["pop_delta_{}".format(y)] = taz["pop_delta"]
        taz.loc[taz["pop_delta"] > 0, "current_pop"] = taz["pop_demand"] + taz["current_pop"]
        taz.loc[taz["pop_delta"] > 0, "pop_kibolet"] = taz["pop_kibolet"] - taz["pop_demand"]
        taz.loc[taz["pop_delta"] > 0, "pop_{}_explanation".format(y)] = "pop_demand"
        taz.loc[(taz["pop_delta"] <= 0) & (taz["pop_kibolet"] > 0), "current_pop"] = (
            taz["pop_kibolet"] + taz["current_pop"]
        )
        taz.loc[(taz["pop_delta"] <= 0) & (taz["pop_kibolet"] > 0), "pop_kibolet"] = 0
        taz.loc[
            (taz["pop_delta"] <= 0) & (taz["pop_kibolet"] > 0), "pop_{}_explanation".format(y)
        ] = "full_pop_kibolet"
        pop_not_fit_in_taz = abs(taz.loc[taz["pop_delta"] <= 0]["pop_delta"].sum().item())
        pop_kibolet_left = taz["pop_kibolet"].sum().item()
        if pop_not_fit_in_taz > pop_kibolet_left:
            taz["current_pop"] = taz["pop_kibolet"] + taz["current_pop"]
            taz["pop_kibolet"] = 0
            taz["pop_{}_explanation".format(y)] = (
                taz["pop_{}_explanation".format(y)] + " +add_pop_to_fill_kibolet"
            )
            pop_not_fit_in_jeru = pop_not_fit_in_taz - pop_kibolet_left
            taz_demo_pls["current_pop_pre"] = taz_demo_pls["current_pop"] / taz_demo_pls["current_pop"].sum().item()
            taz_demo_pls["add_pop_{}_from_jeru".format(y)] = taz_demo_pls["current_pop_pre"] * pop_not_fit_in_jeru
            taz_demo_pls["current_pop"] = taz_demo_pls["current_pop"] * taz_demo_pls["precent_add_pop_{}".format(y)]
            taz_demo_pls["current_pop"] = taz_demo_pls["current_pop"] + taz_demo_pls["add_pop_{}_from_jeru".format(y)]
            taz_demo_pls["pop_{}".format(y)] = taz_demo_pls["current_pop"]
        else:
            taz["add_pop_kibolet_from_pre"] = taz["pop_kibolet"] * (pop_not_fit_in_taz / pop_kibolet_left)
            taz["add_pop_kibolet_from_pre_{}".format(y)] = taz["add_pop_kibolet_from_pre"]
            taz["current_pop"] = taz["add_pop_kibolet_from_pre"] + taz["current_pop"]
            taz["pop_kibolet"] = taz["pop_kibolet"] - taz["add_pop_kibolet_from_pre"]
            taz.loc[taz["add_pop_kibolet_from_pre"] > 0, "pop_{}_explanation".format(y)] = (
                taz["pop_{}_explanation".format(y)] + " +add_pop_by_pre_of_kibolet_pre"
            )
            taz_demo_pls["current_pop"] = taz_demo_pls["current_pop"] * taz_demo_pls["precent_add_pop_{}".format(y)]
            taz_demo_pls["pop_{}".format(y)] = taz_demo_pls["current_pop"]

        taz["pop_{}".format(y)] = taz["current_pop"]
        taz["add_pop_{}_{}".format(y, str(x))] = taz["current_pop"] - taz["pop_{}".format(str(x))]
        taz.loc[
            (taz["add_pop_{}_{}".format(y, str(x))] > 0) & (taz["hh_size"] <= 0), "current_hh"
        ] = taz["current_hh"] + taz["add_pop_{}_{}".format(y, str(x))] / 4.5
        taz.loc[
            (taz["add_pop_{}_{}".format(y, str(x))] > 0) & (taz["hh_size"] > 0), "current_hh"
        ] = taz["current_hh"] + taz["add_pop_{}_{}".format(y, str(x))] / 4.5
        taz["hh_{}".format(y)] = taz["current_hh"]
        x = x + 5
        col_current = ["Taz_num", "hh_{}".format(y), "pop_{}".format(y)]
        col = [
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
        df = taz.reset_index()[col_current].merge(taz_age, how="left", on="Taz_num")
        df = pd.concat([df, out_frames[y]], axis=0)
        df1 = df.loc[((df[col].sum(axis=1) == 0) & (df["pop_{}".format(y)] > 0))]
        df1 = df1[col_current]
        df1["join"] = 1
        age_dis = age_dis.copy()
        age_dis["join"] = 1
        df1 = df1.merge(age_dis, on="join", how="left").drop(columns="join")
        df = df.loc[~((df[col].sum(axis=1) == 0) & (df["pop_{}".format(y)] > 0))]
        df = pd.concat([df, df1], axis=0)
        df = df.round(2)
        df[col] = df[col].div(df[col].sum(axis=1), axis=0)
        df[col] = df[col].apply(lambda series: series * df["pop_{}".format(y)])
        df["pop_{}".format(y)] = df[col].sum(axis=1)
        df = pd.concat([df, taz_demo_pls[["Taz_num", "pop_{}".format(y)]]], axis=0)
        col = [
            "Taz_num",
            "hh_{}".format(y),
            "pop_{}".format(y),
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
        df[col].to_excel(paths.arab_intermediates / f"taz_Arab_Palestinian_{y}.xlsx", index=False)
    return taz
