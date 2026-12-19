"""Fixture global: isolate bandit DB per test session."""
import os
import pathlib
import tempfile

import pytest


@pytest.fixture(autouse=True, scope="session")
def _isolate_bandit_db():
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="wy_test_")) / "bandit.db"
    old = os.environ.get("WY_BANDIT_DB")
    os.environ["WY_BANDIT_DB"] = str(tmp)
    yield tmp
    if old is None:
        os.environ.pop("WY_BANDIT_DB", None)
    else:
        os.environ["WY_BANDIT_DB"] = old
