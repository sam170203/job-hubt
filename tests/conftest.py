"""Pytest fixtures shared across tests."""

from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def _isolated_environment(tmp_path_factory, monkeypatch):
    """Never let a test touch the developer's real database or credentials.

    Some suites delete every row they can see. Without this, running ``pytest``
    in a working checkout wiped ``data/jobs.db``.
    """
    from job_hunt import db, settings

    data_dir = tmp_path_factory.mktemp("jobos-data")
    monkeypatch.setenv("JOB_HUNT_DATA_DIR", str(data_dir))
    # Auth has its own suite; everything else tests behaviour behind the login.
    monkeypatch.setenv("JOBOS_AUTH_DISABLED", "1")
    settings.get_data_dir.cache_clear()
    db.reset_engine_for_testing()
    yield data_dir
    db.reset_engine_for_testing()
    settings.get_data_dir.cache_clear()


@pytest.fixture
def tmp_data_dir(_isolated_environment) -> Path:
    """The per-test data directory."""
    return _isolated_environment
