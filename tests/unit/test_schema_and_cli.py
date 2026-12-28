import pandas as pd

from jtmt_forecast.cli import main
from jtmt_forecast.validation.scenario_checks import REQUIRED_COLS


def test_base_projections_schema(repo_root):
    df = pd.read_csv(repo_root / "background_files" / "BaseProjections2040_241029_jtmt.csv")
    missing = [c for c in REQUIRED_COLS if c not in df.columns]
    assert missing == []


def test_puma_template_has_taz(repo_root):
    df = pd.read_csv(repo_root / "background_files" / "puma2040_261224.csv")
    assert "TAZ" in df.columns
    legacy = pd.read_csv(repo_root / "background_files" / "puma2040_fixed.csv")
    assert "TAZ" in legacy.columns


def test_cli_help():
    try:
        main(["--help"])
    except SystemExit as exc:
        assert exc.code == 0


def test_hebrew_filename_round_trip(tmp_path):
    path = tmp_path / "קובץ הסבר.txt"
    path.write_text("שלום", encoding="utf-8")
    assert path.read_text(encoding="utf-8") == "שלום"
