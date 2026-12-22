"""Filesystem helpers that avoid process-wide working-directory changes."""

from __future__ import annotations

from pathlib import Path

INVISIBLE_MARKS = ("\u200f", "\u200e")


def as_path(value: str | Path) -> Path:
    return Path(value)


def strip_invisible_marks(name: str) -> str:
    cleaned = name
    for mark in INVISIBLE_MARKS:
        cleaned = cleaned.replace(mark, "")
    return cleaned


def find_file_by_stem(directory: str | Path, stem: str, suffix: str = ".xlsx") -> Path:
    """Find a file whose stem matches after stripping RLM/LRM marks."""
    directory = as_path(directory)
    wanted = strip_invisible_marks(stem)
    matches = []
    for item in directory.iterdir():
        if item.suffix.lower() != suffix.lower():
            continue
        if strip_invisible_marks(item.stem) == wanted:
            matches.append(item)
    if not matches:
        raise FileNotFoundError(f"No {suffix} file named {stem!r} in {directory}")
    return matches[0]


def remove_invisible_marks(directory: str | Path) -> list[tuple[Path, Path]]:
    """Rename files in a job-local directory to drop RLM/LRM marks.

    The original notebook mutated the process working directory. The engine
    applies the same rename only inside the staged job input folder.
    """
    directory = as_path(directory)
    renamed: list[tuple[Path, Path]] = []
    if not directory.exists():
        return renamed
    for item in list(directory.iterdir()):
        new_name = strip_invisible_marks(item.name)
        if new_name != item.name:
            dest = item.with_name(new_name)
            item.rename(dest)
            renamed.append((item, dest))
    return renamed
