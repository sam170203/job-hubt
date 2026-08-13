"""Tests for job-to-resumes match endpoint."""

from __future__ import annotations

from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from job_hunt.models import Base, Job, Resume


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
def seeded_db(db_engine):
    SL = sessionmaker(bind=db_engine)
    db = SL()

    job = Job(
        id=1,
        source="test",
        company="Acme",
        title="ML Engineer",
        url="https://example.com/job/1",
        jd_text="Looking for Python expert with PyTorch.",
        tech_tags=["Python", "PyTorch", "RAG"],
        role_tag="ML",
        seniority_tag="senior",
        scraped_at=datetime.utcnow(),
    )
    db.add(job)

    r1 = Resume(
        id="r1",
        filename_original="ml_resume.pdf",
        filename_stored="r1.pdf",
        name="ML Resume",
        role_profile="ML",
        extracted_skills=["Python", "PyTorch", "RAG", "Kubernetes"],
        extracted_text="Python expert. PyTorch daily. RAG systems.",
        uploaded_at=datetime.utcnow(),
        is_active=True,
    )
    r2 = Resume(
        id="r2",
        filename_original="backend_resume.pdf",
        filename_stored="r2.pdf",
        name="Backend Resume",
        role_profile="Backend",
        extracted_skills=["Go", "PostgreSQL"],
        extracted_text="Go backend services. PostgreSQL.",
        uploaded_at=datetime.utcnow(),
        is_active=True,
    )
    r3 = Resume(
        id="r3",
        filename_original="inactive_resume.pdf",
        filename_stored="r3.pdf",
        name="Inactive Resume",
        role_profile="ML",
        extracted_skills=["Python"],
        uploaded_at=datetime.utcnow(),
        is_active=False,
    )
    db.add_all([r1, r2, r3])
    db.commit()
    db.close()
    return db_engine


def test_match_job_to_resumes_returns_ranked_matches(client, seeded_db):
    resp = client.get("/api/jobs/1/matches")
    assert resp.status_code == 200
    body = resp.json()
    assert "matches" in body
    matches = body["matches"]
    assert len(matches) == 2  # only active resumes
    assert matches[0]["resumeId"] == "r1"
    assert matches[0]["resumeName"] == "ML Resume"
    assert matches[0]["score"] > matches[1]["score"]
    assert "resumeId" in matches[0]
    assert "resumeName" in matches[0]
    assert "score" in matches[0]
    assert "matchedSkills" in matches[0]
    assert "missingSkills" in matches[0]
    assert "confidenceLabel" in matches[0]


def test_match_job_to_resumes_no_active_resumes(client, seeded_db):
    SL = sessionmaker(bind=seeded_db)
    db = SL()
    for r in db.query(Resume).all():
        r.is_active = False
    db.commit()
    db.close()

    resp = client.get("/api/jobs/1/matches")
    assert resp.status_code == 200
    body = resp.json()
    assert body["matches"] == []


def test_match_job_to_resumes_nonexistent_job(client, seeded_db):
    resp = client.get("/api/jobs/999/matches")
    assert resp.status_code == 404
    assert resp.json()["detail"] == "Job not found"


def test_recommendation_endpoint_returns_recommendation(client, seeded_db):
    resp = client.get("/api/jobs/1/recommendation")
    assert resp.status_code == 200
    body = resp.json()
    assert body["jobId"] == "db:1"
    assert body["decision"] in {"apply", "consider", "skip"}
    assert isinstance(body["score"], int) and 0 <= body["score"] <= 100
    assert isinstance(body["reasons"], list) and body["reasons"]
    assert body["bestResumeId"] == "r1"


def test_recommendation_endpoint_unknown_job_returns_404(client, seeded_db):
    resp = client.get("/api/jobs/999/recommendation")
    assert resp.status_code == 404
    assert resp.json()["detail"] == "Job not found"


def test_recommendation_endpoint_no_active_resumes_is_consider(client, seeded_db):
    SL = sessionmaker(bind=seeded_db)
    db = SL()
    for r in db.query(Resume).all():
        r.is_active = False
    db.commit()
    db.close()

    resp = client.get("/api/jobs/1/recommendation")
    assert resp.status_code == 200
    body = resp.json()
    assert body["decision"] == "consider"
    assert "no active resume" in body["reasons"]
