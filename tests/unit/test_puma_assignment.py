"""Behavioral PUMA assignment against versioned spatial layers."""

from pathlib import Path

import geopandas as gpd
import pandas as pd
from shapely.geometry import Point, box

from jtmt_forecast.forecast.geo_enrichment import enrich_forecast_geography
from jtmt_forecast.io.gis import load_shp
from jtmt_forecast.reference.catalog import ReferenceCatalog


def _interior_point(geom):
    point = geom.representative_point()
    if geom.contains(point):
        return point
    return geom.centroid


def _taz_square(taz_num, point, sector, size=8.0):
    half = size / 2.0
    return {
        "Taz_num": taz_num,
        "main_sector": sector,
        "geometry": box(point.x - half, point.y - half, point.x + half, point.y + half),
    }


def _layer_for_version(repo_root: Path, version: str):
    catalog = ReferenceCatalog.from_root(repo_root, version)
    return catalog, load_shp(catalog.require("adhoc.poly_pumas"))


def _assign_puma(puma_layer, rows):
    frame = gpd.GeoDataFrame(rows, geometry="geometry", crs=puma_layer.crs)
    points = frame.copy()
    points["geometry"] = points.representative_point()
    joined = points.sjoin(puma_layer)[["Taz_num", "poly_puma", "F3", "F2", "F1", "main_sector"]]
    joined = joined.merge(frame[["Taz_num"]], on="Taz_num", how="left")
    joined.loc[joined["main_sector"] == "U_Orthodox", "PUMA"] = joined["F2"]
    joined.loc[joined["main_sector"] == "Jewish", "PUMA"] = joined["F3"]
    joined.loc[joined["main_sector"] == "Arab", "PUMA"] = joined["F1"]
    return joined


def test_version_722d2c0_does_not_resolve_to_261224_files(repo_root):
    old = ReferenceCatalog.from_root(repo_root, "722d2c0")
    new = ReferenceCatalog.from_root(repo_root, "d8cb16d")
    assert old.path("adhoc.poly_pumas").name == "poly_pumas_v1.shp"
    assert new.path("adhoc.poly_pumas").name == "poly_pumas.shp"
    assert old.path("adhoc.puma_2040").name == "puma2040_fixed.csv"
    assert new.path("adhoc.puma_2040").name == "puma2040_261224.csv"
    assert old.path("adhoc.puma_2040") != new.path("adhoc.puma_2040")


def test_polygon_8_f2_assignment_changes_with_dataset_version(repo_root):
    _, old_layer = _layer_for_version(repo_root, "722d2c0")
    _, new_layer = _layer_for_version(repo_root, "d8cb16d")
    old_poly8 = old_layer.loc[old_layer["poly_puma"] == 8].iloc[0]
    new_poly8 = new_layer.loc[new_layer["poly_puma"] == 8].iloc[0]
    assert float(old_poly8["F2"]) == 16.0
    assert float(new_poly8["F2"]) == 15.0

    point = _interior_point(new_poly8.geometry)
    rows = [_taz_square(8008, point, "U_Orthodox")]
    old_assigned = _assign_puma(old_layer, rows)
    new_assigned = _assign_puma(new_layer, rows)
    assert len(old_assigned) == 1
    assert len(new_assigned) == 1
    assert int(old_assigned.iloc[0]["poly_puma"]) == 8
    assert int(new_assigned.iloc[0]["poly_puma"]) == 8
    assert float(old_assigned.iloc[0]["PUMA"]) == 16.0
    assert float(new_assigned.iloc[0]["PUMA"]) == 15.0


