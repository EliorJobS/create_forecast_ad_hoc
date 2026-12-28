import os
from pathlib import Path

import pytest

from jtmt_forecast.config.models import JobConfig
from jtmt_forecast.jobs.status import ConfigError, ValidationFailedError
from jtmt_forecast.jobs.workspace import create_workspace, diagnostics_root, filesystem_is_case_insensitive
from jtmt_forecast.storage.local import LocalStorageAdapter
import importlib

run_job_mod = importlib.import_module("jtmt_forecast.pipeline.run_job")


def test_two_jobs_do_not_share_intermediates(tmp_path):
    a = create_workspace(tmp_path, "job-a", "1")
    b = create_workspace(tmp_path, "job-b", "1")
    (a.intermediates / "secret.txt").write_text("a", encoding="utf-8")
    assert not (b.intermediates / "secret.txt").exists()
    assert a.root != b.root


def test_retry_uses_new_attempt_directory(tmp_path):
    first = create_workspace(tmp_path, "job-a", "1")
    second = create_workspace(tmp_path, "job-a", "2")
    (first.outputs / "out.csv").write_text("one", encoding="utf-8")
    assert not (second.outputs / "out.csv").exists()


def test_reused_attempt_id_starts_from_a_clean_workspace(tmp_path):
    first = create_workspace(tmp_path, "job-a", "1")
    (first.intermediates / "stale.txt").write_text("old", encoding="utf-8")
    (first.cache / "stale-cache.txt").write_text("old", encoding="utf-8")
    (first.outputs / "stale-out.csv").write_text("old", encoding="utf-8")
    (first.logs / "job.log").write_text("failed-attempt", encoding="utf-8")

    second = create_workspace(tmp_path, "job-a", "1")
    assert second.root == first.root
    assert not (second.intermediates / "stale.txt").exists()
    assert not (second.cache / "stale-cache.txt").exists()
    assert not (second.outputs / "stale-out.csv").exists()
    preserved = list((diagnostics_root(tmp_path, "job-a") / "1").glob("*/logs/job.log"))
    assert preserved
    assert preserved[0].read_text(encoding="utf-8") == "failed-attempt"
    preserved_outputs = list((diagnostics_root(tmp_path, "job-a") / "1").glob("*/outputs/stale-out.csv"))
    assert preserved_outputs
    assert preserved_outputs[0].read_text(encoding="utf-8") == "old"


def test_retry_does_not_delete_published_artifacts(tmp_path):
    published = tmp_path / "published" / "job-a" / "1"
    published.mkdir(parents=True)
    (published / "kept.csv").write_text("published", encoding="utf-8")
    first = create_workspace(tmp_path / "work", "job-a", "1")
    (first.outputs / "candidate.csv").write_text("candidate", encoding="utf-8")
    create_workspace(tmp_path / "work", "job-a", "1")
    assert (published / "kept.csv").read_text(encoding="utf-8") == "published"


def test_failed_attempt_retry_does_not_reuse_stale_workspace(tmp_path, monkeypatch, repo_root):
    client = tmp_path / "client"
    client.mkdir()
    (client / "marker.txt").write_text("in", encoding="utf-8")
    work_root = tmp_path / "work"
    output_root = tmp_path / "published"
    published = output_root / "job-a" / "1"
    published.mkdir(parents=True)
    (published / "previous.csv").write_text("keep", encoding="utf-8")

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
        work_root=work_root,
        reference_root=repo_root,
        attempt_id="1",
    )

    def boom(ctx, candidate_root, client_dir=None):
        stale = ctx.workspace.intermediates / "stale.txt"
        if stale.exists():
            raise AssertionError("retry reused stale intermediates")
        stale.write_text("from-this-attempt", encoding="utf-8")
        candidate_root.mkdir(parents=True, exist_ok=True)
        (candidate_root / "should_not_publish.csv").write_text("x", encoding="utf-8")
        (ctx.workspace.logs / "status.json").write_text("{}", encoding="utf-8")
        raise ValidationFailedError("ERROR checks failed")

    monkeypatch.setattr(run_job_mod, "run_adhoc", boom)
    for _ in range(2):
        try:
            run_job_mod.run_job(cfg)
            raised = False
        except ValidationFailedError:
            raised = True
        assert raised

    assert (work_root / "job-a" / "1" / "intermediates" / "stale.txt").read_text(encoding="utf-8") == "from-this-attempt"
    assert (published / "previous.csv").read_text(encoding="utf-8") == "keep"
    assert not (published / "should_not_publish.csv").exists()
    preserved = list((diagnostics_root(work_root, "job-a") / "1").glob("*/outputs/should_not_publish.csv"))
    assert preserved


