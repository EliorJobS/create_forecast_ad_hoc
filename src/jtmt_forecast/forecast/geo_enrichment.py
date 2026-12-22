"""Geographic enrichment from main.ipynb cells 14-27."""

from __future__ import annotations

from jtmt_forecast.forecast.helpers import change_Muni_Heb_to_Muni_Eng
from jtmt_forecast.io.gis import load_gdb, load_shp
from jtmt_forecast.spatial.points import make_point


def enrich_forecast_geography(forecast, catalog):
    forecast_point = make_point(forecast)
    urban = load_shp(catalog.require("adhoc.urban"))
    schooldistrict = load_shp(catalog.require("adhoc.schooldistrict"))
    puma = load_shp(catalog.require("adhoc.poly_pumas_v1"))
    jerusalem_city = load_shp(catalog.require("adhoc.in_jeru"))
    subdistrict_il = load_gdb(catalog.require("adhoc.subdistrict"), "subdistrict2008_ITM")
    muni_jtmt = load_gdb(catalog.require("adhoc.muni_border"), "muni_under_JTMT_ITM")
    jeru_metro_jtmt_border = load_shp(catalog.require("adhoc.jeru_metro"))

    forecast_point_urban = forecast_point.sjoin(urban)[["Taz_num", "Urban"]]
    forecast_point_schooldistrict = forecast_point.sjoin(schooldistrict)[["Taz_num", "SCHOOLDIST"]]
    forecast_point_puma = forecast_point.sjoin(puma)[["Taz_num", "poly_puma", "F3", "F2", "F1"]]
    forecast_point_jerusalem_city = forecast_point.sjoin(jerusalem_city)[["Taz_num", "in_jerusal"]]
    forecast_point_subdistrict_il = forecast_point.sjoin(
        subdistrict_il[["geometry", "ENG_NAME_nafa"]]
    )[["Taz_num", "ENG_NAME_nafa"]]
    forecast_point_muni_jtmt = forecast_point.query('main_sector!="Palestinian"').sjoin(
        muni_jtmt[["Muni_Heb", "Sug_Muni", "CR_PNIM", "geometry"]], how="left"
    )[["Taz_num", "Muni_Heb", "Sug_Muni", "CR_PNIM"]]
    forecast_point_jeru_metro = forecast_point.sjoin(jeru_metro_jtmt_border)[["Taz_num", "jeru_metro"]]

    forecast = (
        forecast.merge(forecast_point_subdistrict_il, on="Taz_num", how="left")
        .merge(forecast_point_muni_jtmt, on="Taz_num", how="left")
        .merge(forecast_point_jeru_metro, on="Taz_num", how="left")
        .merge(forecast_point_urban, on="Taz_num", how="left")
        .merge(forecast_point_schooldistrict, on="Taz_num", how="left")
        .merge(forecast_point_puma, on="Taz_num", how="left")
        .merge(forecast_point_jerusalem_city, on="Taz_num", how="left")
    )

    forecast.rename(columns={"ENG_NAME_nafa": "zonetype"}, inplace=True)
    forecast.rename(columns={"Urban": "urban"}, inplace=True)
    forecast.rename(columns={"SCHOOLDIST": "SCHOOLDISTRICT"}, inplace=True)

    forecast.loc[forecast["main_sector"] == "Palestinian", "zonetype"] = "Palestinian"
    forecast["in_jerusalem_metropolin"] = 1
    forecast.loc[forecast["jeru_metro"] == 0, "in_jerusalem_metropolin"] = 0
    forecast["yosh"] = 0
    forecast.loc[forecast["zonetype"] == "Judea and Samaria", "yosh"] = 1
    forecast.loc[forecast["in_jerusal"] == "no", "jerusalem_city"] = 0
    forecast.loc[forecast["in_jerusal"] == "yes", "jerusalem_city"] = 1
    forecast["REGION"] = 1
    forecast["slope"] = 1

    forecast.loc[forecast["in_jerusal"].isna(), "in_jerusal"] = "no"

    forecast.loc[forecast["main_sector"] == "U_Orthodox", "PUMA"] = forecast["F2"]
    forecast.loc[forecast["main_sector"] == "Jewish", "PUMA"] = forecast["F3"]
    forecast.loc[forecast["main_sector"] == "Arab", "PUMA"] = forecast["F1"]
    forecast.loc[forecast["main_sector"] == "arabs_behined_seperation_wall", "PUMA"] = forecast["F1"]

    forecast = forecast.set_index("Taz_num")
    forecast["Taz_num"] = forecast.index
    forecast = change_Muni_Heb_to_Muni_Eng(catalog.require("adhoc.english_names"), forecast)
    return forecast
