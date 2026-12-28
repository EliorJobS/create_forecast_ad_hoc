"""Runtime context for one isolated forecast job."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from pathlib import Path

from jtmt_forecast.config.models import JobConfig
from jtmt_forecast.jobs.status import STATUS_PENDING
from jtmt_forecast.jobs.workspace import JobWorkspace, create_workspace
from jtmt_forecast.reference.catalog import ReferenceCatalog


@dataclass
class JobContext:
    config: JobConfig
    workspace: JobWorkspace
    catalog: ReferenceCatalog
    logger: logging.Logger
    status: str = STATUS_PENDING

    @property
    def client_dir(self) -> Path:
        return Path(self.config.client_data_folder)

    @property
    def reference_tabels(self) -> Path:
        return self.client_dir / "For_approval" / "Reference_tabels"

    @property
    def shp_dir(self) -> Path:
        return self.reference_tabels / "shp"

    def reference_metadata(self) -> dict[str, str]:
        metadata = {
            "reference_dataset_version": self.config.reference_dataset_version,
        }
        workflow = self.config.workflow
        if workflow in {"adhoc", "adhoc_with_optional_steps"}:
            year = int(self.config.target_year)
            metadata["puma_spatial_layer"] = str(self.catalog.path("adhoc.poly_pumas"))
            metadata["puma_template"] = str(self.catalog.path(f"adhoc.puma_{year}"))
        elif workflow == "baseline":
            metadata["puma_spatial_layer"] = str(self.catalog.path("baseline.poly_pumas"))
        return metadata

    def write_status(self, status: str, **payload) -> None:
        self.status = status
        record = {
            "job_id": self.config.job_id,
            "attempt_id": self.config.attempt_id,
            "status": status,
            **payload,
            **self.reference_metadata(),
        }
        path = self.workspace.logs / "status.json"
        path.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
        self.logger.info("job_status %s", json.dumps(record, ensure_ascii=False))


def build_logger(log_path: Path, job_id: str) -> logging.Logger:
    logger = logging.getLogger(f"jtmt_forecast.{job_id}")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    formatter = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
    stream = logging.StreamHandler()
    stream.setFormatter(formatter)
    file_handler = logging.FileHandler(log_path, encoding="utf-8")
    file_handler.setFormatter(formatter)
    logger.addHandler(stream)
    logger.addHandler(file_handler)
    logger.propagate = False
    return logger


def create_context(config: JobConfig) -> JobContext:
    workspace = create_workspace(config.work_root, config.job_id, config.attempt_id)
    logger = build_logger(workspace.logs / "job.log", config.job_id)
    catalog = ReferenceCatalog.from_root(config.reference_root, config.reference_dataset_version)
    ctx = JobContext(config=config, workspace=workspace, catalog=catalog, logger=logger)
    metadata = ctx.reference_metadata()
    logger.info(
        "reference_datasets %s",
        json.dumps(metadata, ensure_ascii=False),
    )
    return ctx
