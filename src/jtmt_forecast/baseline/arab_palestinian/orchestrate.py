"""Arab and Palestinian chain."""

from __future__ import annotations

from jtmt_forecast.baseline.arab_palestinian.arab_growth import run_arab_growth
from jtmt_forecast.baseline.arab_palestinian.arab_kibolet import run_arab_kibolet
from jtmt_forecast.baseline.arab_palestinian.palestinian import run_palestinian


def run_arab_and_palestinian(paths):
    run_palestinian(paths)
    run_arab_growth(paths)
    return run_arab_kibolet(paths)
