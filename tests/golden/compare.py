"""Golden comparison helpers for external customer fixtures and legacy outputs."""

from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

BASELINE_2020_COLUMNS = [
    "Taz_num",
    "Taz_name",
    "jeru_metro",
    "in_jerusal",
    "main_secto",
    "SCHN_NAME",
    "ENG_NAME_n",
    "zonetype",
    "Muni_Heb",
    "Sug_Muni",
    "CR_PNIM",
    "highBusine",
    "SCHOOLDIST",
    "Urban",
    "EIProp",
    "poly_puma",
    "F3",
    "F2",
    "F1",
    "agri",
    "Indus",
    "Com_hotel",
    "Business",
    "Public",
    "commuting",
    "ieold",
    "IEProp",
    "perScaled",
    "FreeBuffer",
    "PaidBuffer",
    "Rest_EmpBu",
    "searchtime",
    "walktime",
    "cost",
    "Agg_taz_nu",
    "area",
    "CITYCODE1",
    "CITYCODE2",
    "CITYCODE3",
    "CITYCODE4",
    "codeseq",
    "codeseqCon",
    "county",
    "majunivenr",
    "parktot",
    "superZone",
    "Taz1",
    "slope",
    "REGION",
    "yosh",
    "jerusalem_",
    "geometry",
    "SEA1",
    "SEA2",
    "SEA3",
    "UOA1",
    "UOA2",
    "UOA3",
    "ARA1",
    "ARA2",
    "ARA3",
    "student_chardi_not_gov",
    "student_arab_not_gov",
    "TOA1",
    "TOA2",
    "TOA3",
    "sector_for_chinuc",
    "student",
    "Univ_AR",
    "Univ_SE",
    "Univ_UO",
    "emp_uni",
    "univ",
    "yeshiva_dorms_pop_15",
    "yeshiva_dorms_pop_20",
    "yeshiva_dorms_pop_25",
    "yeshiva_dorms_pop_sum",
    "emp_from_Yeshiva_student",
    "Yeshiva",
    "Seminar_dorms_pop_15",
    "Seminar_dorms_pop_20",
    "Seminar_dorms_pop_25",
    "Seminar_dorms_pop_sum",
    "emp_from_Seminar_student",
    "Seminar",
    "kollim_demand",
    "add_from_kollim_demand",
    "student_yeshiva_and_kollim",
    "UO_Hi_Ed",
    "emp_UO_Hi_Ed",
    "UNIVENRORTHFEMALE",
    "UNIVENRORTHMALE",
    "jew",
    "emp_from_student",
    "emp_Education",
    "aprt_20",
    "pop",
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
    "hh_size",
    "student_dorms",
    "pop_without_dorms_yeshiva",
    "pop_20_just_from_aprt",
    "pop_25_just_from_aprt",
    "pop_check",
    "pop_15_just_from_aprt",
    "work_age",
    "under_work_age",
    "over_work_age",
    "pop_emp",
    "pop_emp_employed",
    "pop_emp_employed_out_of_jtmt_area",
    "taz_area",
    "okev",
    "emp_okev",
    "emp_not_okev",
    "total_emp",
    "check_emp_sum",
    "hh",
    "tazSector",
    "PUMA",
    "DISTRICT",
]

SCENARIOS = ("with_proj", "without_proj")
FILE_DATE = "261220"
TARGET_YEAR = 2040
TAZ_8659 = 8659
CATEGORICAL_FAIL_TAZ = (8651, 8655)
ALL_ZERO_ROW_TAZ = (8657, 8654, 8658)
MUNI_HEB_CUSTOMER_TAZ = (7826, 8121, 8131, 8141, 8142, 8143, 8144, 8861, 8863, 8864)

ENV_CUSTOMER = "JTMT_GOLDEN_CUSTOMER_DIR"
ENV_LEGACY = "JTMT_GOLDEN_LEGACY_OUTPUTS"
ENV_REFACTORED = "JTMT_GOLDEN_REFACTORED_OUTPUTS"
ENV_PUBLISHED = "JTMT_GOLDEN_PUBLISHED_DIR"
ENV_REPORT = "JTMT_GOLDEN_REPORT_PATH"


