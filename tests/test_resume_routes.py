"""Tests for resume management endpoints."""

from __future__ import annotations

import io
from datetime import datetime
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from job_hunt.models import Base, Resume


@pytest.fixture
def db_engine(tmp_data_dir):
    engine = create_engine(f"sqlite:///{tmp_data_dir}/test.db")
    Base.metadata.create_all(engine)
    return engine


@pytest.fixture
def client(db_engine, tmp_data_dir):
    from job_hunt.api import app as app_module
    from job_hunt.api.deps import get_db
    from sqlalchemy.orm import sessionmaker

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


MINIMAL_PDF = (
    b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj "
    b"2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj "
    b"3 0 obj<</Type/Page/MediaBox[0 0 612 792]/Parent 2 0 R>>endobj "
    b"xref\n0 4\n0000000000 65535 f\n0000000009 00000 n\n"
    b"0000000058 00000 n\n0000000115 00000 n\n"
    b"trailer<</Size 4/Root 1 0 R>>\nstartxref\n190\n%%EOF"
)


def _upload(client, name="Backend Resume", version="v1", tags="Backend,Python"):
    return client.post(
        "/api/resumes",
        data={"name": name, "version": version, "tags": tags},
        files={"file": ("resume.pdf", io.BytesIO(MINIMAL_PDF), "application/pdf")},
    )


def test_upload_resume_returns_201(client):
    with patch("job_hunt.api.routes.resumes._extract_text", return_value="python fastapi postgres"):
        resp = _upload(client)
    assert resp.status_code == 200
    body = resp.json()
    assert body["name"] == "Backend Resume"
    assert body["version"] == "v1"
    assert body["isActive"] is True
    assert "id" in body


def test_upload_extracts_skills(client):
    with patch("job_hunt.api.routes.resumes._extract_text", return_value="Python TypeScript Kubernetes"):
        resp = _upload(client)
    body = resp.json()
    assert "Python" in body["extractedSkills"]
    assert "TypeScript" in body["extractedSkills"]


def test_upload_derives_role_profile_genai(client):
    with patch("job_hunt.api.routes.resumes._extract_text", return_value="langchain llm openai rag"):
        resp = _upload(client, name="GenAI Resume", tags="GenAI")
    assert resp.json()["roleProfile"] == "GenAI"


def test_upload_derives_role_profile_ml(client):
    with patch("job_hunt.api.routes.resumes._extract_text", return_value="pytorch deep learning neural"):
        resp = _upload(client, name="ML Resume", tags="ML")
    assert resp.json()["roleProfile"] == "ML"


def test_upload_defaults_role_profile_to_backend(client):
    with patch("job_hunt.api.routes.resumes._extract_text", return_value="distributed systems go rust"):
        resp = _upload(client, name="Backend Resume")
    assert resp.json()["roleProfile"] == "Backend"


def test_list_resumes(client):
    with patch("job_hunt.api.routes.resumes._extract_text", return_value=""):
        _upload(client, name="R1")
        _upload(client, name="R2")
    resp = client.get("/api/resumes")
    assert resp.status_code == 200
    names = [r["name"] for r in resp.json()]
    assert "R1" in names
    assert "R2" in names


def test_get_resume(client):
    with patch("job_hunt.api.routes.resumes._extract_text", return_value=""):
        r_id = _upload(client, name="Single").json()["id"]
    resp = client.get(f"/api/resumes/{r_id}")
    assert resp.status_code == 200
    assert resp.json()["name"] == "Single"


def test_patch_resume(client):
    with patch("job_hunt.api.routes.resumes._extract_text", return_value=""):
        r_id = _upload(client).json()["id"]
    resp = client.patch(f"/api/resumes/{r_id}", json={"name": "Updated Name", "version": "v2"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["name"] == "Updated Name"
    assert body["version"] == "v2"


def test_delete_resume_soft_deletes(client):
    with patch("job_hunt.api.routes.resumes._extract_text", return_value=""):
        r_id = _upload(client).json()["id"]
    resp = client.delete(f"/api/resumes/{r_id}")
    assert resp.status_code == 204
    # Should not appear in list
    listed = [r["id"] for r in client.get("/api/resumes").json()]
    assert r_id not in listed


def test_upload_rejects_non_pdf(client):
    resp = client.post(
        "/api/resumes",
        data={"name": "Bad"},
        files={"file": ("doc.txt", io.BytesIO(b"hello"), "text/plain")},
    )
    assert resp.status_code == 422


def test_upload_rejects_oversized_file(client):
    big = b"A" * (11 * 1024 * 1024)
    resp = client.post(
        "/api/resumes",
        data={"name": "Big"},
        files={"file": ("big.pdf", io.BytesIO(big), "application/pdf")},
    )
    assert resp.status_code == 422
