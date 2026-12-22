"""Single job orchestrator for local and Fargate runs."""

from __future__ import annotations

import shutil
from pathlib import Path

from jtmt_forecast.jobs.context import create_context
from jtmt_forecast.jobs.status import (
    STATUS_FAILED,
    STATUS_RUNNING,
    STATUS_SUCCEEDED,
    ForecastError,
)
from jtmt_forecast.pipeline.adhoc import run_adhoc
from jtmt_forecast.pipeline.baseline import run_baseline
from jtmt_forecast.pipeline.potential import run_potential_workflow
from jtmt_forecast.storage.local import LocalStorageAdapter


def _storage_for(config):
    if config.storage_backend == "s3":
        from jtmt_forecast.storage.s3 import S3StorageAdapter

        return S3StorageAdapter(bucket=config.s3_bucket, prefix=config.s3_prefix)
    return LocalStorageAdapter()


def _stage_client_inputs(config, ctx, storage) -> Path:
    staged = ctx.workspace.inputs / "client"
    if config.storage_backend == "s3":
        storage.stage_inputs(Path(str(config.client_data_folder)), staged)
    else:
        storage.stage_inputs(Path(config.client_data_folder), staged)
    return staged


def _potential_products_present(client_dir: Path, config) -> bool:
    tables = Path(client_dir) / "For_approval" / "Reference_tabels"
    shp = tables / "shp" / "gvul_index_with_ponten.shp"
    xlsx = tables / f"{config.index_file_stem}.xlsx"
    return shp.exists() and xlsx.exists()


def _copy_potential_products(source_root: Path, staged_client: Path) -> bool:
    source_root = Path(source_root)
    if not source_root.exists():
        return False
    matches = sorted(source_root.rglob("gvul_index_with_ponten.shp"), key=lambda p: p.stat().st_mtime)
    if not matches:
        return False
    shp = matches[-1]
    src_tables = shp.parent.parent
    dest_tables = Path(staged_client) / "For_approval" / "Reference_tabels"
    dest_tables.mkdir(parents=True, exist_ok=True)
    for item in src_tables.rglob("*"):
        if item.is_file() and (
            "gvul_index_with_ponten" in item.name or item.name.endswith("_with_poten_jtmt.xlsx")
        ):
            target = dest_tables / item.relative_to(src_tables)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(item, target)
    return True


def _overlay_prior_potential(config, ctx, storage, staged_client: Path) -> None:
    if config.index_with_poten != 1 or _potential_products_present(staged_client, config):
        return
    if config.prior_output_root is None:
        return
    source = config.prior_output_root
    overlay_dir = ctx.workspace.inputs / "prior_outputs"
    if config.storage_backend == "s3":
        storage.stage_inputs(Path(str(source)), overlay_dir)
    elif Path(source).exists():
        storage.stage_inputs(Path(source), overlay_dir)
    else:
        return
    _copy_potential_products(overlay_dir, staged_client)


def run_job(config):
    config.validate()
    ctx = create_context(config)
    ctx.write_status(STATUS_RUNNING, workflow=config.workflow, target_year=config.target_year)
    candidate_root = ctx.workspace.outputs
    storage = _storage_for(config)
    try:
        staged_client = _stage_client_inputs(config, ctx, storage)
        if config.workflow in {"adhoc", "adhoc_with_optional_steps"}:
            _overlay_prior_potential(config, ctx, storage, staged_client)
        if config.workflow == "potential":
            result = run_potential_workflow(ctx, candidate_root, client_dir=staged_client)
        elif config.workflow == "baseline":
            result = run_baseline(ctx, candidate_root, client_dir=staged_client)
        elif config.workflow == "adhoc_with_optional_steps":
            if config.index_with_poten == 1:
                run_potential_workflow(ctx, staged_client, client_dir=staged_client)
                src = staged_client / "For_approval" / "Reference_tabels"
                dest = candidate_root / "For_approval" / "Reference_tabels"
                dest.mkdir(parents=True, exist_ok=True)
                if src.exists():
                    for item in src.rglob("*"):
                        if item.is_file() and (
                            "gvul_index_with_ponten" in item.name or item.name.endswith("_with_poten_jtmt.xlsx")
                        ):
                            target = dest / item.relative_to(src)
                            target.parent.mkdir(parents=True, exist_ok=True)
                            shutil.copy2(item, target)
            result = run_adhoc(ctx, candidate_root, client_dir=staged_client)
        else:
            result = run_adhoc(ctx, candidate_root, client_dir=staged_client)

        publish_root = Path(config.output_root) / config.job_id / config.attempt_id
        storage.publish_outputs(candidate_root, publish_root)
        ctx.write_status(STATUS_SUCCEEDED, output_root=str(publish_root))
        return {"status": STATUS_SUCCEEDED, "output_root": publish_root, "result": result}
    except ForecastError as exc:
        ctx.write_status(STATUS_FAILED, error=str(exc), error_type=type(exc).__name__)
        raise
    except Exception as exc:
        ctx.write_status(STATUS_FAILED, error=str(exc), error_type=type(exc).__name__)
        raise