def test_unsafe_attempt_identity_is_rejected(tmp_path):
    with pytest.raises(ConfigError):
        create_workspace(tmp_path, "job-a", "..")
    with pytest.raises(ConfigError):
        create_workspace(tmp_path, "job-a", "diagnostics")
    with pytest.raises(ConfigError):
        create_workspace(tmp_path, "job-a", "Diagnostics")
    with pytest.raises(ConfigError):
        create_workspace(tmp_path, "job-a", "DIAGNOSTICS")
    with pytest.raises(ConfigError):
        create_workspace(tmp_path, "../escape", "1")
    with pytest.raises(ConfigError):
        create_workspace(tmp_path, "job-a", "a/b")


def test_overlapping_work_and_output_roots_are_rejected(tmp_path, repo_root):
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
        client_data_folder=tmp_path / "client",
        output_root=tmp_path / "shared",
        work_root=tmp_path / "shared",
        reference_root=repo_root,
    )
    with pytest.raises(ConfigError):
        cfg.validate()


def test_case_aliased_work_and_output_roots_are_rejected(tmp_path, repo_root):
    shared = tmp_path / "Shared"
    shared.mkdir()
    alias = tmp_path / "shared"
    if not filesystem_is_case_insensitive(shared) or not alias.exists():
        pytest.skip("case-sensitive filesystem")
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
        client_data_folder=tmp_path / "client",
        output_root=alias,
        work_root=shared,
        reference_root=repo_root,
    )
    with pytest.raises(ConfigError):
        cfg.validate()


def test_symlinked_job_directory_cannot_wipe_published_artifacts(tmp_path):
    work_root = tmp_path / "work"
    published_job = tmp_path / "published" / "job-a"
    published = published_job / "1"
    published.mkdir(parents=True)
    (published / "kept.csv").write_text("published", encoding="utf-8")
    work_root.mkdir()
    (work_root / "job-a").symlink_to(published_job)
    with pytest.raises(ConfigError):
        create_workspace(work_root, "job-a", "1")
    assert (published / "kept.csv").read_text(encoding="utf-8") == "published"


def test_retry_preserves_diagnostics_when_attempt_id_case_differs(tmp_path):
    first = create_workspace(tmp_path, "job-a", "1")
    (first.logs / "job.log").write_text("failed-attempt", encoding="utf-8")
    create_workspace(tmp_path, "job-a", "1")
    preserved = list((diagnostics_root(tmp_path, "job-a") / "1").glob("*/logs/job.log"))
    assert preserved
    if filesystem_is_case_insensitive(tmp_path):
        with pytest.raises(ConfigError):
            create_workspace(tmp_path, "job-a", "Diagnostics")
        still_preserved = list((diagnostics_root(tmp_path, "job-a") / "1").glob("*/logs/job.log"))
        assert still_preserved
        assert still_preserved[0].read_text(encoding="utf-8") == "failed-attempt"
    assert os.path.isdir(diagnostics_root(tmp_path, "job-a"))


def test_local_publish_is_job_scoped(tmp_path):
    adapter = LocalStorageAdapter()
    source = tmp_path / "candidate"
    source.mkdir()
    (source / "file.csv").write_text("x", encoding="utf-8")
    dest = tmp_path / "published" / "job-a" / "1"
    adapter.publish_outputs(source, dest)
    assert (dest / "file.csv").read_text(encoding="utf-8") == "x"
    other = tmp_path / "published" / "job-b" / "1"
    assert not other.exists()
