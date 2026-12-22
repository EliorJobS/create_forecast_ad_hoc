"""Municipality government student counts. Later notebooks do not read the Excel."""

from __future__ import annotations

import pandas as pd

from jtmt_forecast.io.gis import load_excel, load_shp


def run_gov_students(paths):
    muni_JTMT = load_shp(paths.current_bg / "muni_under_JTMT_ITM.shp")
    muni_JTMT = muni_JTMT[["CR_PNIM", "Muni_Heb"]]
    muni_JTMT["CR_PNIM"] = muni_JTMT["CR_PNIM"].astype(int)
    df1 = load_excel(paths.current_bg, "cbs_student_2020_by_muni_3")
    df2 = load_excel(paths.current_bg, "cbs_student_2020_by_muni_1")
    df3 = load_excel(paths.current_bg, "cbs_student_2020_by_muni_2")
    student_gov_by_muni = pd.concat([df1, df2, df3])
    col = [
        "סמל_יישוב",
        "תלמידים_בבתי_ספר_יסודיים_תש_ף_2019_20",
        "תלמידים_בחטיבות_ביניים_תש_ף_2019_20",
        "תלמידים_בבתי_ספר_תיכוניים_תש_ף_2019_20",
    ]
    student_gov_by_muni = student_gov_by_muni[col]
    student_gov_by_muni = student_gov_by_muni.merge(muni_JTMT, left_on="סמל_יישוב", right_on="CR_PNIM")
    student_gov_by_muni = student_gov_by_muni.drop_duplicates(subset="CR_PNIM", keep="first")
    col = [
        "תלמידים_בבתי_ספר_יסודיים_תש_ף_2019_20",
        "תלמידים_בחטיבות_ביניים_תש_ף_2019_20",
        "תלמידים_בבתי_ספר_תיכוניים_תש_ף_2019_20",
    ]
    student_gov_by_muni["student_gov"] = student_gov_by_muni[col].sum(axis=1)
    student_gov_by_muni.to_excel(paths.current_intermediates / "gov_muni_students.xlsx")
    return student_gov_by_muni