def _as_path(value: str | Path | None) -> Path | None:
    if value is None or str(value).strip() == "":
        return None
    return Path(value).expanduser().resolve()


def golden_paths_from_config(config) -> dict[str, Path | None]:
    def pick(option: str, env_name: str) -> Path | None:
        option_value = config.getoption(option, default=None)
        return _as_path(option_value or os.environ.get(env_name))

    return {
        "customer": pick("--customer-fixture", ENV_CUSTOMER),
        "legacy": pick("--legacy-outputs", ENV_LEGACY),
        "refactored": pick("--refactored-outputs", ENV_REFACTORED),
        "published": pick("--published-root", ENV_PUBLISHED),
        "report": pick("--golden-report", ENV_REPORT),
    }


def missing_required_paths(paths: dict[str, Path | None]) -> list[str]:
    missing = []
    for key in ("customer", "legacy", "refactored"):
        path = paths.get(key)
        if path is None or not path.exists():
            missing.append(key)
    return missing


def resolve_customer_root(path: Path) -> Path:
    path = Path(path)
    candidates = [
        path,
        path / "For_approval",
        path / "קבצי עבודה" / "תחזיות_דמוגרפיות",
    ]
    for candidate in candidates:
        if (candidate / "For_approval").exists() or candidate.name == "For_approval":
            return candidate if candidate.name != "For_approval" else candidate.parent
        nested = list(candidate.glob("**/תחזיות_דמוגרפיות"))
        if nested:
            return nested[0]
    raise FileNotFoundError(f"Could not resolve customer forecast directory from {path}")


def _scenario_token(scenario: str) -> str:
    return f"kfar_oranim_{scenario}"


def resolve_output_root(path: Path, scenario: str) -> Path:
    """Return a directory that contains scenario CSVs or For_approval outputs."""
    path = Path(path)
    token = _scenario_token(scenario)
    candidates = [
        path,
        path / scenario,
        path / scenario / "client",
        path / token,
        path / token / "1" / "outputs",
        path / "work" / token / "1" / "outputs",
        path / "client",
    ]
    for candidate in candidates:
        if not candidate.exists():
            continue
        if _looks_like_output_root(candidate, scenario):
            return candidate
    matches = [
        p
        for p in path.rglob(f"*project_scenario*{token}.csv")
        if "OLD" not in p.parts
    ]
    if matches:
        return matches[0].parent
    approval = [
        p
        for p in path.rglob(f"forecast_{token}_{TARGET_YEAR}_for_approval_{FILE_DATE}.xlsx")
        if "OLD" not in p.parts
    ]
    if approval:
        return approval[0].parent.parent if approval[0].parent.name == "For_approval" else approval[0].parent
    raise FileNotFoundError(f"Could not resolve {scenario} outputs from {path}")


def _looks_like_output_root(path: Path, scenario: str) -> bool:
    token = _scenario_token(scenario)
    scenario_csv = path / f"{FILE_DATE}_project_scenario{TARGET_YEAR}_V4_{token}.csv"
    approval = path / "For_approval" / f"forecast_{token}_{TARGET_YEAR}_for_approval_{FILE_DATE}.xlsx"
    return scenario_csv.exists() or approval.exists() or (path / "For_approval").exists()


def find_one(root: Path, pattern: str) -> Path:
    matches = [p for p in Path(root).rglob(pattern) if "OLD" not in p.parts]
    if not matches:
        raise FileNotFoundError(f"{pattern} not found under {root}")
    matches.sort(key=lambda p: (len(p.parts), str(p)))
    return matches[0]


def scenario_csv(root: Path, scenario: str) -> Path:
    token = _scenario_token(scenario)
    return find_one(root, f"{FILE_DATE}_project_scenario{TARGET_YEAR}_V4_{token}.csv")


