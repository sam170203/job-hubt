"""Resume-Job matching engine implementing the algorithm from docs/superpowers/intelligence/resume_match_algorithm.md."""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Protocol


# ── Types ────────────────────────────────────────────────────────────────────


class SkillEntry(Protocol):
    name: str
    importance: float  # 0-1 from JD analysis


@dataclass
class MatchResult:
    score: float          # 0-1 normalized
    matched_skills: list[str]
    missing_skills: list[str]
    ats_score: float      # 0-100
    skill_overlap: float
    experience_alignment: float
    role_alignment: float
    seniority_alignment: float
    keyword_density: float
    education_match: float
    missing_penalty: float
    confidence_label: str
    explanation: str = ""


# ── Default weights ──────────────────────────────────────────────────────────

DEFAULT_WEIGHTS = {
    "skill_overlap": 0.35,
    "experience_alignment": 0.20,
    "role_alignment": 0.15,
    "seniority_alignment": 0.10,
    "keyword_density": 0.10,
    "education_match": 0.05,
    "missing_penalty": 0.05,
}

# Minimum keyword mentions by importance bracket
MIN_MENTIONS = [
    (0.8, 3),   # critical
    (0.6, 2),   # important
    (0.3, 1),   # nice
    (0.0, 0),   # minor
]

SENIORITY_LEVELS = ["junior", "mid", "senior", "staff", "principal"]
SENIORITY_SCORES = {level: i / (len(SENIORITY_LEVELS) - 1) for i, level in enumerate(SENIORITY_LEVELS)}

CONFIDENCE_LABELS = [
    (0.80, "Excellent"),
    (0.65, "Good"),
    (0.50, "Moderate"),
    (0.35, "Weak"),
    (0.00, "Poor"),
]


# ── Tokenizer helpers ────────────────────────────────────────────────────────

_STOPWORDS: set[str] = {
    "the", "and", "for", "with", "that", "this", "are", "was", "you", "your",
    "our", "will", "have", "has", "been", "from", "they", "their", "what",
    "about", "not", "but", "can", "all", "more", "also", "its", "how", "who",
    "any", "some", "into", "than", "when", "would", "should", "could", "may",
    "other", "over", "such", "well", "just", "use", "using", "used", "work",
    "new", "get", "set", "out", "one", "two", "like", "even", "most",
}


def _tokenize(text: str) -> list[str]:
    return [
        w for w in re.findall(r"[a-z]\w+", text.lower())
        if w not in _STOPWORDS and len(w) > 2
    ]


def _keyword_counts(text: str) -> Counter:
    return Counter(_tokenize(text))


# ── Skill overlap (3.1) ──────────────────────────────────────────────────────


def _skill_overlap_score(
    jd_skills: list[SkillEntry],
    resume_skills: list[str],
) -> tuple[float, list[str], list[str]]:
    if not jd_skills:
        return 0.5, [], []

    resume_lower = {s.lower() for s in resume_skills}
    total_importance = 0.0
    weighted_sum = 0.0
    matched: list[str] = []
    missing: list[str] = []

    for skill in jd_skills:
        total_importance += skill.importance
        if skill.name.lower() in resume_lower:
            weighted_sum += skill.importance * 1.0
            matched.append(skill.name)
        else:
            missing.append(skill.name)

    score = weighted_sum / total_importance if total_importance > 0 else 0.0
    return score, matched, missing


# ── Experience alignment (3.2) ───────────────────────────────────────────────


def _experience_alignment(
    resume_years: float | None,
    jd_min_years: float | None,
) -> float:
    if resume_years is None or jd_min_years is None or jd_min_years <= 0:
        return 0.5  # neutral when data is missing

    if resume_years >= jd_min_years:
        return 1.0
    if resume_years >= jd_min_years * 0.7:
        return 0.7
    return resume_years / jd_min_years


# ── Role alignment (3.3) ─────────────────────────────────────────────────────


def _role_alignment(
    resume_role_profile: str | None,
    jd_role_profile: str | None,
) -> float:
    if not resume_role_profile or not jd_role_profile:
        return 0.5
    if resume_role_profile.lower() == jd_role_profile.lower():
        return 1.0
    return 0.3


# ── Seniority alignment (3.4) ────────────────────────────────────────────────


def _seniority_score(level: str | None) -> float:
    if not level:
        return 0.5
    return SENIORITY_SCORES.get(level.lower(), 0.5)


def _seniority_alignment(
    resume_seniority: str | None,
    jd_seniority: str | None,
) -> float:
    r_score = _seniority_score(resume_seniority)
    j_score = _seniority_score(jd_seniority)
    diff = abs(r_score - j_score)

    if diff < 0.01:
        return 1.0
    if diff <= 0.25:
        return 0.7
    if diff <= 0.5:
        return 0.3
    return 0.0


