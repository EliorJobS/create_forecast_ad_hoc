"""Typed job configuration and path contracts."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any, Literal

from jtmt_forecast.jobs.status import ConfigError
from jtmt_forecast.jobs.workspace import paths_overlap, resolved_attempt_root, validate_attempt_identity
from jtmt_forecast.reference.catalog import normalize_reference_dataset_version

Workflow = Literal["adhoc", "baseline", "potential", "adhoc_with_optional_steps"]
ALLOWED_YEARS = (2030, 2040, 2050)
ALLOWED_WORKFLOWS = ("adhoc", "baseline", "potential", "adhoc_with_optional_steps")


def _as_int_flag(value: Any, name: str) -> int:
    try:
        flag = int(value)
    except (TypeError, ValueError) as exc:
        raise ConfigError(f"{name} must be 0 or 1") from exc
    if flag not in (0, 1):
        raise ConfigError(f"{name} must be 0 or 1")
    return flag


@dataclass
class JobConfig:
    job_id: str
    workflow: Workflow
    target_year: int
    forecast_version: str
    v_date: str
    index_with_poten: int
    new_taz_made: int
    kollim_factor: float
    file_date: str
    reference_dataset_version: str
    client_data_folder: Path
    output_root: Path
    work_root: Path
    reference_root: Path
    attempt_id: str = "1"
    new_layer_path: Path | None = None
    prior_output_root: Path | None = None
    storage_backend: str = "local"
    s3_bucket: str | None = None
    s3_prefix: str | None = None
    extra: dict[str, Any] = field(default_factory=dict)

    def validate(self) -> None:
        if not self.job_id:
            raise ConfigError("job_id is required")
        self.job_id, self.attempt_id = validate_attempt_identity(self.job_id, self.attempt_id)
        if self.workflow not in ALLOWED_WORKFLOWS:
            raise ConfigError(f"workflow must be one of {ALLOWED_WORKFLOWS}")
        if int(self.target_year) not in ALLOWED_YEARS:
            raise ConfigError("target_year must be 2030, 2040, or 2050")
        if not self.forecast_version:
            raise ConfigError("forecast_version is required")
        if not self.file_date:
            raise ConfigError("file_date is required")
        if not self.reference_dataset_version:
            raise ConfigError("reference_dataset_version is required")
        self.reference_dataset_version = normalize_reference_dataset_version(
            self.reference_dataset_version
        )
        self.index_with_poten = _as_int_flag(self.index_with_poten, "index_with_poten")
        self.new_taz_made = _as_int_flag(self.new_taz_made, "new_taz_made")
        self.target_year = int(self.target_year)
        self.kollim_factor = float(self.kollim_factor)
        self.client_data_folder = Path(self.client_data_folder)
        self.output_root = Path(self.output_root)
        self.work_root = Path(self.work_root)
        self.reference_root = Path(self.reference_root)
        if self.new_layer_path is not None:
            self.new_layer_path = Path(self.new_layer_path)
        if self.prior_output_root is not None:
            self.prior_output_root = Path(self.prior_output_root)
        attempt_root = resolved_attempt_root(self.work_root, self.job_id, self.attempt_id)
        publish_root = self.output_root / self.job_id / self.attempt_id
        if paths_overlap(attempt_root, publish_root):
            raise ConfigError(
                "work_root and output_root must keep the attempt workspace and published outputs separate"
            )

    @property
    def index_file_stem(self) -> str:
        if self.index_with_poten == 1:
            return (
                f"index_format_for_creating_forecast_jtmt_input_"
                f"{self.forecast_version}_{self.v_date}_with_poten_jtmt"
            )
        return (
            f"index_format_for_creating_forecast_jtmt_input_"
            f"{self.forecast_version}_{self.v_date}"
        )


def default_file_date() -> str:
    return date.today().strftime("%y%m%d")
