"""Reference dataset version selection and job metadata persistence."""

from __future__ import annotations

import importlib
import json
from pathlib import Path

from jtmt_forecast.config.loaders import load_job_config
from jtmt_forecast.config.models import JobConfig
from jtmt_forecast.jobs.context import create_context
from jtmt_forecast.jobs.status import ValidationFailedError
from jtmt_forecast.reference.catalog import DEFAULT_REFERENCE_DATASET_VERSION

run_job_mod = importlib.import_module("jtmt_forecast.pipeline.run_job")


def _job_config(tmp_path, repo_root, version: str | None, job_id: str) -> JobConfig:
    payload = {
        "job_id": job_id,
        "workflow": "adhoc",
        "target_year": 2040,
        "forecast_version": "v1",
        "v_date": "240101",
        "index_with_poten": 0,
        "new_taz_made": 0,
        "kollim_factor": 0,
        "file_date": "261222",
        "client_data_folder": tmp_path / "client",
        "output_root": tmp_path / "published",
        "work_root": tmp_path / "work",
        "reference_root": repo_root,
    }
    if version is not None:
        payload["reference_dataset_version"] = version
    spec = tmp_path / f"{job_id}.json"
    spec.write_text(json.dumps({k: str(v) if isinstance(v, Path) else v for k, v in payload.items()}), encoding="utf-8")
    return load_job_config(job_spec=spec, repo_root=repo_root)


def _read_status(cfg: JobConfig) -> dict:
    path = Path(cfg.work_root) / cfg.job_id / cfg.attempt_id / "logs" / "status.json"
    return json.loads(path.read_text(encoding="utf-8"))


def _read_log(cfg: JobConfig) -> str:
    path = Path(cfg.work_root) / cfg.job_id / cfg.attempt_id / "logs" / "job.log"
    return path.read_text(encoding="utf-8")


def test_default_version_selection_when_omitted(tmp_path, repo_root):
    cfg = _job_config(tmp_path, repo_root, None, "default-version")
    assert cfg.reference_dataset_version == DEFAULT_REFERENCE_DATASET_VERSION == "d8cb16d"


def test_explicit_version_selection_is_preserved(tmp_path, repo_root):
    cfg = _job_config(tmp_path, repo_root, "722d2c0", "explicit-version")
    assert cfg.reference_dataset_version == "722d2c0"


def test_success_status_records_default_puma_paths(tmp_path, repo_root, monkeypatch):
    client = tmp_path / "client"
    client.mkdir()
    cfg = _job_config(tmp_path, repo_root, None, "meta-success")

    def succeed(ctx, candidate_root, client_dir=None):
        candidate_root.mkdir(parents=True, exist_ok=True)
        (candidate_root / "ok.txt").write_text("ok", encoding="utf-8")
        return {"ok": True}

    monkeypatch.setattr(run_job_mod, "run_adhoc", succeed)
    run_job_mod.run_job(cfg)

    status = _read_status(cfg)
    log = _read_log(cfg)
    assert status["job_id"] == "meta-success"
    assert status["attempt_id"] == "1"
    assert status["status"] == "succeeded"
    assert status["reference_dataset_version"] == "d8cb16d"
    assert status["puma_spatial_layer"].endswith("background_files/poly_pumas.shp")
    assert status["puma_template"].endswith("background_files/puma2040_261224.csv")
    assert "reference_datasets" in log
    assert "d8cb16d" in log
    assert "poly_pumas.shp" in log
    assert "puma2040_261224.csv" in log


def test_validation_failure_records_explicit_722d2c0_paths(tmp_path, repo_root, monkeypatch):
    client = tmp_path / "client"
    client.mkdir()
    cfg = _job_config(tmp_path, repo_root, "722d2c0", "meta-fail")

    def boom(ctx, candidate_root, client_dir=None):
        raise ValidationFailedError("ERROR checks failed")

    monkeypatch.setattr(run_job_mod, "run_adhoc", boom)
    try:
        run_job_mod.run_job(cfg)
        raised = False
    except ValidationFailedError:
        raised = True
    assert raised

    status = _read_status(cfg)
    log = _read_log(cfg)
    assert status["status"] == "failed"
    assert status["error_type"] == "ValidationFailedError"
    assert status["reference_dataset_version"] == "722d2c0"
    assert status["puma_spatial_layer"].endswith("background_files/poly_pumas_v1.shp")
    assert status["puma_template"].endswith("background_files/puma2040_fixed.csv")
    assert "722d2c0" in log
    assert "poly_pumas_v1.shp" in log
    assert "puma2040_fixed.csv" in log


def test_create_context_logs_resolved_paths(tmp_path, repo_root):
    client = tmp_path / "client"
    client.mkdir()
    cfg = JobConfig(
        job_id="meta-context",
        workflow="adhoc",
        target_year=2030,
        forecast_version="v1",
        v_date="240101",
        index_with_poten=0,
        new_taz_made=0,
        kollim_factor=0,
        file_date="261222",
        reference_dataset_version="d8cb16d",
        client_data_folder=client,
        output_root=tmp_path / "published",
        work_root=tmp_path / "work",
        reference_root=repo_root,
    )
    cfg.validate()
    ctx = create_context(cfg)
    metadata = ctx.reference_metadata()
    assert metadata["puma_template"].endswith("background_files/puma2030_261224.csv")
    log = (ctx.workspace.logs / "job.log").read_text(encoding="utf-8")
    assert "puma2030_261224.csv" in log
