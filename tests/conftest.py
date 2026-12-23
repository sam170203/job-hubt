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


@pytest.fixture
def api():
    """The real app on a real, empty database. No overrides."""
    from fastapi.testclient import TestClient

    from job_hunt.api.app import app

    # raise_server_exceptions=False: see the 500 body a browser would see.
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client


@pytest.fixture
def make_job(api):
    """Insert a job and return its ``db:<id>``."""
    from job_hunt.clock import utcnow
    from job_hunt.db import session_scope
    from job_hunt.models import Job

    def _make(company: str = "Acme", title: str = "Engineer", **fields) -> str:
        with session_scope() as s:
            job = Job(
                source="test",
                company=company,
                title=title,
                url=f"https://example.com/{company}",
                scraped_at=utcnow(),
                **fields,
            )
            s.add(job)
            s.flush()
            return f"db:{job.id}"

    return _make
