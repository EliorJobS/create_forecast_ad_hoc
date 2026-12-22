"""Ad-hoc output writers. Candidate files are written to the job output folder."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from jtmt_forecast.forecast.helpers import delete_and_add_by_TAZ
from jtmt_forecast.forecast.puma_district import apply_agg_taz
from jtmt_forecast.io.archive import archive_old_outputs, zip_shapefiles
from jtmt_forecast.io.gis import load_csv

ARCHIVE_SHAPEFILE_EXTENSIONS = (".shp", ".dbf", ".shx", ".cpg", ".prj")
ARCHIVE_EXCEL_EXTENSIONS = (".xlsx",)
ARCHIVE_CSV_EXTENSIONS = (".csv",)
ARCHIVE_ZIP_EXTENSIONS = (".zip",)

APPROVAL_COLUMN_MAP = {
    "Taz_num": "מספר איזור תנועה",
    "Name_hebre": "שם אזור תנועה",
    "main_sector": "מגזר",
    "classification_name": "תת סיווג",
    "hh_size": "גודל משק בית",
    "aprt_20": "יחידות דיור מצב קיים",
    "add_aprt": "תוספת יחידות דיור",
    "aprt": "סהכ יחידות דיור",
    "pop_without_dorms_yeshiva_20": "אוכלוסייה מצב קיים",
    "pop_without_dorms_yeshiva": "סך אוכלוסייה",
    "emp_not_okev_20": "מועסקים מצב קיים",
    "student_20": "תלמידים מצב קיים",
    "student": "סך הכל תלמידים",
    "uni_students_20": "סטודנטים מצב קיים",
    "uni_students": "סך הכל סטודנטים",
    "student_dorms_20": "מעונות סטודנטים מצב קיים",
    "student_dorms": "סך הכל מעונות סטודנטים",
    "emp_from_student": "חישוב מועסקים מתלמידים",
    "emp_from_uni_student": "חישוב מועסקים מסטודנטים",
    "student_yeshiva_and_kollim_20": "תלמידי ישיבות וכוללים מצב קיים",
    "student_yeshiva_and_kollim": "סך הכל תלמידי ישיבות וכוללים",
    "emp_from_Yeshiva_student": "חישוב מועסקים מתלמידי ישיבה",
    "emp_Education": "מועסקים בחינוך",
    "emp_okev": "מועסקים עוקבי אוכלוסייה",
    "add_emp_Business": "תוספת מועסקים במשרדים",
    "add_emp_Commerce": "תוספת מועסקים במסחר",
    "add_emp_Industry": "תוספת מועסקים בתעשייה",
    "add_emp_Public": "תוספת מועסקים בציבורי",
    "add_emp_Tourism": "תוספת מועסקים בתיירות",
    "total_emp": "סך מועסקים",
    "add_old_age_home": "תוספת בית אבות",
}

FORECAST_COL = [
    "TAZ",
    "Muni_Eng",
    "yosh",
    "in_jerusalem_metropolin",
    "jerusalem_city",
    "main_sector",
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
    "uni_students",
    "student_yeshiva_and_kollim",
    "pop_emp_employed",
    "slope",
    "urban",
]

FORMAT_NEEDED_COL = [
    "TAZ",
    "Muni_Eng",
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
    "slope",
    "urban",
]


def _layout(output_root: Path) -> dict[str, Path]:
    for_approval = output_root / "For_approval"
    local_output = for_approval / "local_output"
    local_output.mkdir(parents=True, exist_ok=True)
    for_approval.mkdir(parents=True, exist_ok=True)
    return {"root": output_root, "for_approval": for_approval, "local_output": local_output}


def write_taz_for_approval(forecast, output_root, file_date):
    paths = _layout(output_root)
    save_shp_path = paths["local_output"] / f"{file_date}_taz_for_approval.shp"
    col = [
        "Taz_num",
        "Name_hebre",
        "Muni_Eng",
        "main_sector",
        "classification_name",
        "Student_by_Classrooms",
        "geometry",
    ]
    archive_old_outputs(
        base_dir=paths["for_approval"],
        scenarios=["local_output"],
        extensions=ARCHIVE_SHAPEFILE_EXTENSIONS,
        name_contains="_taz_for_approval",
        match_basename_pattern=None,
    )
    forecast[col].to_file(save_shp_path, index=False, encoding="UTF-8")
    return save_shp_path


def write_new_taz_for_project(forecast, output_root, file_date):
    save_shp_path = Path(output_root) / f"{file_date}_new_taz_for_project.shp"
    archive_old_outputs(
        base_dir=output_root,
        scenarios=["."],
        extensions=ARCHIVE_SHAPEFILE_EXTENSIONS,
        name_contains="_new_taz_for_project",
        match_basename_pattern=None,
    )
    forecast[["Taz_num", "geometry"]].to_file(save_shp_path, index=False, encoding="UTF-8")
    return save_shp_path


def write_plans_and_zip(borders_index, taz_shp_path, output_root, file_date):
    paths = _layout(output_root)
    save_plans_polygons_path = paths["local_output"] / f"{file_date}_plans_polygons_for_approval.shp"
    archive_old_outputs(
        base_dir=paths["for_approval"],
        scenarios=["local_output"],
        extensions=ARCHIVE_SHAPEFILE_EXTENSIONS,
        name_contains="_plans_polygons_for_approval",
        match_basename_pattern=None,
    )
    borders_index.to_file(save_plans_polygons_path, index=False, encoding="UTF-8")
    save_for_approval_zip_path = paths["for_approval"] / f"{file_date}_taz_and_plans_polygons_for_approval.zip"
    archive_old_outputs(
        base_dir=output_root,
        scenarios=["For_approval"],
        extensions=ARCHIVE_ZIP_EXTENSIONS,
        name_contains="_taz_and_plans_polygons_for_approval",
        match_basename_pattern=None,
    )
    zip_shapefiles([taz_shp_path, save_plans_polygons_path], save_for_approval_zip_path)
    return save_plans_polygons_path, save_for_approval_zip_path


def write_approval_workbook(forecast, index_taz_split_breakdown, promoteres_df, output_root, forecast_version, year, file_date):
    paths = _layout(output_root)
    col = [
        "Taz_num",
        "Name_hebre",
        "main_sector",
        "classification_name",
        "hh_size",
        "aprt_20",
        "add_aprt",
        "aprt",
        "pop_without_dorms_yeshiva_20",
        "pop_without_dorms_yeshiva",
        "emp_not_okev_20",
        "student_20",
        "student",
    ]
    show_uni_students = (
        (forecast["add_uni_students"] > 0).any()
        or (forecast["uni_students_20"] > 0).any()
        or (forecast["student_dorms_20"] > 0).any()
    )
    if show_uni_students:
        col += ["uni_students_20", "uni_students", "student_dorms_20", "student_dorms"]
    col += ["emp_from_student"]
    if show_uni_students:
        col += ["emp_from_uni_student"]
    show_yeshiva = (forecast["student_yeshiva_and_kollim_20"] > 0).any()
    if show_yeshiva:
        col += ["student_yeshiva_and_kollim_20", "student_yeshiva_and_kollim", "emp_from_Yeshiva_student"]
    col += [
        "emp_Education",
        "emp_okev",
        "add_emp_Business",
        "add_emp_Commerce",
        "add_emp_Industry",
        "add_emp_Public",
        "add_emp_Tourism",
        "total_emp",
    ]
    if (forecast["add_old_age_home"] > 0).any():
        col += ["add_old_age_home"]

    save_excel_path = paths["for_approval"] / f"forecast_{forecast_version}_{year}_for_approval_{file_date}.xlsx"
    archive_old_outputs(
        base_dir=output_root,
        scenarios=["For_approval"],
        extensions=ARCHIVE_EXCEL_EXTENSIONS,
        name_contains=f"forecast_{forecast_version}_{year}_for_approval",
        match_basename_pattern=save_excel_path.name,
    )
    result = forecast[col].rename(columns=APPROVAL_COLUMN_MAP)
    rows_to_keep = [
        "m2_Industry_to_emp",
        "m2_Commerce_Hotel_to_emp",
        "m2_Business_to_emp",
        "m2_Public_to_emp",
        "m2_Tourism_to_emp",
        "emp_education_per_student",
        "emp_Education_per_uni_student",
        "emp_Education_per_Yeshiva_student",
        "old_age_home_fill",
        "uni_student_dorm_fill",
    ]
    filtered_promoteres_df = promoteres_df[promoteres_df["key"].isin(rows_to_keep)]
    with pd.ExcelWriter(save_excel_path) as writer:
        result.to_excel(writer, sheet_name="נתונים", index=True)
        index_taz_split_breakdown.to_excel(writer, sheet_name="חלוקה לאזורי תנועה", index=False)
        filtered_promoteres_df.to_excel(writer, sheet_name="מקדמי חישוב", index=False)

    uni_students_items = [
        ("מס' סטודנטים מצב קיים", forecast["uni_students_20"].sum()),
        ('סה"כ סטודנטים', forecast["uni_students"].sum()),
        ("סטודנטים במעונות מצב קיים", forecast["student_dorms_20"].sum()),
        ('סה"כ סטודנטים במעונות', forecast["student_dorms"].sum()),
    ] if show_uni_students else []
    yeshiva_items = [
        ("תלמידי ישיבות וכוללים מצב קיים", forecast["student_yeshiva_and_kollim_20"].sum()),
        ('סה"כ תלמידי ישיבות וכוללים', forecast["student_yeshiva_and_kollim"].sum()),
    ] if show_yeshiva else []
    emp_uni_student_items = [
        ("מס מקומות העבודה בעקבות סטודנטים", forecast["emp_from_uni_student"].sum()),
    ] if show_uni_students else []
    emp_yeshiva_student_items = [
        ("מס מקומות העבודה בעקבות תלמידי ישיבה", forecast["emp_from_Yeshiva_student"].sum()),
    ] if show_yeshiva else []
    sections = {
        'יח"ד': [
            ('סה"כ דירות מצב קיים 2020', forecast["aprt_20"].sum()),
            ('סה"כ תוספת יח"ד', forecast["add_aprt"].sum()),
            ('סה"כ דירות', forecast["aprt"].sum()),
        ],
        "אוכלוסייה": [
            ("אוכלוסייה מצב קיים", forecast["pop_without_dorms_yeshiva_20"].sum()),
            ("אוכלוסיה", forecast["pop_without_dorms_yeshiva"].sum()),
            ("סך מספר תלמידים", forecast["student"].sum()),
        ]
        + uni_students_items
        + yeshiva_items,
        "מועסקים": [
            ("מועסקים מצב קיים", forecast["emp_not_okev_20"].sum()),
            ("מס מקומות העבודה בעקבות תלמידים", forecast["emp_from_student"].sum()),
        ]
        + emp_uni_student_items
        + emp_yeshiva_student_items
        + [
            ("סך מקומות העבודה בחינוך", forecast["emp_Education"].sum()),
            ("תוספת מקומות עבודה בעקבות משקי בית", forecast["emp_okev"].sum()),
            ("תוספת מקומות עבודה משרדיים", forecast["add_emp_Business"].sum()),
            ("תוספת מקומות עבודה במסחר", forecast["add_emp_Commerce"].sum()),
            ("תוספת מקומות עבודה בעבודה ציבורית", forecast["add_emp_Public"].sum()),
            ("סך כל מקומות העבודה", forecast["total_emp"].sum()),
        ],
    }

    def format_summary_value(value):
        value = round(value, 0)
        return str(int(value)) if value == int(value) else str(value)

    save_summary_path = Path(str(save_excel_path).replace(".xlsx", "_summary.txt"))
    with open(save_summary_path, "w", encoding="utf-8") as f:
        for i, (title, items) in enumerate(sections.items()):
            if i > 0:
                f.write("\n")
            f.write(f"{title}\n")
            for label, value in items:
                f.write(f"{label}- {format_summary_value(value)}\n")

    explanation_text = f"""קובץ הסבר - תיקיית For_approval
