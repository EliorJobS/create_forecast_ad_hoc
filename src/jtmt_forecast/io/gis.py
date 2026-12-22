"""Shapefile, FileGDB, Excel, and CSV loaders with sidecar checks."""

from __future__ import annotations

from pathlib import Path

import fiona
import geopandas as gpd
import pandas as pd
import pyogrio

from jtmt_forecast.jobs.status import InputValidationError
from jtmt_forecast.validation.inputs import LayerValidationError, validate_layer

SHAPEFILE_SIDECARS = (".shp", ".shx", ".dbf", ".prj")


def load_gdb(path: str | Path, layer_name: str) -> gpd.GeoDataFrame:
    path = Path(path)
    if not path.exists():
        raise InputValidationError(f"FileGDB not found: {path}")
    layer_list = fiona.listlayers(str(path))
    if layer_name not in layer_list:
        raise InputValidationError(f"Layer {layer_name!r} not in {path}: {layer_list}")
    return gpd.read_file(path, layer=layer_list.index(layer_name))


def load_shp(path: str | Path) -> gpd.GeoDataFrame:
    path = Path(path)
    if not path.exists():
        raise InputValidationError(f"Shapefile not found: {path}")
    missing = [ext for ext in SHAPEFILE_SIDECARS if not path.with_suffix(ext).exists()]
    if missing:
        raise InputValidationError(f"Shapefile {path} is missing sidecars: {missing}")
    return gpd.read_file(path)


def load_excel(folder: str | Path, file_name: str, sheet_name: str | int | None = 0) -> pd.DataFrame:
    path = Path(folder) / f"{file_name}.xlsx"
    if not path.exists():
        raise InputValidationError(f"Excel file not found: {path}")
    kwargs = {}
    if sheet_name is not None:
        kwargs["sheet_name"] = sheet_name
    df = pd.read_excel(path, **kwargs)
    return df.dropna(how="all")


def load_excel_path(path: str | Path, sheet_name: str | int | None = 0) -> pd.DataFrame:
    path = Path(path)
    if not path.exists():
        raise InputValidationError(f"Excel file not found: {path}")
    kwargs = {}
    if sheet_name is not None:
        kwargs["sheet_name"] = sheet_name
    df = pd.read_excel(path, **kwargs)
    return df.dropna(how="all")


def load_csv(path: str | Path) -> pd.DataFrame:
    path = Path(path)
    if not path.exists():
        raise InputValidationError(f"CSV file not found: {path}")
    return pd.read_csv(path)


def drop_geo(geo_df):
    if "geometry" in geo_df.columns:
        return geo_df.drop(columns="geometry")
    return geo_df


def change_cols_names(df, old_col, new_col):
    df = df[old_col]
    df.columns = new_col
    return df


def shapefile_info(path: str | Path) -> dict:
    return pyogrio.read_info(str(path))


__all__ = [
    "LayerValidationError",
    "change_cols_names",
    "drop_geo",
    "load_csv",
    "load_excel",
    "load_excel_path",
    "load_gdb",
    "load_shp",
    "shapefile_info",
    "validate_layer",
]
