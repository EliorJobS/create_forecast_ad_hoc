"""Standalone 2020 baseline rebuild."""

from __future__ import annotations

from pathlib import Path

from jtmt_forecast.baseline.orchestrate import run_baseline_rebuild
from jtmt_forecast.forecast.baseline_merge import find_taz_rebuild_layers
from jtmt_forecast.jobs.status import InputValidationError, StageError


def run_baseline(ctx, candidate_root, client_dir=None):
    client_dir = Path(client_dir or ctx.config.client_data_folder)
    shp_dir = client_dir / "For_approval" / "Reference_tabels" / "shp"
    matching_files, warning = find_taz_rebuild_layers(shp_dir)
    if warning:
        ctx.logger.warning("multiple TAZ_V layers; using matching_files[0]: %s", warning)
    new_layer_path = ctx.config.new_layer_path or (matching_files[0] if matching_files else None)
    if not new_layer_path:
        raise InputValidationError("Baseline rebuild requires a prepared TAZ_V*.shp layer")
    output_folder_path = candidate_root / "For_approval" / "Reference_tabels"
    try:
        return run_baseline_rebuild(
            ctx.catalog, ctx.workspace, new_layer_path, output_folder_path, ctx.config.file_date
        )
    except Exception as exc:
        raise StageError("baseline", str(exc)) from exc
