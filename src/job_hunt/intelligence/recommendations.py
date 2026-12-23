"""Deterministic, explainable job recommendations.

Scores each job 0-100 from three named signals:
  - resume match (70%) from ``match_resume_to_job``
  - freshness (20%) from posted/scraped recency
  - tracker penalty (10%) when the job is hidden or already past the
    interested stage

Reasons are fixed, named signal strings - never generated prose - and no
model provider is ever called.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime
from types import SimpleNamespace
from typing import Literal

from job_hunt.intelligence.match_engine import match_resume_to_job
from job_hunt.models import Job, Resume, TrackerState
from job_hunt.tracker.stages import APPLIED_OR_LATER

Decision = Literal["apply", "consider", "skip"]

#: A job posted/scraped within this window is fully "fresh".
FRESH_WINDOW_DAYS = 14
#: Beyond this age the freshness signal is fully decayed.
FRESH_MAX_DAYS = 60

#: JD skills mentioned at least this many times are treated as critical.
CRITICAL_MENTIONS = 3

#: Tracker stages that mean the job is no longer worth acting on today.
INACTIVE_STAGES = APPLIED_OR_LATER | {"Interviewing"}  # legacy spelling

STRONG_MATCH = 0.80
GOOD_MATCH = 0.60


@dataclass
class Recommendation:
    score: int
    decision: Decision
    reasons: list[str]
    missing_skills: list[str]
    best_resume_id: str | None
    matched_skills: list[str] = field(default_factory=list)
    best_resume_name: str | None = None


def _freshness(job: Job, now: datetime) -> float:
    """Freshness 0-1 from the job's posting/scrape recency."""
    anchor = job.posted_at or job.scraped_at
    if anchor is None:
        return 0.5
    age_days = max(0.0, (now - anchor).total_seconds() / 86400.0)
    if age_days <= FRESH_WINDOW_DAYS:
        return 1.0
    if age_days >= FRESH_MAX_DAYS:
        return 0.0
    span = FRESH_MAX_DAYS - FRESH_WINDOW_DAYS
    return 1.0 - (age_days - FRESH_WINDOW_DAYS) / span


def _jd_skill_entries(job: Job) -> list[SimpleNamespace]:
    """JD skills with a deterministic importance derived from mention count."""
    text = (job.jd_text or "").lower()
    entries = []
    for name in job.tech_tags or []:
        mentions = text.count(name.lower())
        if mentions >= CRITICAL_MENTIONS:
            importance = 0.9
        elif mentions >= 2:
            importance = 0.7
        else:
            importance = 0.5
        entries.append(SimpleNamespace(name=name, importance=importance))
    return entries


def _critical_missing(entries, missing_skills: list[str]) -> list[str]:
    must_have = {e.name.lower() for e in entries if e.importance > 0.7}
    return [s for s in missing_skills if s.lower() in must_have]


def _penalized(job: Job, tracker_state: TrackerState | None) -> bool:
    if job.hidden:
        return True
    if tracker_state is None:
        return False
    return tracker_state.hidden or tracker_state.stage in INACTIVE_STAGES


def recommend_job(
    job: Job,
    resumes: Sequence[Resume],
    tracker_state: TrackerState | None,
    now: datetime,
) -> Recommendation:
    """Score one job and explain the apply/consider/skip decision."""
    entries = _jd_skill_entries(job)
    jd_text = job.jd_text or ""

    best = None
    best_result = None
    for resume in resumes:
        result = match_resume_to_job(
            resume_skills=resume.extracted_skills or [],
            resume_text=resume.extracted_text,
            resume_role_profile=resume.role_profile,
            jd_skills=entries,
            jd_text=jd_text,
            jd_role_profile=job.role_tag,
            jd_seniority=job.seniority_tag,
        )
        if best_result is None or result.score > best_result.score:
            best = resume
            best_result = result

    freshness = _freshness(job, now)

    if best is None:
        score = round(20 * freshness)
        return Recommendation(
            score=score,
            decision="consider",
            reasons=["no active resume"],
            missing_skills=[],
            best_resume_id=None,
        )

    reasons: list[str] = []
    missing = best_result.missing_skills
    matched = best_result.matched_skills

    if best_result.score >= STRONG_MATCH:
        reasons.append("strong resume match")
    elif best_result.score >= GOOD_MATCH:
        reasons.append("good resume match")
    else:
        reasons.append("weak resume match")

    if freshness >= 0.8:
        reasons.append("posted recently")
    elif freshness >= 0.5:
        reasons.append("moderately recent")
    else:
        reasons.append("posted long ago")

    if tracker_state is not None and tracker_state.stage in INACTIVE_STAGES:
        reasons.append(f"already {tracker_state.stage.lower()}")
    if job.hidden or (tracker_state is not None and tracker_state.hidden):
        reasons.append("hidden from tracker")

    critical = _critical_missing(entries, missing)
    for skill in critical:
        reasons.append(f"missing critical skill: {skill}")

    penalized = _penalized(job, tracker_state)
    score = round(70 * best_result.score) + round(20 * freshness)
    if penalized:
        score -= 10

    if penalized or score < 60:
        decision: Decision = "skip"
    elif critical:
        decision = "consider"
    elif score >= 80:
        decision = "apply"
    else:
        decision = "consider"

    return Recommendation(
        score=score,
        decision=decision,
        reasons=reasons,
        missing_skills=missing,
        best_resume_id=best.id,
        best_resume_name=best.name,
        matched_skills=matched,
    )
