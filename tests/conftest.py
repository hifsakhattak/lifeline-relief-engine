"""Shared test setup.

* puts src/ on the import path;
* `data` fixture: the master dataset (tests that need it are skipped if it is missing);
* fault injection: if the environment variable LIFELINE_FAULT names a fault from
  tests/fault_injection/faults.py, that deliberate bug is patched into the code
  before the tests run (see tests/fault_injection/run_faults.py).
"""
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
sys.path.insert(0, HERE)


def pytest_configure(config):
    fault = os.environ.get("LIFELINE_FAULT")
    if fault:
        from fault_injection import faults
        faults.apply(fault)


@pytest.fixture(scope="session")
def data():
    from lifeline.data import MasterData
    try:
        return MasterData()
    except FileNotFoundError:
        pytest.skip("master dataset not found (put master_release_v1 in data/master or set LIFELINE_DATA)")
