"""Ad-hoc forecast pipeline."""

from __future__ import annotations

from pathlib import Path

from jtmt_forecast.baseline.orchestrate import run_baseline_rebuild
from jtmt_forecast.forecast.baseline_merge import select_baseline_2020
from jtmt_forecast.forecast.export import (
    write_approval_workbook,
    write_model_csvs,
    write_new_taz_for_project,
    write_plans_and_zip,
    write_taz_for_approval,
)
from jtmt_forecast.forecast.geo_enrichment import enrich_forecast_geography
from jtmt_forecast.forecast.index_split import load_index_inputs, split_and_breakdown
from jtmt_forecast.forecast.population import (
    apply_employment_and_population,
    apply_students_and_yeshiva,
    merge_index_and_2020,
)
from jtmt_forecast.forecast.puma_district import apply_district_and_puma
from jtmt_forecast.forecast.realization import apply_realization, load_promoters
from jtmt_forecast.io.gis import load_excel, load_gdb
from jtmt_forecast.jobs.status import STATUS_VALIDATING, StageError, ValidationFailedError
from jtmt_forecast.validation.scenario_checks import raise_if_errors, run_all_checks, save_checks_report


def run_adhoc(ctx, candidate_root: Path, client_dir: Path | None = None):
    config = ctx.config
    catalog = ctx.catalog
    client_dir = Path(client_dir or config.client_data_folder)
    shp_dir = client_dir / "For_approval" / "Reference_tabels" / "shp"
    output_folder_path = client_dir / "For_approval" / "Reference_tabels"

    try:
        forecast = load_gdb(shp_dir / "tochnit_check.gdb", "TAZ_211028_V3_Published_with_client_changes")
        forecast = enrich_forecast_geography(forecast, catalog)
    except Exception as exc:
        raise StageError("adhoc.geo_enrichment", str(exc)) from exc

    taz_shp_path = write_taz_for_approval(forecast, candidate_root, config.file_date)
    if config.new_taz_made == 1:
        write_new_taz_for_project(forecast, candidate_root, config.file_date)

    rebuilt_path = None
    matching_files, warning = None, None
    try:
        from jtmt_forecast.forecast.baseline_merge import find_taz_rebuild_layers

        matching_files, warning = find_taz_rebuild_layers(shp_dir)
        output_folder_path = client_dir / "For_approval" / "Reference_tabels"
        if warning:
            ctx.logger.warning("multiple TAZ_V layers; using matching_files[0]: %s", warning)
        if matching_files:
            new_layer_path = config.new_layer_path or matching_files[0]
            rebuild_out = ctx.workspace.outputs / "For_approval" / "Reference_tabels"
            rebuild_out.mkdir(parents=True, exist_ok=True)
            result = run_baseline_rebuild(
                catalog, ctx.workspace, new_layer_path, rebuild_out, config.file_date
            )
            rebuilt_path = result["workbook"]
        forecast_2020, matching_files, new_layer_path, warning, forecast_2020_full = select_baseline_2020(
            forecast,
            catalog,
            shp_dir,
            output_folder_path,
            config.file_date,
            rebuilt_path=rebuilt_path,
        )
    except Exception as exc:
        raise StageError("adhoc.baseline_selection", str(exc)) from exc

    try:
        borders_index, index = load_index_inputs(
            client_dir,
            config.index_with_poten,
            config.index_file_stem,
            fallback_dir=candidate_root,
        )
        write_plans_and_zip(borders_index, taz_shp_path, candidate_root, config.file_date)
        index, index_taz_split_breakdown = split_and_breakdown(index, forecast)
        promoteres_df, promoters = load_promoters(catalog.require("adhoc.promoteres"))
        index = apply_realization(index, config.target_year, promoters)
        forecast = merge_index_and_2020(
            forecast, index, forecast_2020, catalog.path("adhoc.age_des_types").parent
        )
        forecast = apply_students_and_yeshiva(forecast, promoters, config.kollim_factor)
        forecast = apply_employment_and_population(forecast, promoters)
        forecast = apply_district_and_puma(forecast)
    except Exception as exc:
        raise StageError("adhoc.forecast_math", str(exc)) from exc

    try:
        write_approval_workbook(
            forecast,
            index_taz_split_breakdown,
            promoteres_df,
            candidate_root,
            config.forecast_version,
            config.target_year,
            config.file_date,
        )
        model = write_model_csvs(
            forecast, catalog, candidate_root, config.target_year, config.file_date, config.forecast_version
        )
    except Exception as exc:
        raise StageError("adhoc.export", str(exc)) from exc

    ctx.write_status(STATUS_VALIDATING)
    if matching_files:
        forecast_2020_full = load_excel(
            rebuilt_path.parent, f"2020_jtmt_forcast_full_{config.file_date}_with_taz_changes"
        )
    else:
        forecast_2020_full = load_excel(catalog.path("adhoc.forecast_2020").parent, "2020_jtmt_forcast_full_250226")

    checks_summary, checks_details = run_all_checks(
        model["final_base_proj"],
        base_df=model["base_proj"],
        new_taz=model["forecast_for_model"]["TAZ"],
        base_year_df=forecast_2020_full,
        approval_df=model["forecast"],
    )
    save_checks_path = (
        candidate_root
        / "For_approval"
        / f"{config.file_date}_checks_report{config.target_year}_V4_{config.forecast_version}.xlsx"
    )
    save_checks_report(checks_summary, checks_details, save_checks_path)
    try:
        raise_if_errors(checks_summary)
    except ValueError as exc:
        raise ValidationFailedError(str(exc)) from exc
    return {"checks": checks_summary, "outputs": candidate_root}
