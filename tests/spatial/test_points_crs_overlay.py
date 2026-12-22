import geopandas as gpd
from shapely.geometry import box

from jtmt_forecast.spatial.crs import ITM_EPSG, WGS84_UTM36N_EPSG, to_itm
from jtmt_forecast.spatial.overlay import split_index_by_taz_root
from jtmt_forecast.spatial.points import make_point


def test_representative_point_join():
    taz = gpd.GeoDataFrame({"Taz_num": [1]}, geometry=[box(0, 0, 10, 10)], crs=ITM_EPSG)
    zones = gpd.GeoDataFrame({"Urban": [1]}, geometry=[box(-1, -1, 11, 11)], crs=ITM_EPSG)
    joined = make_point(taz).sjoin(zones)
    assert list(joined["Taz_num"]) == [1]
    assert list(joined["Urban"]) == [1]


def test_overlay_thresholds_keep_large_taz_share():
    index = gpd.GeoDataFrame({"id": [1], "add_aprt": [10.0]}, geometry=[box(0, 0, 10, 10)], crs=ITM_EPSG)
    taz = gpd.GeoDataFrame(
        {"Taz_num": [1, 2]},
        geometry=[box(0, 0, 9.6, 10), box(9.6, 0, 10, 10)],
        crs=ITM_EPSG,
    )
    split = split_index_by_taz_root(index, taz, 0.05, ["add_aprt"])
    assert set(split["Taz_num"]) == {1, 2}


def test_palestinian_buildings_reproject_32636_to_2039():
    gdf = gpd.GeoDataFrame({"id": [1]}, geometry=[box(700000, 3500000, 700100, 3500100)], crs=WGS84_UTM36N_EPSG)
    out = to_itm(gdf)
    assert out.crs.to_epsg() == ITM_EPSG