# ── Keyword density (3.5) ────────────────────────────────────────────────────


def _min_mentions(importance: float) -> int:
    for threshold, count in MIN_MENTIONS:
        if importance >= threshold:
            return count
    return 0


def _keyword_density_score(
    jd_skills: list[SkillEntry],
    resume_text: str | None,
) -> float:
    if not jd_skills or not resume_text:
        return 0.5

    resume_kw = _keyword_counts(resume_text)

    scores: list[float] = []
    for skill in jd_skills:
        target = _min_mentions(skill.importance)
        if target == 0:
            scores.append(1.0)
            continue
        actual = resume_kw.get(skill.name.lower(), 0)
        scores.append(min(actual / target, 1.0))

    return sum(scores) / len(scores) if scores else 0.5


# ── Education match (3.6) ────────────────────────────────────────────────────


def _education_match(
    resume_has_degree: bool,
    jd_requires_degree: bool | None,
) -> float:
    if jd_requires_degree is None or not jd_requires_degree:
        return 1.0
    if resume_has_degree:
        return 1.0
    return 0.3


# ── Missing critical skills penalty (3.7) ─────────────────────────────────────


def _missing_penalty(
    jd_skills: list[SkillEntry],
    missing_skills: list[str],
) -> float:
    if not jd_skills:
        return 0.0
    must_have = [s for s in jd_skills if s.importance > 0.7]
    if not must_have:
        return 0.0
    missing_critical = sum(1 for s in must_have if s.name in missing_skills)
    return min(missing_critical / len(must_have), 1.0)


# ── ATS score (naive keyword overlap for frontend display) ───────────────────


def compute_ats_score(resume_text: str | None, jd_text: str) -> float:
    if not resume_text or not jd_text:
        return 50.0
    jd_tokens = set(_tokenize(jd_text))
    resume_tokens = set(_tokenize(resume_text))
    if not jd_tokens:
        return 50.0
    matched = jd_tokens & resume_tokens
    return round((len(matched) / len(jd_tokens)) * 100)


# ── Confidence label ─────────────────────────────────────────────────────────


def _confidence_label(score: float) -> str:
    for threshold, label in CONFIDENCE_LABELS:
        if score >= threshold:
            return label
    return "Poor"


# ── Main matching function ───────────────────────────────────────────────────


def match_resume_to_job(
    *,
    # Resume data
    resume_skills: list[str],
    resume_text: str | None,
    resume_role_profile: str | None = None,
    resume_seniority: str | None = None,
    resume_years: float | None = None,
    resume_has_degree: bool = False,
    # JD data
    jd_skills: list[SkillEntry],
    jd_text: str = "",
    jd_role_profile: str | None = None,
    jd_seniority: str | None = None,
    jd_min_years: float | None = None,
    jd_requires_degree: bool | None = None,
    # Override weights
    weights: dict[str, float] | None = None,
) -> MatchResult:
    w = {**DEFAULT_WEIGHTS, **(weights or {})}

    skill_overlap, matched_skills, missing_skills = _skill_overlap_score(
        jd_skills, resume_skills,
    )

    experience_alignment = _experience_alignment(resume_years, jd_min_years)
    role_alignment_val = _role_alignment(resume_role_profile, jd_role_profile)
    seniority_alignment_val = _seniority_alignment(resume_seniority, jd_seniority)
    kw_density = _keyword_density_score(jd_skills, resume_text)
    edu_match = _education_match(resume_has_degree, jd_requires_degree)
    penalty = _missing_penalty(jd_skills, missing_skills)
    ats_score = compute_ats_score(resume_text, jd_text)

    raw_score = (
        skill_overlap * w["skill_overlap"]
        + experience_alignment * w["experience_alignment"]
        + role_alignment_val * w["role_alignment"]
        + seniority_alignment_val * w["seniority_alignment"]
        + kw_density * w["keyword_density"]
        + edu_match * w["education_match"]
        - penalty * w["missing_penalty"]
    )
    score = max(0.0, min(raw_score, 1.0))

    label = _confidence_label(score)

    return MatchResult(
        score=score,
        matched_skills=matched_skills,
        missing_skills=missing_skills,
        ats_score=ats_score,
        skill_overlap=skill_overlap,
        experience_alignment=experience_alignment,
        role_alignment=role_alignment_val,
        seniority_alignment=seniority_alignment_val,
        keyword_density=kw_density,
        education_match=edu_match,
        missing_penalty=penalty,
        confidence_label=label,
    )


# ── Multi-resume comparison (4) ──────────────────────────────────────────────


@dataclass
class ScoredResume:
    resume_id: str
    resume_name: str
    result: MatchResult


def rank_resumes(
    resumes: list[ScoredResume],
) -> list[ScoredResume]:
    return sorted(resumes, key=lambda r: r.result.score, reverse=True)
