"""Tests for the resume-job matching engine."""

from __future__ import annotations

import pytest

from job_hunt.intelligence.match_engine import (
    MatchResult,
    ScoredResume,
    _confidence_label,
    _education_match,
    _experience_alignment,
    _keyword_density_score,
    _missing_penalty,
    _role_alignment,
    _seniority_alignment,
    _skill_overlap_score,
    compute_ats_score,
    match_resume_to_job,
    rank_resumes,
)


class FakeSkill:
    def __init__(self, name: str, importance: float = 0.5):
        self.name = name
        self.importance = importance


# ── Skill overlap (3.1) ──────────────────────────────────────────────────────


def test_skill_overlap_perfect_match():
    jd_skills = [FakeSkill("Python", 0.95), FakeSkill("PyTorch", 0.85)]
    score, matched, missing = _skill_overlap_score(jd_skills, ["Python", "PyTorch"])
    assert score == 1.0
    assert matched == ["Python", "PyTorch"]
    assert missing == []


def test_skill_overlap_partial():
    jd_skills = [FakeSkill("Python", 0.95), FakeSkill("Rust", 0.85)]
    score, matched, missing = _skill_overlap_score(jd_skills, ["Python"])
    assert score == pytest.approx(0.95 / 1.8, rel=1e-4)
    assert matched == ["Python"]
    assert missing == ["Rust"]


def test_skill_overlap_no_match():
    jd_skills = [FakeSkill("Python", 0.95)]
    score, matched, missing = _skill_overlap_score(jd_skills, ["Rust"])
    assert score == 0.0
    assert matched == []
    assert missing == ["Python"]


def test_skill_overlap_empty_jd():
    score, matched, missing = _skill_overlap_score([], ["Python"])
    assert score == 0.5
    assert matched == []
    assert missing == []


# ── Experience alignment (3.2) ───────────────────────────────────────────────


def test_experience_meets_minimum():
    assert _experience_alignment(5.0, 3.0) == 1.0


def test_experience_close_enough():
    assert _experience_alignment(2.5, 3.0) == pytest.approx(0.7, rel=1e-4)


def test_experience_below_threshold():
    assert _experience_alignment(1.0, 5.0) == 0.2


def test_experience_missing_data():
    assert _experience_alignment(None, 5.0) == 0.5
    assert _experience_alignment(5.0, None) == 0.5


# ── Role alignment (3.3) ─────────────────────────────────────────────────────


def test_role_alignment_match():
    assert _role_alignment("ML", "ML") == 1.0


def test_role_alignment_mismatch():
    assert _role_alignment("ML", "Frontend") == 0.3


def test_role_alignment_missing():
    assert _role_alignment(None, "ML") == 0.5


# ── Seniority alignment (3.4) ────────────────────────────────────────────────


def test_seniority_same():
    assert _seniority_alignment("senior", "senior") == 1.0


def test_seniority_one_off():
    assert _seniority_alignment("senior", "staff") == pytest.approx(0.7, rel=1e-4)


def test_seniority_two_off():
    assert _seniority_alignment("junior", "senior") == 0.3


def test_seniority_three_off():
    assert _seniority_alignment("junior", "principal") == 0.0


# ── Keyword density (3.5) ────────────────────────────────────────────────────


def test_keyword_density_all_present():
    skills = [FakeSkill("Python", 0.9)]
    score = _keyword_density_score(skills, "Python is great. I use Python daily. Python is fun. Python!")
    # 4 mentions, target is 3 -> min(4/3, 1) = 1.0
    assert score == 1.0


def test_keyword_density_partial():
    skills = [FakeSkill("Python", 0.9)]
    score = _keyword_density_score(skills, "Python is great.")
    # 1 mention, target is 3 -> 1/3
    assert score == pytest.approx(1.0 / 3.0, rel=1e-4)


# ── Education match (3.6) ────────────────────────────────────────────────────


def test_education_has_degree():
    assert _education_match(True, True) == 1.0


def test_education_no_degree_required():
    assert _education_match(False, False) == 1.0


