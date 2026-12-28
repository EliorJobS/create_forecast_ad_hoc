"""Golden comparison against original-engine outputs and customer fixtures.

Refactoring defects are asserted against original 722d2c0 outputs.
Customer-package discrepancies are recorded separately and do not fail
the refactor match tests.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from tests.golden.compare import (
    BASELINE_2020_COLUMNS,
    ALL_ZERO_ROW_TAZ,
    CATEGORICAL_FAIL_TAZ,
    FILE_DATE,
    MUNI_HEB_CUSTOMER_TAZ,
    SCENARIOS,
    TAZ_8659,
    approval_xlsx,
    baseline_xlsx,
    checks_xlsx,
    checks_status,
    check_named,
    compare_baseline,
    compare_frames,
    golden_paths_from_config,
    missing_required_paths,
    muni_heb_diffs,
    puma_csv,
    published_outputs_exist,
    read_approval,
    read_table,
    resolve_customer_root,
    resolve_output_root,
    scenario_csv,
    summary_txt,
    taz_row,
    write_report,
)

pytestmark = pytest.mark.golden


def _require_golden(pytestconfig):
    paths = golden_paths_from_config(pytestconfig)
    missing = missing_required_paths(paths)
    if missing:
        pytest.skip(
            "Golden fixtures are external. Set --customer-fixture/--legacy-outputs/"
            "--refactored-outputs or JTMT_GOLDEN_CUSTOMER_DIR, "
            "JTMT_GOLDEN_LEGACY_OUTPUTS, and JTMT_GOLDEN_REFACTORED_OUTPUTS. "
            f"Missing: {', '.join(missing)}"
        )
    resolved = {
        "customer": resolve_customer_root(paths["customer"]),
        "legacy": {scenario: resolve_output_root(paths["legacy"], scenario) for scenario in SCENARIOS},
        "refactored": {
            scenario: resolve_output_root(paths["refactored"], scenario) for scenario in SCENARIOS
        },
        "published": paths["published"],
        "report": paths["report"]
        or (Path(paths["refactored"]) / "golden_regression_report.json"),
    }
    return resolved


def _assert_match(comparison: dict, label: str) -> None:
    assert comparison.get("match"), f"{label} mismatch: {comparison}"


@pytest.fixture(scope="module")
def golden(pytestconfig):
    return _require_golden(pytestconfig)


def test_schema_constant_is_legacy_136():
    assert len(BASELINE_2020_COLUMNS) == 136
    assert "pop_check" in BASELINE_2020_COLUMNS
    assert "check_emp_sum" in BASELINE_2020_COLUMNS


@pytest.mark.parametrize("scenario", SCENARIOS)
def test_refactored_scenario_csv_matches_legacy(golden, scenario):
    left = read_table(scenario_csv(golden["legacy"][scenario], scenario))
    right = read_table(scenario_csv(golden["refactored"][scenario], scenario))
    _assert_match(compare_frames(left, right, "TAZ"), f"{scenario} scenario CSV")


@pytest.mark.parametrize("scenario", SCENARIOS)
def test_refactored_puma_csv_matches_legacy(golden, scenario):
    left = read_table(puma_csv(golden["legacy"][scenario], scenario))
    right = read_table(puma_csv(golden["refactored"][scenario], scenario))
    key = "TAZ" if "TAZ" in left.columns else left.columns[0]
    _assert_match(compare_frames(left, right, key), f"{scenario} PUMA CSV")


@pytest.mark.parametrize("scenario", SCENARIOS)
def test_refactored_approval_matches_legacy(golden, scenario):
    left = read_approval(approval_xlsx(golden["legacy"][scenario], scenario))
    right = read_approval(approval_xlsx(golden["refactored"][scenario], scenario))
    _assert_match(compare_frames(left, right, "מספר איזור תנועה"), f"{scenario} approval")
    left_summary = summary_txt(golden["legacy"][scenario], scenario).read_text(encoding="utf-8")
    right_summary = summary_txt(golden["refactored"][scenario], scenario).read_text(encoding="utf-8")
    assert left_summary == right_summary


def test_baseline_workbook_matches_legacy_136_columns(golden):
    legacy = baseline_xlsx(golden["legacy"]["with_proj"])
    refactored = baseline_xlsx(golden["refactored"]["with_proj"])
    comparison = compare_baseline(legacy, refactored)
    assert comparison["left_ncols"] == 136
    assert comparison["right_ncols"] == 136
    assert comparison["schema_136"]
    _assert_match(comparison, "2020 baseline workbook")
    left = read_table(legacy)
    right = read_table(refactored)
    assert list(right.columns) == BASELINE_2020_COLUMNS
    pd.testing.assert_series_equal(
        left["pop_check"].reset_index(drop=True),
        right["pop_check"].reset_index(drop=True),
        check_names=False,
    )
    pd.testing.assert_series_equal(
        left["check_emp_sum"].reset_index(drop=True),
        right["check_emp_sum"].reset_index(drop=True),
        check_names=False,
        check_exact=False,
        rtol=1e-9,
        atol=1e-8,
    )


def test_taz_8659_behavior_matches_legacy(golden):
    for scenario in SCENARIOS:
        legacy_scenario = read_table(scenario_csv(golden["legacy"][scenario], scenario))
        ref_scenario = read_table(scenario_csv(golden["refactored"][scenario], scenario))
        assert taz_row(legacy_scenario, "TAZ", TAZ_8659) is not None
        assert taz_row(ref_scenario, "TAZ", TAZ_8659) == taz_row(legacy_scenario, "TAZ", TAZ_8659)

        legacy_approval = read_approval(approval_xlsx(golden["legacy"][scenario], scenario))
        ref_approval = read_approval(approval_xlsx(golden["refactored"][scenario], scenario))
        legacy_row = taz_row(legacy_approval, "מספר איזור תנועה", TAZ_8659)
        ref_row = taz_row(ref_approval, "מספר איזור תנועה", TAZ_8659)
        assert legacy_row is not None
        assert ref_row == legacy_row
        assert legacy_row["יחידות דיור מצב קיים"] != 0
        assert legacy_row["אוכלוסייה מצב קיים"] != 0

    legacy_base = read_table(baseline_xlsx(golden["legacy"]["with_proj"]))
    ref_base = read_table(baseline_xlsx(golden["refactored"]["with_proj"]))
    legacy_8659 = taz_row(legacy_base, "Taz_num", TAZ_8659)
    ref_8659 = taz_row(ref_base, "Taz_num", TAZ_8659)
    assert legacy_8659 is not None
    assert ref_8659["pop"] == pytest.approx(legacy_8659["pop"])
    assert ref_8659["pop"] == pytest.approx(201.2187948765193)


def test_muni_heb_matches_legacy_including_newlines(golden):
    legacy = read_table(baseline_xlsx(golden["legacy"]["with_proj"]))
    refactored = read_table(baseline_xlsx(golden["refactored"]["with_proj"]))
    diffs = muni_heb_diffs(legacy, refactored)
    assert diffs["n"] == 0, diffs


@pytest.mark.parametrize("scenario", SCENARIOS)
def test_categorical_new_taz_rule_matches_legacy(golden, scenario):
    legacy_checks = checks_status(checks_xlsx(golden["legacy"][scenario], scenario))
    ref_checks = checks_status(checks_xlsx(golden["refactored"][scenario], scenario))
    legacy_rule = check_named(legacy_checks, "categorical_new_taz")
    ref_rule = check_named(ref_checks, "categorical_new_taz")
    assert legacy_rule is not None and ref_rule is not None
    assert legacy_rule["status"] == "FAIL"
    assert ref_rule["status"] == "FAIL"
    assert legacy_rule["severity"] == "ERROR"
    assert ref_rule["severity"] == "ERROR"
    assert legacy_rule["n_failed"] == ref_rule["n_failed"] == 2
    for taz in CATEGORICAL_FAIL_TAZ:
        assert str(taz) in str(legacy_rule["example_taz"])
        assert str(taz) in str(ref_rule["example_taz"])


@pytest.mark.parametrize("scenario", SCENARIOS)
def test_all_zero_row_warning_matches_legacy(golden, scenario):
    legacy_checks = checks_status(checks_xlsx(golden["legacy"][scenario], scenario))
    ref_checks = checks_status(checks_xlsx(golden["refactored"][scenario], scenario))
    legacy_rule = check_named(legacy_checks, "all_zero_row")
    ref_rule = check_named(ref_checks, "all_zero_row")
    assert legacy_rule is not None and ref_rule is not None
    assert legacy_rule["severity"] == "WARNING"
    assert ref_rule["severity"] == "WARNING"
    assert legacy_rule["status"] == ref_rule["status"]
    assert legacy_rule["n_failed"] == ref_rule["n_failed"]
    if scenario == "without_proj":
        assert ref_rule["status"] == "FAIL"
        assert ref_rule["n_failed"] == 3
        for taz in ALL_ZERO_ROW_TAZ:
            assert str(taz) in str(legacy_rule["example_taz"])
            assert str(taz) in str(ref_rule["example_taz"])
    else:
        assert ref_rule["status"] == "PASS"
        assert ref_rule["n_failed"] == 0


@pytest.mark.parametrize("scenario", SCENARIOS)
def test_publication_gate_does_not_publish_failed_jobs(golden, scenario):
    published = golden["published"]
    if published is None:
        pytest.skip("Set --published-root or JTMT_GOLDEN_PUBLISHED_DIR to assert the publication gate")
    assert not published_outputs_exist(published, scenario)


def test_customer_discrepancies_are_documented_separately(golden):
    report = {
        "refactor_vs_legacy": {},
        "customer_discrepancies": {},
        "preserved_behavior": {},
    }
    customer_root = golden["customer"]

    for scenario in SCENARIOS:
        legacy_root = golden["legacy"][scenario]
        ref_root = golden["refactored"][scenario]
        report["refactor_vs_legacy"][scenario] = {
            "scenario": compare_frames(
                read_table(scenario_csv(legacy_root, scenario)),
                read_table(scenario_csv(ref_root, scenario)),
                "TAZ",
            ),
            "puma": compare_frames(
                read_table(puma_csv(legacy_root, scenario)),
                read_table(puma_csv(ref_root, scenario)),
                "TAZ",
            ),
            "approval": compare_frames(
                read_approval(approval_xlsx(legacy_root, scenario)),
                read_approval(approval_xlsx(ref_root, scenario)),
                "מספר איזור תנועה",
            ),
        }
        customer_approval = read_approval(approval_xlsx(customer_root, scenario))
        engine_approval = read_approval(approval_xlsx(legacy_root, scenario))
        report["customer_discrepancies"][scenario] = {
            "scenario_vs_legacy": compare_frames(
                read_table(scenario_csv(legacy_root, scenario)),
                read_table(scenario_csv(customer_root, scenario)),
                "TAZ",
            ),
            "approval_vs_legacy": compare_frames(
                engine_approval,
                customer_approval,
                "מספר איזור תנועה",
            ),
            "summary_legacy": summary_txt(legacy_root, scenario).read_text(encoding="utf-8"),
            "summary_customer": summary_txt(customer_root, scenario).read_text(encoding="utf-8"),
            "approval_8659_legacy": taz_row(engine_approval, "מספר איזור תנועה", TAZ_8659),
            "approval_8659_customer": taz_row(customer_approval, "מספר איזור תנועה", TAZ_8659),
        }

    legacy_base = read_table(baseline_xlsx(golden["legacy"]["with_proj"]))
    ref_base = read_table(baseline_xlsx(golden["refactored"]["with_proj"]))
    customer_base = read_table(baseline_xlsx(customer_root))
    report["refactor_vs_legacy"]["baseline"] = compare_baseline(
        baseline_xlsx(golden["legacy"]["with_proj"]),
        baseline_xlsx(golden["refactored"]["with_proj"]),
    )
    report["customer_discrepancies"]["baseline"] = compare_frames(legacy_base, customer_base, "Taz_num")
    report["customer_discrepancies"]["muni_heb"] = muni_heb_diffs(legacy_base, customer_base)
    report["preserved_behavior"] = {
        "muni_heb_legacy_vs_refactored": muni_heb_diffs(legacy_base, ref_base),
        "baseline_8659_legacy": taz_row(legacy_base, "Taz_num", TAZ_8659),
        "baseline_8659_customer": taz_row(customer_base, "Taz_num", TAZ_8659),
        "baseline_8659_refactored": taz_row(ref_base, "Taz_num", TAZ_8659),
        "file_date": FILE_DATE,
    }
    write_report(golden["report"], report)

    # Customer gaps must stay classified as customer discrepancies, not refactor defects.
    assert report["refactor_vs_legacy"]["baseline"]["match"]
    customer_muni = report["customer_discrepancies"]["muni_heb"]
    assert customer_muni["n"] == 10
    assert sorted(item["taz"] for item in customer_muni["diffs"]) == sorted(MUNI_HEB_CUSTOMER_TAZ)
    for scenario in SCENARIOS:
        customer_8659 = report["customer_discrepancies"][scenario]["approval_8659_customer"]
        legacy_8659 = report["customer_discrepancies"][scenario]["approval_8659_legacy"]
        assert customer_8659["יחידות דיור מצב קיים"] == 0
        assert customer_8659["אוכלוסייה מצב קיים"] == 0
        assert legacy_8659["יחידות דיור מצב קיים"] != 0
        assert report["refactor_vs_legacy"][scenario]["scenario"]["match"]
        assert report["refactor_vs_legacy"][scenario]["approval"]["match"]
        assert (
            report["customer_discrepancies"][scenario]["summary_legacy"]
            != report["customer_discrepancies"][scenario]["summary_customer"]
        )
