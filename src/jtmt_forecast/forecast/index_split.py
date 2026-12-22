"""Root index split and client breakdown table from main.ipynb cells 40-51."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from jtmt_forecast.io.gis import load_excel, load_shp
from jtmt_forecast.io.paths import remove_invisible_marks
from jtmt_forecast.spatial.overlay import split_index_by_taz_root

SPLIT_COLS = [
    "add_uni_dorms",
    "add_old_age_home",
    "add_aprt",
    "Commerce_m2",
    "Business_m2",
    "Tourism_m2",
    "Public_m2",
    "Industry_m2",
    "emp_Public",
    "emp_Education",
    "emp_Commerce",
    "emp_Business",
    "emp_Industry",
    "emp_Tourism",
    "Classrooms",
    "add_uni_students",
]

SPLIT_COLUMN_MAP = {
    "Taz_num": "מספר אזור תנועה",
    "id": "מזהה תכנית",
    "precent_split_to_taz": "אחוז חלוקה לאזור התנועה",
    "add_uni_dorms_before_split": "תוספת מעונות סטודנטים - תכנית מקורית",
    "add_uni_dorms": "תוספת מעונות סטודנטים - לאחר חלוקה",
    "add_old_age_home_before_split": "תוספת בית אבות - תכנית מקורית",
    "add_old_age_home": "תוספת בית אבות - לאחר חלוקה",
    "add_aprt_before_split": "תוספת יחידות דיור - תכנית מקורית",
    "add_aprt": "תוספת יחידות דיור - לאחר חלוקה",
    "Commerce_m2_before_split": 'תוספת מ"ר מסחר - תכנית מקורית',
    "Commerce_m2": 'תוספת מ"ר מסחר - לאחר חלוקה',
    "Business_m2_before_split": 'תוספת מ"ר משרדים - תכנית מקורית',
    "Business_m2": 'תוספת מ"ר משרדים - לאחר חלוקה',
    "Tourism_m2_before_split": 'תוספת מ"ר תיירות - תכנית מקורית',
    "Tourism_m2": 'תוספת מ"ר תיירות - לאחר חלוקה',
    "Public_m2_before_split": 'תוספת מ"ר ציבורי - תכנית מקורית',
    "Public_m2": 'תוספת מ"ר ציבורי - לאחר חלוקה',
    "Industry_m2_before_split": 'תוספת מ"ר תעשייה - תכנית מקורית',
    "Industry_m2": 'תוספת מ"ר תעשייה - לאחר חלוקה',
    "emp_Public_before_split": "תוספת מועסקים בציבורי - תכנית מקורית",
    "emp_Public": "תוספת מועסקים בציבורי - לאחר חלוקה",
    "emp_Education_before_split": "תוספת מועסקים בחינוך - תכנית מקורית",
    "emp_Education": "תוספת מועסקים בחינוך - לאחר חלוקה",
    "emp_Commerce_before_split": "תוספת מועסקים במסחר - תכנית מקורית",
    "emp_Commerce": "תוספת מועסקים במסחר - לאחר חלוקה",
    "emp_Business_before_split": "תוספת מועסקים במשרדים - תכנית מקורית",
    "emp_Business": "תוספת מועסקים במשרדים - לאחר חלוקה",
    "emp_Industry_before_split": "תוספת מועסקים בתעשייה - תכנית מקורית",
    "emp_Industry": "תוספת מועסקים בתעשייה - לאחר חלוקה",
    "emp_Tourism_before_split": "תוספת מועסקים בתיירות - תכנית מקורית",
    "emp_Tourism": "תוספת מועסקים בתיירות - לאחר חלוקה",
    "Classrooms_before_split": "תוספת כיתות לימוד - תכנית מקורית",
    "Classrooms": "תוספת כיתות לימוד - לאחר חלוקה",
    "add_uni_students_before_split": "תוספת סטודנטים - תכנית מקורית",
    "add_uni_students": "תוספת סטודנטים - לאחר חלוקה",
}


def load_index_inputs(client_dir, index_with_poten, index_file_stem, fallback_dir=None):
    search_roots = [Path(client_dir)]
    if fallback_dir is not None:
        search_roots.append(Path(fallback_dir))
    reference_tabels = None
    shp_name = "gvul_index.shp" if index_with_poten == 0 else "gvul_index_with_ponten.shp"
    for root in search_roots:
        candidate = root / "For_approval" / "Reference_tabels"
        if (candidate / "shp" / shp_name).exists() and (candidate / f"{index_file_stem}.xlsx").exists():
            reference_tabels = candidate
            break
    if reference_tabels is None:
        reference_tabels = Path(client_dir) / "For_approval" / "Reference_tabels"
    borders_index = load_shp(reference_tabels / "shp" / shp_name)
    remove_invisible_marks(reference_tabels)
    index = load_excel(reference_tabels, index_file_stem)
    index = pd.merge(borders_index, index, on="id", how="right")
    return borders_index, index


def split_and_breakdown(index, forecast):
    index = split_index_by_taz_root(index, forecast, 0.05, SPLIT_COLS)
    breakdown_cols = ["Taz_num", "id", "share_used"]
    value_cols = []
    for c in SPLIT_COLS:
        value_cols += ["{}_before_split".format(c), c]
    index_taz_split_breakdown = index[breakdown_cols + value_cols].rename(
        columns={"share_used": "precent_split_to_taz"}
    )
    cols_with_data = [
        c
        for c in SPLIT_COLS
        if (index_taz_split_breakdown["{}_before_split".format(c)].fillna(0) != 0).any()
    ]
    final_cols = ["Taz_num", "id", "precent_split_to_taz"]
    for c in cols_with_data:
        final_cols += ["{}_before_split".format(c), c]
    index_taz_split_breakdown = (
        index_taz_split_breakdown[final_cols].sort_values("Taz_num").reset_index(drop=True)
    )
    index_taz_split_breakdown["precent_split_to_taz"] = index_taz_split_breakdown[
        "precent_split_to_taz"
    ].round(2)
    for c in cols_with_data:
        index_taz_split_breakdown["{}_before_split".format(c)] = index_taz_split_breakdown[
            "{}_before_split".format(c)
        ].round(0)
        index_taz_split_breakdown[c] = index_taz_split_breakdown[c].round(0)
    index_taz_split_breakdown = index_taz_split_breakdown.rename(columns=SPLIT_COLUMN_MAP)
    return index, index_taz_split_breakdown
