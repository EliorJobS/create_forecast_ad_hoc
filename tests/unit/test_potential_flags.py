import geopandas as gpd
from shapely.geometry import box

from jtmt_forecast.potential.lrt import build_lrt_potential
from jtmt_forecast.potential.new_construction import build_new_construction
from jtmt_forecast.spatial.points import make_point


def test_lrt_sets_taz_on_shared_frame_and_labels_type():
    rakal = gpd.GeoDataFrame({"id": [1]}, geometry=[box(0, 0, 10, 10)], crs="EPSG:2039")
    plans = gpd.GeoDataFrame({"id": [2]}, geometry=[box(20, 20, 21, 21)], crs="EPSG:2039")
    taz = gpd.GeoDataFrame({"Taz_num": [1]}, geometry=[box(-1, -1, 12, 12)], crs="EPSG:2039")
    bld = make_point(
        gpd.GeoDataFrame(
            {"aprt_in_bld_from_pre_of_taz": [0]},
            geometry=[box(1, 1, 2, 2)],
            crs="EPSG:2039",
        )
    )
    out, _ = build_lrt_potential(rakal, plans, taz, bld)
    assert "taz" in taz.columns
    assert (taz["taz"] == 1).all()
    if len(out):
        assert (out["type"] == "lrt").all()


def test_new_construction_requires_taz_column_from_lrt_stage():
    rakal = gpd.GeoDataFrame({"type": ["lrt"]}, geometry=[box(0, 0, 1, 1)], crs="EPSG:2039")
    plans = gpd.GeoDataFrame({"type": ["plans"]}, geometry=[box(20, 20, 21, 21)], crs="EPSG:2039")
    new_bld = gpd.GeoDataFrame(
        {"Shape_Area": [1000.0], "prec_for_aprt": [1.0], "neto_dens": [100.0]},
        geometry=[box(2, 2, 8, 8)],
        crs="EPSG:2039",
    )
    taz = gpd.GeoDataFrame({"taz": [1]}, geometry=[box(0, 0, 10, 10)], crs="EPSG:2039")
    out = build_new_construction(new_bld, rakal, plans, taz)
    assert "taz" in taz.columns
    assert out is not None
