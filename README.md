# JTMT forecast engine

Technical refactor of the JTMT ad-hoc forecasting notebooks into a Python 3.12 package.

The original notebooks and helpers remain in this repository as regression oracles. The default runtime reference set is upstream `d8cb16d`. Version `722d2c0` remains selectable and keeps the previous PUMA layer and templates. See [docs/OPERATOR.md](docs/OPERATOR.md) for CLI, Docker, and AWS handoff notes, and [docs/REGRESSION_COVERAGE.md](docs/REGRESSION_COVERAGE.md) for cumulative customer regression coverage.

Kfar Oranim matched the original `722d2c0` engine on both scenarios. That historical result is preserved in [docs/GOLDEN_REGRESSION.md](docs/GOLDEN_REGRESSION.md). After synchronization, 12 standard customer scenarios matched a fresh original `d8cb16d` oracle. See [README_EQUIVALENCE_AUDIT.md](README_EQUIVALENCE_AUDIT.md) for the original audit findings, [docs/SYNC_D8CB16D.md](docs/SYNC_D8CB16D.md) for the first `d8cb16d` synchronization record, and [docs/BEIT_SHEMESH_COMPATIBILITY.md](docs/BEIT_SHEMESH_COMPATIBILITY.md) for the separate Beit Shemesh assessment.
