"""Port of project_scenario_checks.py. Rule logic is unchanged."""

import pandas as pd

ERROR = "ERROR"
WARNING = "WARNING"

AGE_COLS = [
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
]

EMP_COLS = ["indus", "com_hotel", "business", "public", "education", "agri"]

REQUIRED_COLS = (
    ["TAZ", "yosh", "in_jerusalem_metropolin", "jerusalem_city", "sector", "hh_total", "pop"]
    + AGE_COLS
    + ["emp_tot"]
    + EMP_COLS
    + ["student", "univ", "UO_Hi_Ed", "pop_emp_employed", "slope", "urban"]
)

CODE_COLS = ["TAZ", "yosh", "in_jerusalem_metropolin", "jerusalem_city", "slope", "urban"]

CATEGORY_COLS = ["yosh", "in_jerusalem_metropolin", "jerusalem_city", "urban", "slope"]

BASE_YEAR_COLS = {
    "Taz_num": "TAZ",
    "yosh": "yosh",
    "jeru_metro": "in_jerusalem_metropolin",
    "jerusalem_": "jerusalem_city",
    "main_secto": "sector",
    "Urban": "urban",
    "slope": "slope",
    "pop": "pop",
    "hh": "hh_total",
    "total_emp": "emp_tot",
}

EXCLUDED_SECTORS = ["Palestinian"]


def _without_excluded_sectors(df):
    return df[~df["sector"].isin(EXCLUDED_SECTORS)]


def _base_year_in_output_names(base_year_df):
    return base_year_df[list(BASE_YEAR_COLS)].rename(columns=BASE_YEAR_COLS)


def _changed_columns(df, ref_df, cols):
    df = df.set_index("TAZ")[cols]
    ref = ref_df.set_index("TAZ")[cols]
    common_taz = ref.index.intersection(df.index)
    df, ref = df.loc[common_taz], ref.loc[common_taz]

    changed = (df != ref) & ~(df.isna() & ref.isna())
    changed = changed[changed.any(axis=1)]
    return pd.DataFrame(
        {
            "TAZ": changed.index,
            "changed_columns": [", ".join(row.index[row]) for _, row in changed.iterrows()],
        }
    )


def check_required_columns(df):
    missing = [c for c in REQUIRED_COLS if c not in df.columns]
    return pd.DataFrame({"missing_column": missing})


def check_unique_taz(df):
    return df[df["TAZ"].duplicated(keep=False)]


def check_no_nulls(df):
    return df[df[REQUIRED_COLS].isna().any(axis=1)]


def check_no_negatives(df):
    num_cols = df[REQUIRED_COLS].select_dtypes("number").columns
    return df[(df[num_cols] < 0).any(axis=1)]


def check_all_zero_row(df, new_taz):
    df = df[df["TAZ"].isin(new_taz)]
    num_cols = [c for c in df[REQUIRED_COLS].select_dtypes("number").columns if c not in CODE_COLS]
    return df.loc[(df[num_cols] == 0).all(axis=1), ["TAZ", "sector"]]


def check_pop_equals_age_sum(df, tolerance=15):
    df = _without_excluded_sectors(df)
    df = df.assign(age_sum_diff=(df["pop"] - df[AGE_COLS].sum(axis=1)).abs())
    return df.loc[df["age_sum_diff"] > tolerance, ["TAZ", "sector", "pop", "age_sum_diff"]]


def check_emp_tot_equals_emp_sum(df, tolerance=5):
    df = df.assign(emp_sum_diff=(df["emp_tot"] - df[EMP_COLS].sum(axis=1)).abs())
    return df.loc[df["emp_sum_diff"] > tolerance, ["TAZ", "sector", "emp_tot", "emp_sum_diff"]]


def check_pop_without_hh(df):
    df = _without_excluded_sectors(df)
    return df.loc[(df["pop"] > 0) & (df["hh_total"] == 0), ["TAZ", "sector", "pop", "hh_total"]]


def check_hh_without_pop(df):
    df = _without_excluded_sectors(df)
    return df.loc[(df["hh_total"] > 0) & (df["pop"] == 0), ["TAZ", "sector", "pop", "hh_total"]]


def check_hh_size_range(df, min_size=1, max_size=8):
    df = _without_excluded_sectors(df)
    df = df[df["hh_total"] > 0]
    df = df.assign(hh_size=df["pop"] / df["hh_total"])
    return df.loc[
        (df["hh_size"] < min_size) | (df["hh_size"] > max_size),
        ["TAZ", "sector", "pop", "hh_total", "hh_size"],
    ]


def check_taz_missing_vs_base(df, base_df):
    return base_df.loc[~base_df["TAZ"].isin(df["TAZ"]), ["TAZ", "sector"]]


def check_row_count_vs_base(df, base_df):
    if len(df) >= len(base_df):
        return pd.DataFrame()
    return pd.DataFrame({"rows": [len(df)], "rows_base": [len(base_df)]})


def check_unchanged_vs_base(df, base_df, new_taz):
    cols = [c for c in REQUIRED_COLS if c != "TAZ"]
    return _changed_columns(df[~df["TAZ"].isin(new_taz)], base_df, cols)


def check_categorical_new_taz(df, base_df, new_taz, base_year_df=None):
    new = df[df["TAZ"].isin(new_taz)]
    in_base = new["TAZ"].isin(base_df["TAZ"])
    result = _changed_columns(new[in_base], base_df, CATEGORY_COLS).assign(compared_to="base")
    if base_year_df is not None:
        vs_2020 = _changed_columns(
            new[~in_base], _base_year_in_output_names(base_year_df), CATEGORY_COLS
        ).assign(compared_to="2020")
        result = pd.concat([result, vs_2020], ignore_index=True)
    return result


