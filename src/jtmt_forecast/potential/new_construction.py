"""New construction potential."""

from __future__ import annotations

import pandas as pd


def build_new_construction(new_bld, rakal, plans_shp, taz_for_proj):
    rakal["type"] = "lrt"
    new_bld = new_bld.overlay(pd.concat([rakal[["type", "geometry"]], plans_shp[["type", "geometry"]]]), how="union").query(
        "type.isna()"
    )
    new_bld["new_bld"] = 1
    new_bld = new_bld.overlay(taz_for_proj[["taz", "geometry"]], how="union").query("new_bld==1")
    new_bld["add_potential_aprt"] = new_bld["Shape_Area"] * new_bld["prec_for_aprt"] * new_bld["neto_dens"] / 1000
    new_bld = new_bld.loc[new_bld["add_potential_aprt"] > 50]
    new_bld["type"] = "new_bld"
    return new_bld
