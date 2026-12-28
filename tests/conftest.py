from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]


def pytest_addoption(parser):
    parser.addoption("--customer-fixture", action="store", default=None)
    parser.addoption("--legacy-outputs", action="store", default=None)
    parser.addoption("--refactored-outputs", action="store", default=None)
    parser.addoption("--published-root", action="store", default=None)
    parser.addoption("--golden-report", action="store", default=None)


@pytest.fixture
def repo_root():
    return REPO_ROOT
