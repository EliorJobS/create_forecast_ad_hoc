import importlib

from jtmt_forecast.config.models import JobConfig
from jtmt_forecast.jobs.status import ValidationFailedError

run_job_mod = importlib.import_module("jtmt_forecast.pipeline.run_job")


def test_validation_error_does_not_publish(tmp_path, monkeypatch, repo_root):
    client = tmp_path / "client"
    client.mkdir()
    (client / "marker.txt").write_text("in", encoding="utf-8")
    output_root = tmp_path / "published"
    cfg = JobConfig(
        job_id="job-a",
        workflow="adhoc",
        target_year=2040,
        forecast_version="v1",
        v_date="240101",
        index_with_poten=0,
        new_taz_made=0,
        kollim_factor=0,
        file_date="261222",
        reference_dataset_version="722d2c0",
        client_data_folder=client,
        output_root=output_root,
        work_root=tmp_path / "work",
        reference_root=repo_root,
    )

    def boom(ctx, candidate_root, client_dir=None):
        candidate_root.mkdir(parents=True, exist_ok=True)
        (candidate_root / "should_not_publish.csv").write_text("x", encoding="utf-8")
        raise ValidationFailedError("ERROR checks failed")

    monkeypatch.setattr(run_job_mod, "run_adhoc", boom)
    try:
        run_job_mod.run_job(cfg)
        raised = False
    except ValidationFailedError:
        raised = True
    assert raised
    assert not (output_root / "job-a" / "1" / "should_not_publish.csv").exists()
    staged = tmp_path / "work" / "job-a" / "1" / "inputs" / "client" / "marker.txt"
    assert staged.exists()
    assert (client / "marker.txt").read_text(encoding="utf-8") == "in"
