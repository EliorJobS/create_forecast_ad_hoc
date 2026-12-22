"""Isolated per-job temporary workspace."""

from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path


@dataclass
class JobWorkspace:
    root: Path
    inputs: Path
    intermediates: Path
    outputs: Path
    logs: Path
    monitoring: Path
    cache: Path

    def ensure(self) -> None:
        for path in (
            self.root,
            self.inputs,
            self.intermediates,
            self.outputs,
            self.logs,
            self.monitoring,
            self.cache,
        ):
            path.mkdir(parents=True, exist_ok=True)

    def cleanup(self, keep_outputs: bool = True) -> None:
        if not self.root.exists():
            return
        if keep_outputs:
            for path in (self.inputs, self.intermediates, self.logs, self.monitoring, self.cache):
                if path.exists():
                    shutil.rmtree(path)
        else:
            shutil.rmtree(self.root)


def create_workspace(work_root: Path, job_id: str, attempt_id: str) -> JobWorkspace:
    root = Path(work_root) / job_id / attempt_id
    workspace = JobWorkspace(
        root=root,
        inputs=root / "inputs",
        intermediates=root / "intermediates",
        outputs=root / "outputs",
        logs=root / "logs",
        monitoring=root / "monitoring",
        cache=root / "cache",
    )
    workspace.ensure()
    (workspace.intermediates / "current").mkdir(parents=True, exist_ok=True)
    (workspace.intermediates / "arab_and_palestinian").mkdir(parents=True, exist_ok=True)
    return workspace
