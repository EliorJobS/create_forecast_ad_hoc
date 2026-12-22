"""Ad-hoc DISTRICT / PUMA / AGG_TAZ rules from main.ipynb."""

from __future__ import annotations


def apply_district_and_puma(forecast):
    forecast["DISTRICT"] = 999
    forecast.loc[(forecast["main_sector"] == "arabs_behined_seperation_wall"), "DISTRICT"] = 1
    forecast.loc[(forecast["main_sector"] == "Arab"), "DISTRICT"] = 1
    forecast.loc[
        (forecast["main_sector"] == "Jewish")
        & (forecast["in_jerusal"] == "no")
        & (forecast["jeru_metro"] == 1),
        "DISTRICT",
    ] = 5
    forecast.loc[
        (forecast["main_sector"] == "U_Orthodox")
        & (forecast["in_jerusal"] == "no")
        & (forecast["jeru_metro"] == 1),
        "DISTRICT",
    ] = 6
    forecast.loc[(forecast["main_sector"] == "Jewish") & (forecast["in_jerusal"] == "yes"), "DISTRICT"] = 3
    forecast.loc[
        (forecast["main_sector"] == "U_Orthodox") & (forecast["in_jerusal"] == "yes"), "DISTRICT"
    ] = 2
    forecast.loc[(forecast["pop"] == 0), "DISTRICT"] = 999

    forecast.loc[forecast["PUMA"] == 0, "PUMA"] = 999
    forecast.loc[forecast["pop"] == 0, "PUMA"] = 999
    forecast.loc[forecast["main_sector"] == "Palestinian", "PUMA"] = 999
    forecast.loc[forecast["jeru_metro"] == 0, "PUMA"] = 999
    return forecast


def apply_agg_taz(forecast):
    forecast.loc[forecast["Taz_num"] < 7001, "AGG_TAZ"] = forecast["Taz_num"] // 100
    forecast.loc[forecast["Taz_num"] >= 7001, "AGG_TAZ"] = forecast["Taz_num"] // 10
    return forecast
