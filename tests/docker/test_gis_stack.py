import os

import pytest

from jtmt_forecast.io.gis import load_gdb, load_shp


@pytest.mark.docker
def test_read_repo_gdb_and_shapefile(repo_root):
    urban = load_shp(repo_root / "background_files" / "urban.shp")
    assert len(urban) > 0
    muni = load_gdb(repo_root / "background_files" / "MUNI_border.gdb", "muni_under_JTMT_ITM")
    assert len(muni) > 0


def test_hebrew_filename_round_trip(tmp_path):
    hebrew = tmp_path / "תחזית_בסיס.xlsx"
    hebrew.write_text("ok", encoding="utf-8")
    assert hebrew.exists()
    assert hebrew.read_text(encoding="utf-8") == "ok"


def test_gis_imports_and_reads_without_docker_marker(repo_root):
    urban = load_shp(repo_root / "background_files" / "urban.shp")
    assert urban.crs is not None
    if os.environ.get("JTMT_IN_DOCKER") == "1":
        muni = load_gdb(repo_root / "background_files" / "MUNI_border.gdb", "muni_under_JTMT_ITM")
        assert len(muni) > 0
