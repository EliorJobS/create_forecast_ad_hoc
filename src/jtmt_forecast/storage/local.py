"""Local filesystem storage adapter."""

from __future__ import annotations

import shutil
from pathlib import Path


class LocalStorageAdapter:
    def stage_inputs(self, source: Path, dest: Path) -> Path:
        source = Path(source)
        dest = Path(dest)
        dest.mkdir(parents=True, exist_ok=True)
        if source.is_dir():
            for item in source.iterdir():
                target = dest / item.name
                if item.is_dir():
                    if target.exists():
                        shutil.rmtree(target)
                    shutil.copytree(item, target)
                else:
                    shutil.copy2(item, target)
        else:
            shutil.copy2(source, dest / source.name)
        return dest

    def publish_outputs(self, source: Path, dest: Path) -> Path:
        source = Path(source)
        dest = Path(dest)
        dest.mkdir(parents=True, exist_ok=True)
        for item in source.rglob("*"):
            if item.is_file():
                relative = item.relative_to(source)
                target = dest / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(item, target)
        return dest