===================================

שכבת אזורי תנועה (TAZ) - taz_for_approval.shp 
שכבת ה-GIS הסופית של אזורי התנועה.

שכבת גבולות התכניות (אינדקס) - plans_polygons_for_approval.shp 
שכבת ה-GIS של גבולות התכניות ששימשה לחלוקת נתוני התכניות בין אזורי התנועה.

קובץ מאוחד - taz_and_plans_polygons_for_approval.zip
קובץ זיפ המאחד את שכבת אזורי התנועה ואת שכבת גבולות התכניות, לנוחות פתיחה משותפת בתוכנת GIS.

קובץ התחזית הראשי - forecast_{forecast_version}_for_approval.xlsx
הקובץ המרכזי לבקרה, ובו שלושה גיליונות:
  • נתונים - התחזית המלאה לכל אזור תנועה, כולל נתוני מצב קיים (2020) לצד נתוני התחזית (יחידות דיור, אוכלוסייה, תלמידים, מועסקים ועוד).
  • חלוקה לאזורי תנועה - עבור כל תכנית מהאינדקס: אחוז החלוקה בין אזורי התנועה, הערך המקורי בתכנית והערך לאחר החלוקה, לכל קטגוריה (יח"ד, מ"ר, מועסקים וכו').
  • מקדמי חישוב - המקדמים ששימשו בחישובי התחזית (המרות שטח למקומות עבודה, אכלוס וכו').

קובץ סיכום - forecast_{forecast_version}_for_approval_summary.txt
סיכום מספרים כוללים על פני כל אזורי התנועה יחד: יח"ד, אוכלוסייה ומועסקים.
"""
    save_explanation_path = paths["for_approval"] / "קובץ הסבר.txt"
    with open(save_explanation_path, "w", encoding="utf-8") as f:
        f.write(explanation_text)

    for_us_cols = [
        "Taz_num",
        "Name_hebre",
        "Muni_Eng",
        "main_sector",
        "classification_name",
        "aprt_20",
        "add_aprt",
        "aprt",
        "hh_size",
        "pop_without_dorms_yeshiva",
        "pop_emp_employed",
        "student_20",
        "student",
        "uni_students_20",
        "add_uni_students",
        "uni_students",
        "student_dorms_20",
        "add_uni_dorms",
        "student_dorms",
        "student_yeshiva_and_kollim",
        "add_old_age_home",
        "emp_from_student",
        "emp_from_uni_student",
        "emp_from_Yeshiva_student",
        "emp_Education",
        "emp_okev",
        "add_emp_Business",
        "add_emp_Commerce",
        "add_emp_Industry",
        "add_emp_Public",
        "add_emp_Tourism",
        "total_emp",
    ]
    save_for_us_path = paths["local_output"] / f"for_us_{file_date}_forecast_{forecast_version}.xlsx"
    archive_old_outputs(
        base_dir=paths["for_approval"],
        scenarios=["local_output"],
        extensions=ARCHIVE_EXCEL_EXTENSIONS,
        name_contains="for_us_",
        match_basename_pattern=save_for_us_path.name,
    )
    forecast[for_us_cols].to_csv(save_for_us_path, index=False)
    return save_excel_path, save_summary_path, save_for_us_path


def write_model_csvs(forecast, catalog, output_root, year, file_date, forecast_version):
    year = int(year)
    if year == 2040:
        base_proj = load_csv(catalog.require("adhoc.base_2040"))
        puma = load_csv(catalog.require("adhoc.puma_2040"))
    elif year == 2030:
        base_proj = load_csv(catalog.require("adhoc.base_2030"))
        puma = load_csv(catalog.require("adhoc.puma_2030"))
    elif year == 2050:
        base_proj = load_csv(catalog.require("adhoc.base_2050"))
        puma = load_csv(catalog.require("adhoc.puma_2050"))
    else:
        raise ValueError("Year must be 2030 or 2040 or 2050.")

    forecast = apply_agg_taz(forecast)
    forecast.rename(columns={"Taz_num": "TAZ"}, inplace=True)
    # Preserve the original Hebrew mark in the PUMA CSV filename.
    save_puma_path = Path(output_root) / f"{file_date}_puma{year}_V4ֹ_{forecast_version}.csv"
    archive_old_outputs(
        base_dir=output_root,
        scenarios=["."],
        extensions=ARCHIVE_CSV_EXTENSIONS,
        name_contains=f"_puma{year}_v4",
        match_basename_pattern=save_puma_path.name,
    )
    delete_and_add_by_TAZ(forecast, puma).to_csv(save_puma_path, index=False)

    forecast_for_model = forecast[FORECAST_COL].copy()
    forecast_for_model.columns = FORMAT_NEEDED_COL
    final_base_proj = delete_and_add_by_TAZ(forecast_for_model, base_proj)
    save_scenario_path = Path(output_root) / f"{file_date}_project_scenario{year}_V4_{forecast_version}.csv"
    archive_old_outputs(
        base_dir=output_root,
        scenarios=["."],
        extensions=ARCHIVE_CSV_EXTENSIONS,
        name_contains=f"_project_scenario{year}_v4",
        match_basename_pattern=save_scenario_path.name,
    )
    final_base_proj.to_csv(save_scenario_path, index=False)
    return {
        "forecast": forecast,
        "base_proj": base_proj,
        "forecast_for_model": forecast_for_model,
        "final_base_proj": final_base_proj,
        "puma_path": save_puma_path,
        "scenario_path": save_scenario_path,
    }
