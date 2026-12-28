"""Isolated per-job temporary workspace."""

from __future__ import annotations

import os
import re
import shutil
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from jtmt_forecast.jobs.status import ConfigError

SAFE_PATH_SEGMENT = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
RESERVED_ATTEMPT_IDS = {"diagnostics"}


def validate_path_segment(value: str, name: str) -> str:
    text = str(value)
    if text in {".", ".."} or not SAFE_PATH_SEGMENT.fullmatch(text):
        raise ConfigError(f"{name} must be a single safe path segment")
    return text


def validate_attempt_identity(job_id: str, attempt_id: str) -> tuple[str, str]:
    job_id = validate_path_segment(job_id, "job_id")
    attempt_id = validate_path_segment(attempt_id, "attempt_id")
    if attempt_id.casefold() in {item.casefold() for item in RESERVED_ATTEMPT_IDS}:
        raise ConfigError("attempt_id 'diagnostics' is reserved for preserved retry diagnostics")
    return job_id, attempt_id


def filesystem_is_case_insensitive(path: Path) -> bool:
    probe = Path(path)
    while not probe.exists():
        if probe.parent == probe:
            return sys.platform == "darwin" or os.name == "nt"
        probe = probe.parent
    swapped = probe.name.swapcase()
    if not probe.name or swapped == probe.name:
        return sys.platform == "darwin" or os.name == "nt"
    sibling = probe.with_name(swapped)
    try:
        return sibling.exists() and os.path.samefile(probe, sibling)
    except OSError:
        return False


def _casefold_parts(path: Path) -> tuple[str, ...]:
    return tuple(part.casefold() for part in Path(path).parts)


def _is_same_or_under(child: Path, parent: Path, *, casefold: bool) -> bool:
    child = Path(child).resolve()
    parent = Path(parent).resolve()
    if casefold:
        child_parts = _casefold_parts(child)
        parent_parts = _casefold_parts(parent)
        return child_parts[: len(parent_parts)] == parent_parts
    try:
        child.relative_to(parent)
        return True
    except ValueError:
        pass
    if child.exists() and parent.exists():
        current = child
        while True:
            try:
                if os.path.samefile(current, parent):
                    return True
            except OSError:
                pass
            if current.parent == current:
                break
            current = current.parent
    return False


def paths_overlap(left: Path, right: Path) -> bool:
    left_resolved = Path(left).resolve()
    right_resolved = Path(right).resolve()
    casefold = filesystem_is_case_insensitive(left_resolved) or filesystem_is_case_insensitive(
        right_resolved
    )
    return _is_same_or_under(left_resolved, right_resolved, casefold=casefold) or _is_same_or_under(
        right_resolved, left_resolved, casefold=casefold
    )


def resolved_attempt_root(work_root: Path, job_id: str, attempt_id: str) -> Path:
    job_id, attempt_id = validate_attempt_identity(job_id, attempt_id)
    work_root = Path(work_root).resolve()
    job_dir = work_root / job_id
    lexical = job_dir / attempt_id
    if job_dir.is_symlink() or lexical.is_symlink():
        raise ConfigError("attempt workspace path escaped the job work root")
    root = lexical.resolve()
    casefold = filesystem_is_case_insensitive(work_root)
    same_identity = (
        os.path.samefile(root, lexical)
        if root.exists() and lexical.exists()
        else (_casefold_parts(root) == _casefold_parts(lexical) if casefold else root == lexical)
    )
    if not _is_same_or_under(root, work_root, casefold=casefold) or not same_identity:
        raise ConfigError("attempt workspace path escaped the job work root")
    if paths_overlap(root, diagnostics_root(work_root, job_id)):
        raise ConfigError("attempt workspace must not overlap preserved diagnostics")
    return root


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


def diagnostics_root(work_root: Path, job_id: str) -> Path:
    return Path(work_root) / job_id / "diagnostics"


def preserve_attempt_diagnostics(work_root: Path, job_id: str, attempt_id: str, attempt_root: Path) -> Path | None:
    """Copy previous attempt logs and candidate outputs before a retry wipe.

    Published artifacts live under ``output_root`` and are not touched here.
    """
    attempt_root = Path(attempt_root)
    if not attempt_root.exists():
        return None
    logs = attempt_root / "logs"
    outputs = attempt_root / "outputs"
    if not logs.exists() and not outputs.exists():
        return None
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    dest = diagnostics_root(work_root, job_id) / str(attempt_id) / stamp
    dest.mkdir(parents=True, exist_ok=True)
    if logs.exists():
        shutil.copytree(logs, dest / "logs")
    if outputs.exists():
        shutil.copytree(outputs, dest / "outputs")
    return dest


def reset_attempt_workspace(work_root: Path, job_id: str, attempt_id: str) -> None:
    """Remove a reused attempt tree after preserving diagnostics.

    Step Functions and ECS Fargate retries may reuse the same ``attempt_id``.
    A clean tree prevents stale intermediates, caches, inputs, and outputs
    from leaking into the retry.
    """
    root = resolved_attempt_root(work_root, job_id, attempt_id)
    if not root.exists():
        return
    preserve_attempt_diagnostics(work_root, job_id, attempt_id, root)
    shutil.rmtree(root)


def create_workspace(work_root: Path, job_id: str, attempt_id: str) -> JobWorkspace:
    work_root = Path(work_root)
    reset_attempt_workspace(work_root, job_id, attempt_id)
    root = resolved_attempt_root(work_root, job_id, attempt_id)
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
