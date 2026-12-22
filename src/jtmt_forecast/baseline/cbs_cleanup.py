"""CBS cleanup from fix_cbs_data_230717.ipynb. Skip-if-exists is preserved."""

from __future__ import annotations

import shutil

import pandas as pd

from jtmt_forecast.io.gis import drop_geo, load_excel, load_excel_path, load_gdb, load_shp
from jtmt_forecast.spatial.points import make_point


def run_cbs_cleanup(paths, catalog):
    packaged = catalog.path("baseline.stat_cbs_cache")
    if packaged.exists():
        shutil.copy2(packaged, paths.cbs_cache_path)
        return pd.read_excel(paths.cbs_cache_path)

    cwd_bg = paths.current_bg
    stat_join_from_main_to_secondary = load_excel(cwd_bg, "stat_join_from_main_to_secondary")
    stat_aprt = load_excel_path(cwd_bg / "מספר דירות לפי אזורים סטטיסטיים.xlsx")
    stat_aprt = stat_aprt[["STAT", "aprt_20"]]

    gpd_layer = load_gdb(
        cwd_bg / "statisticalareas_2020_demography.gdb",
        "statisticalareas_2020_demography_jtmt_area",
    ).fillna(0)
    stat = gpd_layer.rename(columns={"YISHUV_STAT11": "STAT"})
    stat = stat[["STAT", "geometry"]]
    stat = pd.merge(stat, stat_aprt, on="STAT", how="left").merge(
        stat_join_from_main_to_secondary, left_on="STAT", right_on="secondary_stat", how="left"
    )
    stat.loc[stat["precent_of_stat_data"].isna(), "main_stat"] = stat["STAT"]
    stat.loc[stat["precent_of_stat_data"].isna(), "secondary_stat"] = stat["STAT"]
    stat.loc[stat["precent_of_stat_data"].isna(), "precent_of_stat_data"] = 1

    stat_point = make_point(stat[["STAT", "geometry"]])
    muni_under_JTMT_ITM = load_gdb(cwd_bg / "MUNI_border.gdb", "muni_under_JTMT_ITM")
    muni_under_JTMT_ITM = muni_under_JTMT_ITM[["CR_PNIM", "geometry"]]
    stat = stat.set_index("STAT")
    stat["CR_PNIM"] = stat_point.sjoin(muni_under_JTMT_ITM)[["STAT", "CR_PNIM"]].set_index("STAT")
    stat = stat.reset_index()

    classification = load_excel(cwd_bg, "cbs_2020_with_age_distribution_type", sheet_name="classification")
    classification = classification[["main_stat", "classification_name"]]
    classification = classification.drop_duplicates(subset="main_stat", keep="first")
    stat = pd.merge(stat, classification, on="main_stat", how="left")

    hh_size = load_excel(cwd_bg, "cbs_2020_with_age_distribution_type", sheet_name="hh_size")
    stat = pd.merge(stat, hh_size, on="classification_name", how="left")
    cbs_pop = load_excel(
        cwd_bg, "cbs_2020_with_age_distribution_type", sheet_name="absolute_numbers"
    ).fillna(0)
    cbs_pop["pop"] = cbs_pop.iloc[:, 3:].sum(axis=1)
    age = ["0", "5", "10", "15", "20", "25", "30", "35", "40", "45", "50", "55", "60", "65", "70", "75", "80", "85"]
    for x in age:
        cbs_pop["pop_{}".format(x)] = cbs_pop["female_{}".format(x)] + cbs_pop["male_{}".format(x)]
    cbs_pop["pop_75up"] = cbs_pop[["pop_75", "pop_80", "pop_85"]].sum(axis=1)
    col = [
        "main_stat",
        "pop",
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
    cbs_pop = cbs_pop[col]
    cbs_pop_pre = cbs_pop.copy()
    col = list(cbs_pop_pre.iloc[:, 1:])
    cbs_pop_pre.loc[:, col] = cbs_pop_pre.loc[:, col].div(cbs_pop_pre["pop"], axis=0)
    cbs_pop_pre = cbs_pop_pre.fillna(0)
    cbs_pop_pre = cbs_pop_pre.rename(columns={"pop": "pop_pre"})
    cbs_pop_pre = cbs_pop_pre.merge(cbs_pop[["main_stat", "pop"]], on="main_stat", how="left")
    stat = pd.merge(stat, cbs_pop_pre, on="main_stat", how="left")
    stat["pop"] = stat["pop"] * stat["precent_of_stat_data"]

    stat_hardi = load_excel_path(cwd_bg / "אוכלוסייה חרדית לפי מחוז, יישוב, ואזור סטטיסטי - 2020.xlsx")
    stat_hardi = stat_hardi[["pre_hardi", "main_stat"]].set_index("main_stat")
    stat = stat.set_index("main_stat")
    stat["pre_hardi"] = stat_hardi["pre_hardi"]
    stat["pre_hardi"] = stat["pre_hardi"].fillna(0)

    stat_arab = load_gdb(
        cwd_bg / "statisticalareas_2020_demography.gdb",
        "statisticalareas_2020_demography_arab_jtmt",
    )
    stat_arab = stat_arab[["STAT", "group_name"]]
    stat_arab = stat_arab.merge(cbs_pop_pre, left_on="STAT", right_on="main_stat", how="left")
    stat_arab = stat_arab.set_index("group_name")
    group_pop = stat_arab.groupby(by="group_name").sum()[["pop"]]
    stat_arab["group_pop"] = group_pop["pop"]
    stat_arab["pre_from_group_pop"] = stat_arab["pop"] / stat_arab["group_pop"]
    data = [["akev", 55000], ["Shuafat", 75000], ["east_jeru_left", 0]]
    group_pop_jtmt = pd.DataFrame(data, columns=["group_name", "pop"]).set_index("group_name")
    group_pop_delta = group_pop - group_pop_jtmt
    group_pop_delta = group_pop_delta.loc["east_jeru_left"] + (
        group_pop_delta.loc["Shuafat"] + group_pop_delta.loc["akev"]
    ) * 0.8
    group_pop_jtmt.loc["east_jeru_left", "pop"] = group_pop_delta.item()
    stat_arab["group_pop_jtmt"] = group_pop_jtmt["pop"]
    stat_arab["pop"] = stat_arab["pre_from_group_pop"] * stat_arab["group_pop_jtmt"]
    stat_arab = stat_arab.set_index("main_stat")
    stat["pop_cbs"] = stat["pop"]
    stat.loc[list(stat_arab.index), "pop"] = stat_arab["pop"]
    stat["change_from_cbs"] = ""
    stat.loc[list(stat_arab.index), "change_from_cbs"] = "| general_arab_change |"

    jtmt_fix_stat = load_shp(cwd_bg / "jtmt_fix_for_cbs_data_2020.shp")
    jtmt_fix_stat = jtmt_fix_stat[["STAT", "fix_pop", "fix_aprt", "fix_class"]].set_index("STAT")
    stat = stat.set_index("STAT")
    stat = stat.join(jtmt_fix_stat, how="left")
    cbs_not_lie_lst = list(stat.query("fix_pop.isna() & fix_aprt.isna() & fix_class.isna() ").index)
    stat["count"] = 1
    stat = stat.reset_index()
    stat.loc[stat["STAT"].isin(cbs_not_lie_lst), ["fix_pop", "fix_aprt", "fix_class"]] = 1
    hh_size_by_classification = drop_geo(stat).loc[
        (stat["aprt_20"] > 0) & (stat["STAT"].isin(cbs_not_lie_lst))
    ].pivot_table(index="classification_name", aggfunc="sum")[["aprt_20", "pop", "count"]]
    hh_size_by_classification["hh_size"] = (
        hh_size_by_classification["pop"] / hh_size_by_classification["aprt_20"]
    )
    hh_size_by_classification = hh_size_by_classification[["hh_size", "count"]]
    hh_size = hh_size.merge(
        hh_size_by_classification.reset_index(), how="left", on="classification_name", suffixes=("", "_cbs")
    )

    stat.loc[
        (stat["fix_pop"] == 0) & (stat["fix_aprt"] == 1) & (stat["fix_class"] == 1), "pop"
    ] = stat["aprt_20"] * stat["hh_size"]
    stat.loc[
        (stat["fix_pop"] == 0) & (stat["fix_aprt"] == 1) & (stat["fix_class"] == 1), "change_from_cbs"
    ] = stat["change_from_cbs"] + "| pop_created_from_cbs_aprt |"
    stat.loc[(stat["fix_pop"] == 0) & (stat["fix_aprt"] == 0) & (stat["fix_class"] == 0), "pop"] = 0
    stat.loc[
        (stat["fix_pop"] == 0) & (stat["fix_aprt"] == 0) & (stat["fix_class"] == 0), "change_from_cbs"
    ] = stat["change_from_cbs"] + "| cbs_pop_deleted |"
    stat["aprt_20_cbs"] = stat["aprt_20"]
    stat.loc[(stat["fix_pop"] == 0) & (stat["fix_aprt"] == 0) & (stat["fix_class"] == 0), "aprt_20"] = 0
    stat.loc[
        (stat["fix_pop"] == 0) & (stat["fix_aprt"] == 0) & (stat["fix_class"] == 0), "change_from_cbs"
    ] = stat["change_from_cbs"] + "| cbs_aprt_deleted |"
    stat.loc[
        (stat["fix_pop"] == 1) & (stat["fix_aprt"] == 0) & (stat["fix_class"] == 1), "aprt_20"
    ] = stat["pop"] / stat["hh_size"]
    stat.loc[
        (stat["fix_pop"] == 1) & (stat["fix_aprt"] == 0) & (stat["fix_class"] == 1), "change_from_cbs"
    ] = stat["change_from_cbs"] + "| aprt_created_from_pop |"
    stat.loc[
        (stat["classification_name"].str.contains("ערבי") == True)
        & (
            ((stat["pop"] / stat["aprt_20"]) / stat["hh_size"] > 1.2)
            | ((stat["pop"] / stat["aprt_20"]) / stat["hh_size"] < 0.8)
        ),
        "aprt_20",
    ] = stat["pop"] / stat["hh_size"]
    stat.loc[
        (stat["classification_name"].str.contains("ערבי") == True)
        & (
            ((stat["pop"] / stat["aprt_20"]) / stat["hh_size"] > 1.2)
            | ((stat["pop"] / stat["aprt_20"]) / stat["hh_size"] < 0.8)
        ),
        "change_from_cbs",
    ] = stat["change_from_cbs"] + "| aprt_created_from_pop_because_hh_size_not_in_range |"
    stat.loc[
        ((stat["aprt_20"].isna()) | (stat["aprt_20"] == 0)) & (stat["pop"] > 0), "change_from_cbs"
    ] = stat["change_from_cbs"] + "| aprt_created_from_pop_because_no_cbs_data |"
    stat.loc[((stat["aprt_20"].isna()) | (stat["aprt_20"] == 0)) & (stat["pop"] > 0), "aprt_20"] = round(
        stat["pop"] / stat["hh_size"]
    )

    pop_2020_cbs_muni = load_excel(cwd_bg, "pop_2020_cbs_muni")
    stat["CR_PNIM"] = stat["CR_PNIM"].fillna(0).astype(int)
    stat_by_muni_sum = drop_geo(stat).pivot_table(index="CR_PNIM", aggfunc="sum")[["pop_cbs", "pop"]]
    pop_2020_cbs_muni = pop_2020_cbs_muni.set_index("CR_PNIM")
    pop_2020_cbs_muni.join(stat_by_muni_sum, how="inner")

    stat = stat.fillna(0)
    stat["pop_delta"] = stat["pop"] - stat["pop_cbs"]
    stat["aprt_20_delta"] = stat["aprt_20"] - stat["aprt_20_cbs"]
    col = [
        "STAT",
        "precent_of_stat_data",
        "classification_name",
        "pop",
        "pop_cbs",
        "aprt_20",
        "aprt_20_cbs",
        "pop_delta",
        "aprt_20_delta",
        "change_from_cbs",
    ]
    stat[col].query("STAT!=5526 & STAT!=9975").to_excel(
        paths.current_monitoring / f"{paths.file_date}_stat_cbs_jtmt_2020_short.xlsx", index=False
    )
    out = stat.query("STAT!=5526 & STAT!=9975")
    out.to_excel(paths.cbs_cache_path, index=False)
    return out
