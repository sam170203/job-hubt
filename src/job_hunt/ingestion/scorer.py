from __future__ import annotations

import math
from datetime import UTC, datetime

from job_hunt.ingestion.records import JobRecord


def compute_priority_score(
    record: JobRecord,
    user_skills: set[str] | None = None,
    prefer_remote: bool = True,
) -> int:
    if user_skills is None:
        user_skills = {"python", "typescript", "react", "kubernetes", "aws",
                       "rust", "go", "postgres", "docker"}

    days_since = _days_since(record.posted_at)

    freshness = _freshness_score(days_since)
    skills_match = _skills_match_score(record.skills, user_skills)
    company_score = 0.5
    location_pref = _location_score(record.remote, prefer_remote)

    weighted = freshness * 0.3 + skills_match * 0.4 + company_score * 0.2 + location_pref * 0.1
    return min(100, max(0, round(weighted * 100)))


def _days_since(posted_at: datetime | None) -> float:
    if posted_at is None:
        return 0.0
    delta = datetime.now(UTC) - posted_at
    return max(0.0, delta.total_seconds() / 86400.0)


def _freshness_score(days: float) -> float:
    if days <= 2:
        return 1.0 - (days * 0.05)
    if days <= 7:
        return 0.90 * math.exp(-0.15 * (days - 2))
    if days <= 14:
        return 0.43 * math.exp(-0.20 * (days - 7))
    return max(0.02, 0.13 * math.exp(-0.30 * (days - 14)))


def _skills_match_score(jd_skills: list[str], user_skills: set[str]) -> float:
    if not jd_skills:
        return 0.0
    overlap = sum(1 for s in jd_skills if s.lower() in user_skills)
    return overlap / len(jd_skills)


def _location_score(remote: int, prefer_remote: bool) -> float:
    if remote == 2 and prefer_remote:
        return 1.0
    if remote == 1:
        return 0.6
    if remote == 0:
        return 0.3
    return 0.5