def test_split_polygon_13_f3_assignment(repo_root):
    _, old_layer = _layer_for_version(repo_root, "722d2c0")
    _, new_layer = _layer_for_version(repo_root, "d8cb16d")
    new_poly13 = new_layer.loc[new_layer["poly_puma"] == 13]
    assert len(new_poly13) == 2
    piece_13 = new_poly13.loc[new_poly13["F3"] == 13.0].iloc[0]
    piece_16 = new_poly13.loc[new_poly13["F3"] == 16.0].iloc[0]
    old_poly13 = old_layer.loc[old_layer["poly_puma"] == 13]
    assert len(old_poly13) == 1
    assert float(old_poly13.iloc[0]["F3"]) == 13.0

    rows = [
        _taz_square(1301, _interior_point(piece_13.geometry), "Jewish"),
        _taz_square(1302, _interior_point(piece_16.geometry), "Jewish"),
    ]
    old_assigned = _assign_puma(old_layer, rows).set_index("Taz_num")
    new_assigned = _assign_puma(new_layer, rows).set_index("Taz_num")
    assert int(old_assigned.loc[1301, "poly_puma"]) == 13
    assert int(old_assigned.loc[1302, "poly_puma"]) == 13
    assert float(old_assigned.loc[1301, "PUMA"]) == 13.0
    assert float(old_assigned.loc[1302, "PUMA"]) == 13.0
    assert int(new_assigned.loc[1301, "poly_puma"]) == 13
    assert int(new_assigned.loc[1302, "poly_puma"]) == 13
    assert float(new_assigned.loc[1301, "PUMA"]) == 13.0
    assert float(new_assigned.loc[1302, "PUMA"]) == 16.0


def test_enrich_forecast_geography_uses_versioned_puma_layer(repo_root):
    catalog = ReferenceCatalog.from_root(repo_root, "d8cb16d")
    puma = load_shp(catalog.require("adhoc.poly_pumas"))
    poly8 = puma.loc[puma["poly_puma"] == 8].iloc[0]
    piece_16 = puma.loc[(puma["poly_puma"] == 13) & (puma["F3"] == 16.0)].iloc[0]
    rows = [
        _taz_square(8008, _interior_point(poly8.geometry), "U_Orthodox"),
        _taz_square(1316, _interior_point(piece_16.geometry), "Jewish"),
    ]
    forecast = gpd.GeoDataFrame(rows, geometry="geometry", crs=puma.crs)
    enriched = enrich_forecast_geography(forecast, catalog)
    by_taz = enriched.set_index("Taz_num")
    assert float(by_taz.loc[8008, "F2"]) == 15.0
    assert float(by_taz.loc[8008, "PUMA"]) == 15.0
    assert float(by_taz.loc[1316, "F3"]) == 16.0
    assert float(by_taz.loc[1316, "PUMA"]) == 16.0


def test_puma_layers_keep_expected_feature_counts_and_crs(repo_root):
    _, old_layer = _layer_for_version(repo_root, "722d2c0")
    _, new_layer = _layer_for_version(repo_root, "d8cb16d")
    assert len(old_layer) == 15
    assert len(new_layer) == 16
    assert old_layer.crs.to_epsg() == 2039
    assert new_layer.crs.to_epsg() == 2039


def _changed_template_rows(repo_root, year):
    old = pd.read_csv(repo_root / "background_files" / f"puma{year}_fixed.csv")
    new = pd.read_csv(repo_root / "background_files" / f"puma{year}_261224.csv")
    merged = old.merge(new, on="TAZ", suffixes=("_old", "_new"))
    return merged[
        (merged["PUMA_old"] != merged["PUMA_new"])
        | (merged["DISTRICT_old"] != merged["DISTRICT_new"])
    ][["TAZ", "PUMA_old", "PUMA_new", "DISTRICT_old", "DISTRICT_new"]]


def test_puma_templates_match_upstream_corrections(repo_root):
    changed_2030 = _changed_template_rows(repo_root, 2030)
    assert set(changed_2030["TAZ"]) == {7721, 7731, 8881, 8882}
    row_7721 = changed_2030.loc[changed_2030["TAZ"] == 7721].iloc[0]
    assert int(row_7721["PUMA_old"]) == 16 and int(row_7721["PUMA_new"]) == 15

    for year in (2040, 2050):
        changed = _changed_template_rows(repo_root, year)
        assert set(changed["TAZ"]) == {7731, 8881, 8882}
        row_7731 = changed.loc[changed["TAZ"] == 7731].iloc[0]
        assert int(row_7731["PUMA_old"]) == 16 and int(row_7731["PUMA_new"]) == 15
        assert int(row_7731["DISTRICT_old"]) == 5 and int(row_7731["DISTRICT_new"]) == 6
        for taz in (8881, 8882):
            row = changed.loc[changed["TAZ"] == taz].iloc[0]
            assert int(row["PUMA_old"]) == 13 and int(row["PUMA_new"]) == 16
