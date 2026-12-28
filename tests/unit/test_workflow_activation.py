import pytest

from jtmt_forecast.forecast.baseline_merge import find_taz_rebuild_layers, select_baseline_2020
from jtmt_forecast.forecast.helpers import find_geographic_layers


def test_multiple_taz_v_keeps_first_and_warns(tmp_path):
    (tmp_path / "TAZ_V1.shp").write_text("a", encoding="utf-8")
    (tmp_path / "TAZ_V2.shp").write_text("b", encoding="utf-8")
    matching, warning = find_taz_rebuild_layers(tmp_path)
    assert matching[0].endswith("TAZ_V1.shp") or matching[0].endswith("TAZ_V2.shp")
    assert warning["selected"] == matching[0]
    assert len(warning["candidates"]) == 2


def test_no_taz_v_means_no_rebuild(tmp_path):
    matching, warning = find_taz_rebuild_layers(tmp_path)
    assert matching == []
    assert warning is None


def test_missing_shp_directory_raises_and_does_not_look_like_no_taz_v(tmp_path):
    missing = tmp_path / "Reference_tabels" / "shp"
    with pytest.raises(FileNotFoundError):
        find_geographic_layers(missing, "TAZ_V", ".shp")
    with pytest.raises(FileNotFoundError):
        find_taz_rebuild_layers(missing)


def test_existing_shp_directory_without_taz_v_returns_empty(tmp_path):
    shp_dir = tmp_path / "shp"
    shp_dir.mkdir()
    (shp_dir / "gvul_index.shp").write_text("x", encoding="utf-8")
    matching, warning = find_taz_rebuild_layers(shp_dir)
    assert matching == []
    assert warning is None


def test_missing_shp_directory_does_not_fall_back_to_packaged_baseline(tmp_path, monkeypatch):
    missing = tmp_path / "missing_shp"
    called = {"packaged": False}

    def boom(*_args, **_kwargs):
        called["packaged"] = True
        raise AssertionError("packaged baseline must not load when shp directory is missing")

    monkeypatch.setattr("jtmt_forecast.forecast.baseline_merge.load_packaged_2020", boom)
    with pytest.raises(FileNotFoundError):
        select_baseline_2020(
            forecast=None,
            catalog=None,
            shp_dir=missing,
            output_folder_path=tmp_path,
            file_date="261220",
        )
    assert called["packaged"] is False
