# JTMT forecast engine

Technical refactor of the JTMT ad-hoc forecasting notebooks into a Python 3.12 package.

The original notebooks and helpers from `722d2c0` remain in this repository as the regression oracle. See [docs/OPERATOR.md](docs/OPERATOR.md) for CLI, Docker, and AWS handoff notes, and [docs/GOLDEN_REGRESSION.md](docs/GOLDEN_REGRESSION.md) for the Kfar Oranim comparison.

Kfar Oranim matches the original engine on both scenarios. Customer-package discrepancies are documented separately. Full behavioral equivalence for every customer package is not claimed. See [README_EQUIVALENCE_AUDIT.md](README_EQUIVALENCE_AUDIT.md) for the audit findings, approved corrections, and remaining gaps.
