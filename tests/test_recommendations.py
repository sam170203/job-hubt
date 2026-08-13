"""Pure-service tests for deterministic job recommendations."""

from __future__ import annotations

from datetime import datetime
from uuid import uuid4

import pytest

from job_hunt.models import Job, Resume, TrackerState

NOW = datetime(2026, 8, 13)


def _make_job(**overrides) -> Job:
    defaults = dict(
        id=1,
        source="test",
        company="Acme",
        title="ML Engineer",
        url="https://example.com/jobs/1",
        jd_text="Python Python Python. PyTorch PyTorch PyTorch. RAG RAG RAG.",
        tech_tags=["Python", "PyTorch", "RAG"],
        role_tag="ML",
        seniority_tag=None,
        posted_at=datetime(2026, 8, 10),
        scraped_at=datetime(2026, 8, 10),
        hidden=False,
    )
    defaults.update(overrides)
    return Job(**defaults)


def _make_resume(skills, text, role_profile="ML", is_active=True) -> Resume:
    return Resume(
        id=str(uuid4()),
        filename_original="resume.pdf",
        filename_stored="resume.pdf",
        name="ML Resume",
        role_profile=role_profile,
        extracted_skills=skills,
        extracted_text=text,
        uploaded_at=datetime(2026, 7, 1),
        is_active=is_active,
    )


@pytest.fixture
def job() -> Job:
    return _make_job()


@pytest.fixture
def strong_resume() -> Resume:
    return _make_resume(
        ["Python", "PyTorch", "RAG"],
        "Python Python Python. PyTorch PyTorch PyTorch. RAG RAG RAG.",
    )


@pytest.fixture
def weak_resume() -> Resume:
    return _make_resume(["Python"], "Python experience.", role_profile="Backend")


def test_fresh_high_match_job_is_apply_recommendation(job, strong_resume):
    from job_hunt.intelligence.recommendations import recommend_job

    result = recommend_job(job, [strong_resume], None, now=NOW)
    assert result.decision == "apply"
    assert result.score >= 80
    assert "strong resume match" in result.reasons
    assert result.best_resume_id == strong_resume.id


def test_missing_critical_skill_is_not_apply(job, weak_resume):
    from job_hunt.intelligence.recommendations import recommend_job

    result = recommend_job(job, [weak_resume], None, now=NOW)
    assert result.decision in {"consider", "skip"}
    assert result.missing_skills
    assert any("missing critical skill" in r for r in result.reasons)


def test_stale_job_is_not_apply(job, strong_resume):
    from job_hunt.intelligence.recommendations import recommend_job

    job.posted_at = datetime(2026, 4, 1)
    job.scraped_at = datetime(2026, 4, 1)
    result = recommend_job(job, [strong_resume], None, now=NOW)
    assert result.score < 80
    assert "posted long ago" in result.reasons


def test_hidden_tracker_forces_skip(job, strong_resume):
    from job_hunt.intelligence.recommendations import recommend_job

    tracker = TrackerState(job_id=1, stage="Interested", hidden=True, updated_at=NOW)
    result = recommend_job(job, [strong_resume], tracker, now=NOW)
    assert result.decision == "skip"
    assert "hidden from tracker" in result.reasons


def test_already_applied_forces_skip(job, strong_resume):
    from job_hunt.intelligence.recommendations import recommend_job

    tracker = TrackerState(job_id=1, stage="Applied", hidden=False, updated_at=NOW)
    result = recommend_job(job, [strong_resume], tracker, now=NOW)
    assert result.decision == "skip"
    assert "already applied" in result.reasons


def test_no_active_resume_is_consider(job):
    from job_hunt.intelligence.recommendations import recommend_job

    result = recommend_job(job, [], None, now=NOW)
    assert result.decision == "consider"
    assert "no active resume" in result.reasons
    assert result.best_resume_id is None


def test_chooses_best_resume(job, strong_resume, weak_resume):
    from job_hunt.intelligence.recommendations import recommend_job

    result = recommend_job(job, [weak_resume, strong_resume], None, now=NOW)
    assert result.best_resume_id == strong_resume.id
    assert set(result.matched_skills) == {"Python", "PyTorch", "RAG"}


def test_recommendation_is_deterministic(job, strong_resume):
    from job_hunt.intelligence.recommendations import recommend_job

    first = recommend_job(job, [strong_resume], None, now=NOW)
    second = recommend_job(job, [strong_resume], None, now=NOW)
    assert first.score == second.score
    assert first.decision == second.decision
    assert first.reasons == second.reasons
