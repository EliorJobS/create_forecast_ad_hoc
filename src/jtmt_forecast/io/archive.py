"""Archive previous dated outputs and zip shapefile packages."""

from __future__ import annotations

import re
import shutil
import zipfile
from pathlib import Path
from typing import Iterable, List, Tuple, Union


def archive_old_outputs(
    base_dir: str | Path,
    scenarios: Iterable[str],
    extensions: Tuple[str, ...] = (".xlsx",),
    archive_subdir: str = "OLD",
    dry_run: bool = False,
    name_contains: str | Iterable[str] | None = None,
    match_basename_pattern: Union[str, Path, None] = None,
) -> List[tuple[Path, Path]]:
    moved: List[tuple[Path, Path]] = []
    base = Path(base_dir)
    extensions_lower = {ext.lower() for ext in extensions}
    name_filters = None
    if name_contains is not None:
        if isinstance(name_contains, str):
            name_filters = [name_contains.lower()]
        else:
            name_filters = [token.lower() for token in name_contains]
    canonical_ref = None
    if match_basename_pattern:
        ref_name = Path(match_basename_pattern).name.lower()
        canonical_ref = re.sub(r"\d", "#", ref_name)

    for scenario in scenarios:
        source_dir = base / scenario
        target_dir = source_dir / archive_subdir
        if not source_dir.exists():
            continue
        target_dir.mkdir(parents=True, exist_ok=True)
        for item in source_dir.iterdir():
            if not item.is_file():
                continue
            if item.suffix.lower() not in extensions_lower:
                continue
            if name_filters:
                lowered_name = item.name.lower()
                if not any(token in lowered_name for token in name_filters):
                    continue
            if canonical_ref is not None:
                candidate_canonical = re.sub(r"\d", "#", item.name.lower())
                if candidate_canonical != canonical_ref:
                    continue
            dest = target_dir / item.name
            if dry_run:
                moved.append((item, dest))
            else:
                try:
                    shutil.move(str(item), str(dest))
                    moved.append((item, dest))
                except PermissionError:
                    continue
    return moved


def zip_shapefiles(
    shp_paths: Iterable[str | Path],
    zip_path: str | Path,
    extensions: Tuple[str, ...] = (".shp", ".dbf", ".shx", ".cpg", ".prj"),
) -> Path:
    zip_path = Path(zip_path)
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for shp_path in shp_paths:
            shp_path = Path(shp_path)
            for ext in extensions:
                sidecar = shp_path.with_suffix(ext)
                if sidecar.exists():
                    zf.write(sidecar, arcname=sidecar.name)
    return zip_path
