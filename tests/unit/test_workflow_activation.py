from jtmt_forecast.forecast.baseline_merge import find_taz_rebuild_layers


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