def check_pop_kept_vs_base_year(df, base_year_df, min_pop=1):
    base_year = _base_year_in_output_names(base_year_df)[["TAZ", "pop"]].rename(
        columns={"pop": "pop_2020"}
    )
    merged = df[["TAZ", "sector", "pop"]].merge(base_year, on="TAZ")
    return merged[(merged["pop_2020"] >= min_pop) & (merged["pop"] == 0)]


def check_totals_vs_base_year(df, base_year_df):
    base_year = _base_year_in_output_names(base_year_df)
    totals = pd.DataFrame(
        [
            {"column": c, "total_2020": base_year[c].sum(), "total": df[c].sum()}
            for c in ["pop", "hh_total", "emp_tot"]
        ]
    )
    return totals[totals["total"] < totals["total_2020"]]


EDU_EMP_COLS = ["emp_from_student", "emp_from_Yeshiva_student", "emp_from_uni_student"]


def check_emp_education_equals_sum(approval_df, tolerance=0.01):
    df = approval_df.assign(
        emp_sum_diff=(approval_df["emp_Education"] - approval_df[EDU_EMP_COLS].sum(axis=1)).abs()
    )
    return df.loc[df["emp_sum_diff"] > tolerance, ["TAZ", "emp_Education", "emp_sum_diff"]]


CHECKS = [
    ("required_columns", ERROR, "כל העמודות הנדרשות קיימות", check_required_columns),
    ("unique_taz", ERROR, "אין TAZ כפול", check_unique_taz),
    ("no_nulls", ERROR, "אין ערכים חסרים", check_no_nulls),
    ("no_negatives", ERROR, "אין ערכים שליליים", check_no_negatives),
    ("pop_equals_age_sum", WARNING, "pop שווה לסכום קבוצות הגיל", check_pop_equals_age_sum),
    ("emp_tot_equals_emp_sum", WARNING, "emp_tot שווה לסכום ענפי התעסוקה", check_emp_tot_equals_emp_sum),
    ("pop_without_hh", WARNING, "אין אוכלוסייה ללא משקי בית", check_pop_without_hh),
    ("hh_without_pop", WARNING, "אין משקי בית ללא אוכלוסייה", check_hh_without_pop),
    ("hh_size_range", WARNING, "גודל משק בית בטווח סביר", check_hh_size_range),
]


def run_all_checks(df, base_df=None, new_taz=None, base_year_df=None, approval_df=None):
    checks = list(CHECKS)
    if base_df is not None:
        checks.append(
            (
                "taz_missing_vs_base",
                WARNING,
                "כל ה-TAZ שבקובץ הבסיס קיימים בתוצר",
                lambda d: check_taz_missing_vs_base(d, base_df),
            )
        )
        checks.append(
            (
                "row_count_vs_base",
                WARNING,
                "מספר השורות בתוצר לא קטן ממספר השורות בקובץ הבסיס",
                lambda d: check_row_count_vs_base(d, base_df),
            )
        )
    if new_taz is not None:
        checks.append(
            (
                "all_zero_row",
                WARNING,
                "אין TAZ חדש שכל הערכים הכמותיים בו אפס",
                lambda d: check_all_zero_row(d, new_taz),
            )
        )
    if base_df is not None and new_taz is not None:
        checks.append(
            (
                "unchanged_vs_base",
                ERROR,
                "TAZ שלא בתחזית החדשה זהים לקובץ הבסיס",
                lambda d: check_unchanged_vs_base(d, base_df, new_taz),
            )
        )
        checks.append(
            (
                "categorical_new_taz",
                ERROR,
                "עמודות הסיווג של TAZ בתחזית לא השתנו",
                lambda d: check_categorical_new_taz(d, base_df, new_taz, base_year_df),
            )
        )
    if base_year_df is not None:
        checks.append(
            (
                "pop_kept_vs_2020",
                WARNING,
                "TAZ שהייתה בו אוכלוסייה ב-2020 נשאר עם אוכלוסייה",
                lambda d: check_pop_kept_vs_base_year(d, base_year_df),
            )
        )
        checks.append(
            (
                "totals_vs_2020",
                ERROR,
                "סך האוכלוסייה, משקי הבית והמועסקים לא ירד מ-2020",
                lambda d: check_totals_vs_base_year(d, base_year_df),
            )
        )
    if approval_df is not None:
        checks.append(
            (
                "emp_education_equals_sum",
                WARNING,
                "for approval: מועסקים בחינוך שווה לסכום המועסקים מתלמידים, מתלמידי ישיבה ומסטודנטים",
                lambda d: check_emp_education_equals_sum(approval_df),
            )
        )

    summary_rows = []
    details = {}
    for name, severity, description, func in checks:
        try:
            failed = func(df)
            status = "PASS" if failed.empty else "FAIL"
        except Exception as e:
            failed = pd.DataFrame({"exception": [repr(e)]})
            status = "CRASH"

        example_taz = list(failed["TAZ"].head(5)) if "TAZ" in failed.columns else []
        summary_rows.append(
            {
                "check": name,
                "severity": severity,
                "description": description,
                "status": status,
                "n_failed": 0 if status == "PASS" else len(failed),
                "example_taz": example_taz,
            }
        )
        if status != "PASS":
            details[name] = failed

    return pd.DataFrame(summary_rows), details


def save_checks_report(summary, details, path):
    with pd.ExcelWriter(path) as writer:
        summary.to_excel(writer, sheet_name="summary", index=False)
        for name, failed in details.items():
            failed.to_excel(writer, sheet_name=name[:31], index=False)


def raise_if_errors(summary):
    errors = summary[(summary["severity"] == ERROR) & (summary["status"] != "PASS")]
    if not errors.empty:
        raise ValueError("בקרות שנכשלו: {}".format(", ".join(errors["check"])))
