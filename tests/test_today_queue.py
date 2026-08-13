"""Tests for the Apply Today queue endpoint."""

from __future__ import annotations

from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from job_hunt.models import Base, Job, Resume, TrackerState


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
def seeded_jobs(db_engine):
    SL = sessionmaker(bind=db_engine)
    db = SL()
    now = datetime.utcnow()

    resume = Resume(
        id="r1",
        filename_original="ml.pdf",
        filename_stored="ml.pdf",
        name="ML Resume",
        role_profile="ML",
        extracted_skills=["Python", "PyTorch", "RAG"],
        extracted_text="Python Python Python. PyTorch PyTorch PyTorch. RAG RAG RAG.",
        uploaded_at=now,
        is_active=True,
    )
    db.add(resume)

    j1 = Job(
        id=1,
        source="test",
        company="FreshCo",
        title="ML Engineer",
        url="https://example.com/1",
        jd_text="Python Python Python. PyTorch PyTorch PyTorch. RAG RAG RAG.",
        tech_tags=["Python", "PyTorch", "RAG"],
        role_tag="ML",
        seniority_tag=None,
        posted_at=now,
        scraped_at=now,
        hidden=False,
    )
    j2 = Job(
        id=2,
        source="test",
        company="MidCo",
        title="ML Platform Engineer",
        url="https://example.com/2",
        jd_text="Python Python. PyTorch PyTorch. Docker.",
        tech_tags=["Python", "PyTorch", "Docker"],
        role_tag="ML",
        seniority_tag=None,
        posted_at=now,
        scraped_at=now,
        hidden=False,
    )
    j3 = Job(
        id=3,
        source="test",
        company="HiddenCo",
        title="ML Lead",
        url="https://example.com/3",
        jd_text="Python Python Python. PyTorch PyTorch PyTorch. RAG RAG RAG.",
        tech_tags=["Python", "PyTorch", "RAG"],
        role_tag="ML",
        seniority_tag=None,
        posted_at=now,
        scraped_at=now,
        hidden=False,
    )
    db.add_all([j1, j2, j3])

    db.add_all(
        [
            TrackerState(job_id=2, stage="Interested", hidden=False, position=1, updated_at=now),
            TrackerState(job_id=3, stage="Interested", hidden=True, position=1, updated_at=now),
        ]
    )
    db.commit()
    db.close()
    return db_engine


def test_today_queue_excludes_hidden_and_orders_apply_before_consider(client, seeded_jobs):
    response = client.get("/api/today/queue")
    assert response.status_code == 200
    items = response.json()
    assert all(not item["state"] or not item["state"]["hidden"] for item in items)
    assert items == sorted(
        items, key=lambda item: item["recommendation"]["score"], reverse=True
    )
    assert [item["recommendation"]["decision"] for item in items] == ["apply", "consider"]
    assert items[0]["job"]["id"] == "db:1"
    assert items[1]["job"]["id"] == "db:2"
    assert items[1]["state"]["jobId"] == "db:2"


def test_today_queue_limit(client, seeded_jobs):
    resp = client.get("/api/today/queue?limit=1")
    assert resp.status_code == 200
    assert len(resp.json()) == 1


def test_today_queue_limit_out_of_range(client, seeded_jobs):
    assert client.get("/api/today/queue?limit=0").status_code == 422
    assert client.get("/api/today/queue?limit=51").status_code == 422


def test_today_queue_no_jobs(client):
    resp = client.get("/api/today/queue")
    assert resp.status_code == 200
    assert resp.json() == []
