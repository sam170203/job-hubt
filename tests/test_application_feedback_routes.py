"""Feedback routes normalize around the canonical TrackerState record."""

from __future__ import annotations

from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from job_hunt.models import Base, Job, RejectionDetail, TrackerState


@pytest.fixture
def db_engine(tmp_data_dir):
    engine = create_engine(f"sqlite:///{tmp_data_dir}/test.db")
    Base.metadata.create_all(engine)
    return engine


@pytest.fixture
def client(db_engine):
    from job_hunt.api import app as app_module
    from job_hunt.api.deps import get_db

    SL = sessionmaker(bind=db_engine)

    def override_db():
        db = SL()
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    app_module.app.dependency_overrides[get_db] = override_db
    with TestClient(app_module.app) as c:
        yield c
    app_module.app.dependency_overrides.clear()


@pytest.fixture
def job(db_engine):
    with sessionmaker(bind=db_engine)() as db:
        j = Job(
            source="greenhouse",
            external_id="ext-1",
            company="Acme",
            title="Backend Engineer",
            url="https://acme.example/jobs/1",
            scraped_at=datetime.utcnow(),
            status="new",
        )
        db.add(j)
        db.commit()
        db.refresh(j)
        return j


def test_outcome_creates_and_updates_tracker_state(client, db_engine, job):
    response = client.post(
        f"/api/applications/db:{job.id}/outcome", json={"stage": "Rejected"}
    )
    assert response.status_code == 200
    assert response.json()["stage"] == "Rejected"

    with sessionmaker(bind=db_engine)() as db:
        ts = db.query(TrackerState).filter_by(job_id=job.id).one()
        assert ts.stage == "Rejected"


def test_outcome_updates_existing_tracker_state(client, db_engine, job):
    for stage in ("Applied", "Interview", "Offer"):
        response = client.post(
            f"/api/applications/db:{job.id}/outcome", json={"stage": stage}
        )
        assert response.status_code == 200

    with sessionmaker(bind=db_engine)() as db:
        assert db.query(TrackerState).filter_by(job_id=job.id).count() == 1
        assert db.query(TrackerState).filter_by(job_id=job.id).one().stage == "Offer"


def test_rejection_reuses_one_tracker_state(client, db_engine, job):
    for _ in range(2):
        response = client.post(
            f"/api/applications/db:{job.id}/rejection", json={"stage": "Rejected"}
        )
        assert response.status_code == 200

    with sessionmaker(bind=db_engine)() as db:
        assert db.query(TrackerState).filter_by(job_id=job.id).count() == 1
        assert db.query(RejectionDetail).count() == 2


def test_interview_round_links_tracker_state(client, db_engine, job):
    response = client.post(
        f"/api/applications/db:{job.id}/interview-rounds",
        json={"roundNumber": 1, "roundType": "Technical"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["roundType"] == "Technical"
    assert body["trackerStateId"] is not None


def test_offer_links_tracker_state(client, db_engine, job):
    response = client.post(
        f"/api/applications/db:{job.id}/offer", json={"salaryBase": 250000}
    )
    assert response.status_code == 200
    assert response.json()["salaryBase"] == 250000


def test_feedback_unknown_job_returns_404(client):
    assert (
        client.post(
            "/api/applications/db:999999/outcome", json={"stage": "Rejected"}
        ).status_code
        == 404
    )
    assert (
        client.post(
            "/api/applications/db:999999/rejection", json={"stage": "Rejected"}
        ).status_code
        == 404
    )
    assert (
        client.post(
            "/api/applications/db:999999/interview-rounds",
            json={"roundNumber": 1},
        ).status_code
        == 404
    )
    assert (
        client.post(
            "/api/applications/db:999999/offer", json={"salaryBase": 100}
        ).status_code
        == 404
    )


def test_feedback_invalid_job_id_returns_422(client):
    response = client.post(
        "/api/applications/db:not-a-number/outcome", json={"stage": "Rejected"}
    )
    assert response.status_code == 422
