from pathlib import Path

import pandas as pd
import pytest

from jtmt_forecast.config.loaders import load_excel_inputs, load_job_config
from jtmt_forecast.config.models import JobConfig
from jtmt_forecast.jobs.status import ConfigError
from jtmt_forecast.reference.catalog import LIVE_DATASETS, ReferenceCatalog


def test_excel_adapter_maps_positional_rows(repo_root):
    values = load_excel_inputs(repo_root / "inputs_outputs.xlsx")
    assert "forecast_version" in values
    assert values["target_year"] in (2030, 2040, 2050, None) or isinstance(values["target_year"], int)


def test_job_config_rejects_invalid_year(tmp_path):
    cfg = JobConfig(
        job_id="j1",
        workflow="adhoc",
        target_year=2025,
        forecast_version="v",
        v_date="1",
        index_with_poten=0,
        new_taz_made=0,
        kollim_factor=0,
        file_date="261222",
        reference_dataset_version="722d2c0",
        client_data_folder=tmp_path,
        output_root=tmp_path,
        work_root=tmp_path,
        reference_root=tmp_path,
    )
    with pytest.raises(ConfigError):
        cfg.validate()


def test_catalog_lists_divergent_and_duplicate_copies(repo_root):
    catalog = ReferenceCatalog.from_root(repo_root, "722d2c0")
    keys = {item.key for item in LIVE_DATASETS}
    assert "adhoc.poly_pumas_v1" in keys
    assert "baseline.poly_pumas" in keys
    inventory = catalog.inventory()
    puma_v1 = next(row for row in inventory if row["key"] == "adhoc.poly_pumas_v1")
    puma = next(row for row in inventory if row["key"] == "baseline.poly_pumas")
    assert puma_v1["exists"]
    assert puma["exists"]
    assert puma_v1["divergent_from"] == "baseline.poly_pumas"
    bntl = next(row for row in inventory if row["key"] == "baseline.bntl")
    assert bntl["duplicate_of"] == "potential.bntl"
    missing = [row["key"] for row in inventory if not row["exists"]]
    assert missing == []


def test_load_job_config_from_mapping(tmp_path, repo_root):
    spec = tmp_path / "job.json"
    spec.write_text(
        """
        {
          "job_id": "job-a",
          "workflow": "adhoc",
          "target_year": 2040,
          "forecast_version": "v1",
          "v_date": "240101",
          "index_with_poten": 0,
          "new_taz_made": 0,
          "kollim_factor": 0,
          "file_date": "261222",
          "reference_dataset_version": "722d2c0",
          "client_data_folder": "%s",
          "output_root": "%s",
          "work_root": "%s",
          "reference_root": "%s"
        }
        """
        % (tmp_path / "client", tmp_path / "published", tmp_path / "work", repo_root),
        encoding="utf-8",
    )
    cfg = load_job_config(job_spec=spec, repo_root=repo_root)
    assert cfg.job_id == "job-a"
    assert cfg.target_year == 2040