def test_education_no_degree_required_not_specified():
    assert _education_match(False, None) == 1.0


def test_education_missing_degree():
    assert _education_match(False, True) == 0.3


# ── Missing critical penalty (3.7) ───────────────────────────────────────────


def test_missing_penalty_none():
    skills = [FakeSkill("Python", 0.9), FakeSkill("Rust", 0.5)]
    assert _missing_penalty(skills, []) == 0.0


def test_missing_penalty_some():
    skills = [FakeSkill("Python", 0.9), FakeSkill("Rust", 0.8), FakeSkill("Go", 0.3)]
    penalty = _missing_penalty(skills, ["Rust"])
    assert penalty == 0.5


def test_missing_penalty_all():
    skills = [FakeSkill("Python", 0.9), FakeSkill("Rust", 0.8)]
    penalty = _missing_penalty(skills, ["Python", "Rust"])
    assert penalty == 1.0


# ── ATS score ────────────────────────────────────────────────────────────────


def test_ats_score_full_match():
    score = compute_ats_score("Python Rust Kubernetes", "Python Rust Kubernetes Docker")
    assert score > 50.0


def test_ats_score_no_match():
    score = compute_ats_score("Python", "Rust")
    assert score == 0.0


def test_ats_score_empty():
    assert compute_ats_score(None, "text") == 50.0
    assert compute_ats_score("text", "") == 50.0


# ── Confidence labels ────────────────────────────────────────────────────────


def test_confidence_labels():
    assert _confidence_label(0.85) == "Excellent"
    assert _confidence_label(0.70) == "Good"
    assert _confidence_label(0.55) == "Moderate"
    assert _confidence_label(0.40) == "Weak"
    assert _confidence_label(0.20) == "Poor"


# ── Full match integration ───────────────────────────────────────────────────


def test_full_match_high_score():
    result = match_resume_to_job(
        resume_skills=["Python", "PyTorch", "RAG", "Kubernetes"],
        resume_text="Python expert. PyTorch daily. RAG systems. Kubernetes.",
        resume_role_profile="ML",
        jd_skills=[FakeSkill("Python", 0.95), FakeSkill("PyTorch", 0.9), FakeSkill("RAG", 0.8)],
        jd_text="Looking for Python expert with PyTorch and RAG.",
        jd_role_profile="ML",
    )
    assert result.score > 0.5
    assert "Python" in result.matched_skills
    assert result.confidence_label in ("Excellent", "Good", "Moderate")


def test_full_match_low_score():
    result = match_resume_to_job(
        resume_skills=["Python"],
        resume_text="Python.",
        resume_role_profile="Backend",
        jd_skills=[
            FakeSkill("PyTorch", 0.9), FakeSkill("RAG", 0.8), FakeSkill("LangChain", 0.7),
        ],
        jd_text="Need PyTorch RAG LangChain.",
        jd_role_profile="ML",
    )
    assert result.score < 0.5
    assert len(result.missing_skills) > 0
    assert len(result.matched_skills) == 0


def test_rank_resumes():
    resumes = [
        ScoredResume(
            resume_id="1", resume_name="ML Resume",
            result=MatchResult(score=0.8, matched_skills=[], missing_skills=[], ats_score=80,
                               skill_overlap=0.8, experience_alignment=0.5, role_alignment=0.5,
                               seniority_alignment=0.5, keyword_density=0.5, education_match=0.5,
                               missing_penalty=0.0, confidence_label="Excellent"),
        ),
        ScoredResume(
            resume_id="2", resume_name="Backend Resume",
            result=MatchResult(score=0.4, matched_skills=[], missing_skills=[], ats_score=40,
                               skill_overlap=0.4, experience_alignment=0.5, role_alignment=0.5,
                               seniority_alignment=0.5, keyword_density=0.5, education_match=0.5,
                               missing_penalty=0.0, confidence_label="Weak"),
        ),
    ]
    ranked = rank_resumes(resumes)
    assert ranked[0].resume_id == "1"
    assert ranked[1].resume_id == "2"


