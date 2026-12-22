"""2020 export. Uses baseline poly_pumas.shp, not ad-hoc poly_pumas_v1.shp."""

from __future__ import annotations

from jtmt_forecast.io.gis import change_cols_names, drop_geo, load_excel, load_shp


def run_export_2020(paths):
    taz = load_excel(paths.current_intermediates, "taz_before_add_geo")
    taz["tazSector"] = 1
    taz.loc[taz["main_secto"] == "U_Orthodox", "tazSector"] = 2
    taz.loc[taz["main_secto"] == "Jewish", "tazSector"] = 3
    taz.loc[taz["main_secto"] == "Palestinian", "tazSector"] = 4

    poly_pumas = load_shp(paths.basic_bg / "poly_pumas.shp")
    col_old = ["poly_puma", "F3", "F2", "F1", "geometry"]
    col_new = ["poly_puma", "3", "2", "1", "geometry"]
    poly_pumas = drop_geo(change_cols_names(poly_pumas, col_old, col_new))
    pumas_by_poly_sector = poly_pumas.melt(id_vars="poly_puma", var_name="tazSector", value_name="PUMA")
    pumas_by_poly_sector["tazSector"] = pumas_by_poly_sector["tazSector"].astype(int)
    taz = taz.merge(pumas_by_poly_sector, on=["poly_puma", "tazSector"], how="left")
    taz.loc[taz["PUMA"] == 0, "PUMA"] = 999
    taz.loc[taz["pop"] == 0, "PUMA"] = 999
    taz.loc[taz["main_secto"] == "Palestinian", "PUMA"] = 999
    taz.loc[taz["jeru_metro"] == 0, "PUMA"] = 999

    col_needed = [
        "Taz_num",
        "yosh",
        "jeru_metro",
        "jerusalem_",
        "main_secto",
        "hh",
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
        "total_emp",
        "Indus",
        "Com_hotel",
        "Business",
        "Public",
        "emp_Education",
        "agri",
        "student",
        "univ",
        "UO_Hi_Ed",
        "pop_emp_employed",
        "slope",
        "Urban",
    ]
    col_new_name = [
        "TAZ",
        "yosh",
        "in_jerusalem_metropolin",
        "jerusalem_city",
        "sector",
        "hh_total",
        "pop",
        "age0_4",
        "age5_9",
        "age10_14",
        "age15_19",
        "age20_24",
        "age25_29",
        "age30_34",
        "age35_39",
        "age40_44",
        "age45_49",
        "age50_54",
        "age55_59",
        "age60_64",
        "age65_69",
        "age70_74",
        "age75up",
        "emp_tot",
        "indus",
        "com_hotel",
        "business",
        "public",
        "education",
        "agri",
        "student",
        "univ",
        "UO_Hi_Ed",
        "pop_emp_employed",
        "slop",
        "urban",
    ]
    df = change_cols_names(taz, col_needed, col_new_name)
    col_to_int = [c for c in col_new_name if c != "sector"]
    df.loc[df["pop"].isnull(), "pop"] = 0
    for c in col_to_int:
        df.loc[:, c] = df.loc[:, c].astype(int)

    taz["DISTRICT"] = 999
    taz.loc[(taz["jew"] == 0) & (taz["main_secto"] != "Palestinian"), "DISTRICT"] = 1
    taz.loc[(taz["main_secto"] == "U_Orthodox") & (taz["in_jerusal"] == "yes"), "DISTRICT"] = 2
    taz.loc[(taz["main_secto"] == "Jewish") & (taz["in_jerusal"] == "yes"), "DISTRICT"] = 3
    taz.loc[
        (taz["main_secto"] == "Jewish") & (taz["in_jerusal"] == "no") & (taz["jeru_metro"] == 1), "DISTRICT"
    ] = 5
    taz.loc[
        (taz["main_secto"] == "U_Orthodox") & (taz["in_jerusal"] == "no") & (taz["jeru_metro"] == 1),
        "DISTRICT",
    ] = 6
    taz.loc[taz["pop"] == 0, "DISTRICT"] = 999

    out_path = paths.output_folder_path / f"2020_jtmt_forcast_full_{paths.file_date}_with_taz_changes.xlsx"
    paths.output_folder_path.mkdir(parents=True, exist_ok=True)
    taz.to_excel(out_path, index=False)
    return taz, df, out_path
