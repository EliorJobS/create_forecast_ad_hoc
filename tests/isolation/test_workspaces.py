from pathlib import Path

from jtmt_forecast.jobs.workspace import create_workspace
from jtmt_forecast.storage.local import LocalStorageAdapter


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
