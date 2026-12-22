from pathlib import Path

from jtmt_forecast.config.models import JobConfig
from jtmt_forecast.jobs.context import create_context
from jtmt_forecast.pipeline.run_job import _overlay_prior_potential, _stage_client_inputs
from jtmt_forecast.storage.local import LocalStorageAdapter


def _config(tmp_path, repo_root, client, output_root, prior=None):
    return JobConfig(
        job_id="job-adhoc",
        workflow="adhoc",
        target_year=2040,
        forecast_version="v1",
        v_date="240101",
        index_with_poten=1,
        new_taz_made=0,
        kollim_factor=0,
        file_date="261222",
        reference_dataset_version="722d2c0",
        client_data_folder=client,
        output_root=output_root,
        work_root=tmp_path / "work",
        reference_root=repo_root,
        prior_output_root=prior,
    )


def test_adhoc_overlays_prior_potential_outputs_without_mutating_client(tmp_path, repo_root):
    client = tmp_path / "client"
    tables = client / "For_approval" / "Reference_tabels"
    tables.mkdir(parents=True)
    (tables / "index_format_for_creating_forecast_jtmt_input_v1_240101.xlsx").write_text("base", encoding="utf-8")

    published = tmp_path / "published" / "job-potential" / "1" / "For_approval" / "Reference_tabels"
    (published / "shp").mkdir(parents=True)
    (published / "shp" / "gvul_index_with_ponten.shp").write_text("shp", encoding="utf-8")
    (published / "shp" / "gvul_index_with_ponten.dbf").write_text("dbf", encoding="utf-8")
    (
        published / "index_format_for_creating_forecast_jtmt_input_v1_240101_with_poten_jtmt.xlsx"
    ).write_text("poten", encoding="utf-8")

    cfg = _config(tmp_path, repo_root, client, tmp_path / "published", prior=tmp_path / "published" / "job-potential" / "1")
    cfg.validate()
    ctx = create_context(cfg)
    staged = _stage_client_inputs(cfg, ctx, LocalStorageAdapter())
    _overlay_prior_potential(cfg, ctx, LocalStorageAdapter(), staged)

    staged_tables = staged / "For_approval" / "Reference_tabels"
    assert (staged_tables / "shp" / "gvul_index_with_ponten.shp").read_text(encoding="utf-8") == "shp"
    assert (
        staged_tables / "index_format_for_creating_forecast_jtmt_input_v1_240101_with_poten_jtmt.xlsx"
    ).read_text(encoding="utf-8") == "poten"
    assert not (tables / "shp" / "gvul_index_with_ponten.shp").exists()


def test_adhoc_does_not_scan_shared_output_root_for_other_jobs(tmp_path, repo_root):
    client = tmp_path / "client"
    tables = client / "For_approval" / "Reference_tabels"
    tables.mkdir(parents=True)
    other = tmp_path / "published" / "other-job" / "1" / "For_approval" / "Reference_tabels"
    (other / "shp").mkdir(parents=True)
    (other / "shp" / "gvul_index_with_ponten.shp").write_text("other", encoding="utf-8")
    (other / "index_format_for_creating_forecast_jtmt_input_v1_240101_with_poten_jtmt.xlsx").write_text(
        "other", encoding="utf-8"
    )

    cfg = _config(tmp_path, repo_root, client, tmp_path / "published")
    cfg.validate()
    ctx = create_context(cfg)
    staged = _stage_client_inputs(cfg, ctx, LocalStorageAdapter())
    _overlay_prior_potential(cfg, ctx, LocalStorageAdapter(), staged)
    assert not (staged / "For_approval" / "Reference_tabels" / "shp" / "gvul_index_with_ponten.shp").exists()
