"""Housing potential workflow. Uses catalog mimoshim path instead of W:."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from jtmt_forecast.io.gis import load_excel, load_gdb, load_shp
from jtmt_forecast.potential.buildings import allocate_existing_apartments
from jtmt_forecast.potential.lrt import build_lrt_potential
from jtmt_forecast.potential.new_construction import build_new_construction
from jtmt_forecast.potential.realization import apply_mimoshim
from jtmt_forecast.potential.urban_density import build_urban_density


def _append_potential(joined_plans_shp, joined_plans_df, frame, plan_name, extra_cols=None):
    max_id = int(joined_plans_shp["id"].max())
    num_new_rows = int(len(frame))
    frame = frame.reset_index()
    frame["id"] = range(max_id + 1, max_id + 1 + num_new_rows)
    frame = frame.rename(columns={"add_potential_aprt": "add_aprt"})
    frame["plan_name"] = plan_name
    frame["status"] = "פוטנציאל"
    frame["emp_fill_factor"] = 1
    frame["Risk_factor"] = 1
    cols = ["id", "add_aprt", "plan_name", "status", "Risk_factor", "emp_fill_factor"]
    if extra_cols:
        cols = ["id", "plan_name", "status", "add_aprt"] + extra_cols + ["Risk_factor", "emp_fill_factor"]
    joined_plans_shp = pd.concat([joined_plans_shp, frame[["id", "geometry"]]])
    joined_plans_df = pd.concat([joined_plans_df, frame[cols]])
    return joined_plans_shp, joined_plans_df


def run_potential(config, catalog, output_root, client_dir=None):
    client_dir = Path(client_dir or config.client_data_folder)
    bld_point = allocate_existing_apartments(catalog)
    path_to_index_df = client_dir / "For_approval" / "Reference_tabels"
    name_of_index_file = "index_format_for_creating_forecast_jtmt_input_{}_{}".format(
        config.forecast_version, config.v_date
    )
    plans_df = load_excel(path_to_index_df, name_of_index_file)
    plans_shp = load_shp(path_to_index_df / "shp" / "gvul_index.shp")
    gdb = path_to_index_df / "shp" / "tochnit_check.gdb"
    rakal = load_gdb(gdb, "lrt_policy")
    taz_for_proj = load_gdb(gdb, "TAZ_211028_V3_Published_with_client_changes")
    rakal, plans_shp = build_lrt_potential(rakal, plans_shp, taz_for_proj, bld_point)
    new_bld = load_gdb(gdb, "new_bld")
    new_bld = build_new_construction(new_bld, rakal, plans_shp, taz_for_proj)
    machpil = load_gdb(gdb, "urban_density")
    machpil = build_urban_density(machpil, rakal, plans_shp, new_bld, taz_for_proj, bld_point)

    plans_shp = plans_shp.drop(columns="type")
    joined_plans_shp, joined_plans_df = _append_potential(plans_shp, plans_df, machpil, "מכפיל")
    joined_plans_shp, joined_plans_df = _append_potential(
        joined_plans_shp, joined_plans_df, rakal, "רקל", extra_cols=["Business_m2", "Commerce_m2"]
    )
    joined_plans_shp, joined_plans_df = _append_potential(joined_plans_shp, joined_plans_df, new_bld, "בינוי חדש")

    mimoshim_jtmt = load_excel(catalog.path("potential.mimoshim").parent, "mimoshim_jtmt")
    joined_plans_df = apply_mimoshim(joined_plans_df, mimoshim_jtmt)
    joined_plans_shp = joined_plans_shp.merge(joined_plans_df[["id", "status"]], on="id", how="left")
    joined_plans_shp = joined_plans_shp.set_crs("EPSG:2039", allow_override=True)

    shp_out = output_root / "For_approval" / "Reference_tabels" / "shp" / "gvul_index_with_ponten.shp"
    xlsx_out = (
        output_root
        / "For_approval"
        / "Reference_tabels"
        / f"index_format_for_creating_forecast_jtmt_input_{config.forecast_version}_{config.v_date}_with_poten_jtmt.xlsx"
    )
    shp_out.parent.mkdir(parents=True, exist_ok=True)
    joined_plans_shp.to_file(shp_out, encoding="utf-8", engine="fiona")
    joined_plans_df.to_excel(xlsx_out, index=False)
    return {"shp": shp_out, "xlsx": xlsx_out}
