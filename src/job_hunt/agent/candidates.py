"""Candidate collection — follow-ups + outreach with resolved HR emails."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from sqlalchemy import select

from job_hunt.db import session_scope
from job_hunt.followup import EligibleFollowUp, get_eligible
from job_hunt.models import Job
from job_hunt.tracker.recipients import resolve_recruiter_email

Intent = Literal["followup", "outreach", "both"]

OUTREACH_STATUSES = ("new", "interested")


@dataclass
class Candidate:
    intent: Literal["followup", "outreach"]
    job_id: int
    application_id: int | None
    company: str
    title: str
    applied_at: datetime | None
    priority: int | None
    reason: str
    contact_name: str | None
    email: str | None


def collect_candidates(
    intent: Intent = "both",
    priority: int | None = None,
    limit: int = 5,
) -> list[Candidate]:
    """Collect follow-up and/or outreach candidates, ranked by priority/match."""
    candidates: list[Candidate] = []

    if intent in ("both", "followup"):
        candidates.extend(_followup_candidates(priority=priority, limit=limit))

    if intent in ("both", "outreach"):
        candidates.extend(_outreach_candidates(limit=limit))

    return candidates


def _followup_candidates(priority: int | None, limit: int) -> list[Candidate]:
    eligible: list[EligibleFollowUp] = get_eligible(priority=priority, limit=limit)
    out: list[Candidate] = []
    with session_scope() as s:
        for e in eligible:
            if e.priority == 4:
                continue  # ghosting is not an email action
            email, name = resolve_recruiter_email(s, e.job_id, e.company)
            out.append(
                Candidate(
                    intent="followup",
                    job_id=e.job_id,
                    application_id=e.application_id,
                    company=e.company,
                    title=e.title,
                    applied_at=e.applied_at,
                    priority=e.priority,
                    reason=e.reason,
                    contact_name=name,
                    email=email,
                )
            )
    return out


def _outreach_candidates(limit: int) -> list[Candidate]:
    out: list[Candidate] = []
    with session_scope() as s:
        stmt = (
            select(Job)
            .where(
                Job.hidden.is_(False),
                Job.status.in_(OUTREACH_STATUSES),
                ~Job.applications.any(),
            )
            .order_by(Job.match_score.desc().nullslast(), Job.scraped_at.desc())
            .limit(limit)
        )
        for job in s.execute(stmt).scalars().all():
            email, name = resolve_recruiter_email(s, job.id, job.company)
            out.append(
                Candidate(
                    intent="outreach",
                    job_id=job.id,
                    application_id=None,
                    company=job.company,
                    title=job.title,
                    applied_at=None,
                    priority=None,
                    reason="Cold outreach — no application yet",
                    contact_name=name,
                    email=email,
                )
            )
    return out
