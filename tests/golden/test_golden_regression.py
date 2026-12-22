"""Golden comparison against approved customer fixtures.

Full behavioral equivalence is not claimed until the requested customer
packages, external reference files, and original environment specification
are received and compared against the 722d2c0 oracle.
"""

from pathlib import Path

import pytest

FIXTURE_ROOT = Path(__file__).resolve().parents[1] / "fixtures" / "customer"


@pytest.mark.golden
def test_golden_comparison_pending_customer_fixtures():
    if not FIXTURE_ROOT.exists():
        pytest.skip(
            "Customer input/output fixtures are not in the repository. "
            "Do not claim full behavioral equivalence until they are compared."
        )
    raise AssertionError("Golden comparison harness is present but fixtures were not wired.")
