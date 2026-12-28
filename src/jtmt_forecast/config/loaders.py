"""Load job configuration from JSON/YAML or the legacy Excel workbook."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

from jtmt_forecast.config.models import JobConfig, default_file_date
from jtmt_forecast.jobs.status import ConfigError
from jtmt_forecast.reference.catalog import DEFAULT_REFERENCE_DATASET_VERSION


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


def load_excel_inputs(path: str | Path) -> dict[str, Any]:
    """Map positional rows from inputs_outputs.xlsx onto named fields."""
    df = pd.read_excel(path)
    values = df["location"]
    return {
        "client_data_folder": values[0],
        "forecast_version": values[1],
        "v_date": str(values[2]),
        "index_with_poten": int(values[3]),
        "new_taz_made": int(values[4]),
        "kollim_factor": float(values[5]),
        "target_year": int(values[6]) if len(values) > 6 else None,
    }


def _read_mapping(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() in {".yaml", ".yml"}:
        data = yaml.safe_load(text)
    else:
        data = json.loads(text)
    if not isinstance(data, dict):
        raise ConfigError(f"Job spec {path} must contain a mapping")
    return data


def job_config_from_mapping(data: dict[str, Any], repo_root: Path | None = None) -> JobConfig:
    repo_root = repo_root or _repo_root()
    file_date = str(data.get("file_date") or default_file_date())
    cfg = JobConfig(
        job_id=str(data["job_id"]),
        workflow=data.get("workflow", "adhoc"),
        target_year=int(data["target_year"]),
        forecast_version=str(data["forecast_version"]),
        v_date=str(data["v_date"]),
        index_with_poten=data.get("index_with_poten", 0),
        new_taz_made=data.get("new_taz_made", 0),
        kollim_factor=data.get("kollim_factor", 0),
        file_date=file_date,
        reference_dataset_version=str(
            data.get("reference_dataset_version", DEFAULT_REFERENCE_DATASET_VERSION)
        ),
        client_data_folder=Path(data["client_data_folder"]),
        output_root=Path(data.get("output_root") or data["client_data_folder"]),
        work_root=Path(data.get("work_root") or (repo_root / "work")),
        reference_root=Path(data.get("reference_root") or repo_root),
        attempt_id=str(data.get("attempt_id", "1")),
        new_layer_path=Path(data["new_layer_path"]) if data.get("new_layer_path") else None,
        prior_output_root=Path(data["prior_output_root"]) if data.get("prior_output_root") else None,
        storage_backend=str(data.get("storage_backend", "local")),
        s3_bucket=data.get("s3_bucket"),
        s3_prefix=data.get("s3_prefix"),
        extra={k: v for k, v in data.items() if k not in JobConfig.__dataclass_fields__},
    )
    cfg.validate()
    return cfg


def load_job_config(
    job_spec: str | Path | None = None,
    excel_path: str | Path | None = None,
    overrides: dict[str, Any] | None = None,
    repo_root: Path | None = None,
) -> JobConfig:
    repo_root = repo_root or _repo_root()
    data: dict[str, Any] = {}
    if excel_path:
        excel = load_excel_inputs(excel_path)
        data.update({k: v for k, v in excel.items() if v is not None})
        data.setdefault("job_id", "local-excel")
        data.setdefault("workflow", "adhoc")
        data.setdefault("output_root", excel["client_data_folder"])
        data.setdefault("work_root", str(repo_root / "work"))
        data.setdefault("reference_root", str(repo_root))
        data.setdefault("reference_dataset_version", DEFAULT_REFERENCE_DATASET_VERSION)
        data.setdefault("file_date", default_file_date())
    if job_spec:
        data.update(_read_mapping(Path(job_spec)))
    if overrides:
        data.update({k: v for k, v in overrides.items() if v is not None})
    if "target_year" not in data or data["target_year"] is None:
        raise ConfigError("target_year is required")
    return job_config_from_mapping(data, repo_root=repo_root)
