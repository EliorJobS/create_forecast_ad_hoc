from pathlib import Path

from jtmt_forecast.io.paths import remove_invisible_marks
from jtmt_forecast.storage.local import LocalStorageAdapter


def test_staging_does_not_mutate_source_client_folder(tmp_path):
    source = tmp_path / "client"
    tables = source / "For_approval" / "Reference_tabels"
    tables.mkdir(parents=True)
    marked = tables / "\u200findex.xlsx"
    marked.write_text("x", encoding="utf-8")
    staged = tmp_path / "staged"
    LocalStorageAdapter().stage_inputs(source, staged)
    remove_invisible_marks(staged / "For_approval" / "Reference_tabels")
    assert marked.exists()
    assert (staged / "For_approval" / "Reference_tabels" / "index.xlsx").exists()
