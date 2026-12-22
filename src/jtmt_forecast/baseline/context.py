"""Paths used by the 2020 baseline rebuild."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass
class BaselinePaths:
    reference_root: Path
    current_bg: Path
    current_intermediates: Path
    current_monitoring: Path
    arab_bg: Path
    arab_intermediates: Path
    basic_bg: Path
    new_layer_path: Path
    output_folder_path: Path
    file_date: str
    cbs_cache_path: Path

    @classmethod
    def from_job(cls, catalog, workspace, new_layer_path, output_folder_path, file_date):
        current_intermediates = workspace.intermediates / "current"
        arab_intermediates = workspace.intermediates / "arab_and_palestinian"
        current_intermediates.mkdir(parents=True, exist_ok=True)
        arab_intermediates.mkdir(parents=True, exist_ok=True)
        workspace.monitoring.mkdir(parents=True, exist_ok=True)
        return cls(
            reference_root=catalog.root,
            current_bg=catalog.root / "create_forecast_basic" / "current" / "background_files",
            current_intermediates=current_intermediates,
            current_monitoring=workspace.monitoring,
            arab_bg=catalog.root / "create_forecast_basic" / "arab_and_palestinian" / "background_files",
            arab_intermediates=arab_intermediates,
            basic_bg=catalog.root / "create_forecast_basic" / "background_files",
            new_layer_path=Path(new_layer_path),
            output_folder_path=Path(output_folder_path),
            file_date=file_date,
            cbs_cache_path=workspace.cache / "stat_cbs_jtmt_2020.xlsx",
        )
