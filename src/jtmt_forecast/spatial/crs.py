"""CRS constants preserved from the original notebooks."""

ITM_EPSG = 2039
WGS84_UTM36N_EPSG = 32636
WGS84_EPSG = 4326


def to_itm(gdf):
    return gdf.to_crs(ITM_EPSG)