def puma_csv(root: Path, scenario: str) -> Path:
    token = _scenario_token(scenario)
    matches = [
        p
        for p in Path(root).rglob(f"{FILE_DATE}_puma{TARGET_YEAR}_V4*{token}.csv")
        if "OLD" not in p.parts
    ]
    if not matches:
        raise FileNotFoundError(f"PUMA CSV for {scenario} not found under {root}")
    matches.sort(key=lambda p: (len(p.parts), str(p)))
    return matches[0]


def approval_xlsx(root: Path, scenario: str) -> Path:
    token = _scenario_token(scenario)
    return find_one(root, f"forecast_{token}_{TARGET_YEAR}_for_approval_{FILE_DATE}.xlsx")


def summary_txt(root: Path, scenario: str) -> Path:
    token = _scenario_token(scenario)
    return find_one(root, f"forecast_{token}_{TARGET_YEAR}_for_approval_{FILE_DATE}_summary.txt")


def checks_xlsx(root: Path, scenario: str) -> Path:
    token = _scenario_token(scenario)
    return find_one(root, f"{FILE_DATE}_checks_report{TARGET_YEAR}_V4_{token}.xlsx")


def baseline_xlsx(root: Path) -> Path:
    preferred = list(Path(root).rglob(f"2020_jtmt_forcast_full_{FILE_DATE}_with_taz_changes.xlsx"))
    preferred = [p for p in preferred if "OLD" not in p.parts]
    if preferred:
        preferred.sort(key=lambda p: (len(p.parts), str(p)))
        return preferred[0]
    return find_one(root, "2020_jtmt_forcast_full_*_with_taz_changes.xlsx")


def read_table(path: Path) -> pd.DataFrame:
    path = Path(path)
    if path.suffix.lower() == ".csv":
        return pd.read_csv(path)
    if path.suffix.lower() in {".xlsx", ".xls"}:
        return pd.read_excel(path)
    raise ValueError(f"Unsupported table: {path}")


def read_approval(path: Path) -> pd.DataFrame:
    df = pd.read_excel(path, sheet_name="נתונים", header=1)
    if "מספר איזור תנועה" not in df.columns:
        df = pd.read_excel(path, sheet_name="נתונים", header=0)
    return df.dropna(how="all")


def _normalize_key(series: pd.Series) -> pd.Series:
    numeric = pd.to_numeric(series, errors="coerce")
    if numeric.notna().all():
        return numeric.astype(int)
    return series.astype(str)


def compare_frames(
    left: pd.DataFrame,
    right: pd.DataFrame,
    key: str,
    *,
    rtol: float = 1e-9,
    atol: float = 1e-8,
) -> dict:
    left = left.copy()
    right = right.copy()
    result = {
        "rows_left": int(len(left)),
        "rows_right": int(len(right)),
        "cols_left": list(map(str, left.columns)),
        "cols_right": list(map(str, right.columns)),
        "cols_only_left": [c for c in left.columns if c not in right.columns],
        "cols_only_right": [c for c in right.columns if c not in left.columns],
        "column_order_match": list(left.columns) == list(right.columns),
        "keys_only_left": [],
        "keys_only_right": [],
        "value_diffs": [],
        "n_diff_cols": 0,
    }
    if key not in left.columns or key not in right.columns:
        result["error"] = f"missing key {key}"
        return result

    left["_key"] = _normalize_key(left[key])
    right["_key"] = _normalize_key(right[key])
    left_keys = set(left["_key"])
    right_keys = set(right["_key"])
    result["keys_only_left"] = sorted(left_keys - right_keys, key=str)
    result["keys_only_right"] = sorted(right_keys - left_keys, key=str)

    shared_cols = [c for c in left.columns if c in right.columns and c not in {key, "_key"}]
    merged = left.merge(right, on="_key", how="inner", suffixes=("_left", "_right"))
    diffs = []
    for col in shared_cols:
        lcol = f"{col}_left" if f"{col}_left" in merged.columns else col
        rcol = f"{col}_right" if f"{col}_right" in merged.columns else col
        if lcol not in merged.columns or rcol not in merged.columns:
            continue
        lv = merged[lcol]
        rv = merged[rcol]
        if pd.api.types.is_numeric_dtype(lv) and pd.api.types.is_numeric_dtype(rv):
            both_na = lv.isna() & rv.isna()
            close = np.isclose(lv.astype(float), rv.astype(float), rtol=rtol, atol=atol, equal_nan=True)
            mismatch = ~(close | both_na)
        else:
            lv_s = lv.astype(str).where(lv.notna(), "")
            rv_s = rv.astype(str).where(rv.notna(), "")
            mismatch = lv_s != rv_s
        n = int(mismatch.sum())
        if n:
            examples = []
            sample = merged.loc[mismatch, ["_key", lcol, rcol]].head(5)
            for _, row in sample.iterrows():
                examples.append(
                    {
                        key: _jsonable(row["_key"]),
                        f"{col}_left": _jsonable(row[lcol]),
                        f"{col}_right": _jsonable(row[rcol]),
                    }
                )
            diffs.append({"col": col, "n": n, "examples": examples})
    result["value_diffs"] = diffs
    result["n_diff_cols"] = len(diffs)
    result["match"] = (
        not result["cols_only_left"]
        and not result["cols_only_right"]
        and result["column_order_match"]
        and not result["keys_only_left"]
        and not result["keys_only_right"]
        and result["n_diff_cols"] == 0
        and result["rows_left"] == result["rows_right"]
    )
    return result


