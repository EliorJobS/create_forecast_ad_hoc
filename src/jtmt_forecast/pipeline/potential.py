"""Optional housing potential workflow."""

from __future__ import annotations

from jtmt_forecast.jobs.status import StageError
from jtmt_forecast.potential.orchestrate import run_potential


def run_potential_workflow(ctx, candidate_root, client_dir=None):
    try:
        return run_potential(ctx.config, ctx.catalog, candidate_root, client_dir=client_dir)
    except Exception as exc:
        raise StageError("potential", str(exc)) from exc
