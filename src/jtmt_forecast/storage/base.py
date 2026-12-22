"""Storage adapter protocol. Core forecast code only sees local paths."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol


class StorageAdapter(Protocol):
    def stage_inputs(self, source: Path, dest: Path) -> Path:
        """Copy or download inputs into a job-local directory."""

    def publish_outputs(self, source: Path, dest: Path) -> Path:
        """Publish validated outputs to the destination root."""