def _jsonable(value):
    if pd.isna(value):
        return None
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        return float(value)
    return value if isinstance(value, (str, int, float, bool)) else str(value)


def compare_baseline(left_path: Path, right_path: Path) -> dict:
    left = read_table(left_path)
    right = read_table(right_path)
    comparison = compare_frames(left, right, "Taz_num")
    comparison["left_ncols"] = int(left.shape[1])
    comparison["right_ncols"] = int(right.shape[1])
    comparison["schema_136"] = list(left.columns) == BASELINE_2020_COLUMNS and list(right.columns) == BASELINE_2020_COLUMNS
    return comparison


def muni_heb_diffs(left: pd.DataFrame, right: pd.DataFrame) -> dict:
    merged = left[["Taz_num", "Muni_Heb"]].merge(
        right[["Taz_num", "Muni_Heb"]], on="Taz_num", suffixes=("_left", "_right")
    )
    left_s = merged["Muni_Heb_left"].astype(str).where(merged["Muni_Heb_left"].notna(), "")
    right_s = merged["Muni_Heb_right"].astype(str).where(merged["Muni_Heb_right"].notna(), "")
    bad = merged.loc[left_s != right_s]
    diffs = []
    for _, row in bad.iterrows():
        diffs.append(
            {
                "taz": int(row["Taz_num"]),
                "left": None if pd.isna(row["Muni_Heb_left"]) else str(row["Muni_Heb_left"]),
                "right": None if pd.isna(row["Muni_Heb_right"]) else str(row["Muni_Heb_right"]),
            }
        )
    return {"n": len(diffs), "diffs": diffs}


def taz_row(df: pd.DataFrame, key: str, taz: int) -> dict | None:
    keys = _normalize_key(df[key])
    hit = df.loc[keys == taz]
    if hit.empty:
        return None
    record = hit.iloc[0].to_dict()
    return {str(k): _jsonable(v) for k, v in record.items()}


def checks_status(path: Path) -> list[dict]:
    df = pd.read_excel(path)
    records = df.to_dict(orient="records")
    out = []
    for row in records:
        out.append({str(k): _jsonable(v) for k, v in row.items()})
    return out


def check_named(rows: list[dict], name: str) -> dict | None:
    for row in rows:
        if row.get("check") == name:
            return row
    return None


def published_outputs_exist(published_root: Path | None, scenario: str) -> bool:
    if published_root is None or not Path(published_root).exists():
        return False
    token = _scenario_token(scenario)
    root = Path(published_root)
    return any(root.rglob(f"*{token}*"))


def write_report(path: Path, payload: dict) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
