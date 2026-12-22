"""Layer and schema checks ported from the original helpers."""

from __future__ import annotations

import os

import pyogrio

REQUIRED_LAYER_FIELDS = ["Taz_num", "main_secto", "Muni_Heb"]

REQUIRED_LAYER_FILES = {
    ".shx": "geometry index sidecar",
    ".dbf": "attribute table sidecar",
    ".prj": "coordinate system sidecar",
}


class LayerValidationError(Exception):
    """The TAZ layer passed to the baseline chain is invalid."""


def validate_layer(layer_path, required_fields=REQUIRED_LAYER_FIELDS):
    layer_base, _ = os.path.splitext(str(layer_path))
    problems = []

    for extension, explanation in REQUIRED_LAYER_FILES.items():
        if not os.path.exists(layer_base + extension):
            problems.append(
                "missing file: {} ({})".format(os.path.basename(layer_base + extension), explanation)
            )

    if not problems:
        try:
            layer_info = pyogrio.read_info(str(layer_path))
        except Exception as e:
            problems.append("cannot read layer: {}: {}".format(type(e).__name__, e))
        else:
            layer_fields = list(layer_info["fields"])
            missing_fields = [field for field in required_fields if field not in layer_fields]
            if missing_fields:
                problems.append("missing fields: {}".format(", ".join(missing_fields)))
                problems.append("existing fields: {}".format(", ".join(layer_fields)))
            if layer_info["features"] == 0:
                problems.append("layer is empty (0 polygons)")

    if problems:
        raise LayerValidationError("{}\n{}".format(layer_path, "\n".join(problems)))
