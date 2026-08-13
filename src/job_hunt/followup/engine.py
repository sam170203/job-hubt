"""Follow-up engine — query eligible applications, send or dry-run.

Priority tiers (from design doc):
  1. Day 7-10, no reply, no follow-up sent — highest value (35-45% reply)
  2. Follow-up #1 sent >5d ago, no reply — second follow-up (15-20% reply)
  3. Interview stage, no date set >5d — scheduling nudge (50-60% close)
  4. Stale >21d, no reply — mark as ghosted (pipeline cleanup)
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Literal

from sqlalchemy import select

from job_hunt.db import session_scope
from job_hunt.followup.templates import followup_one, followup_two
from job_hunt.models import Application, Job, RejectionDetail

log = logging.getLogger(__name__)

FollowUpPriority = Literal[1, 2, 3, 4]


@dataclass
class EligibleFollowUp:
    application_id: int
    job_id: int
    company: str
    title: str
    applied_at: datetime | None
    followup_sent_at: datetime | None
    days_since_apply: int
    days_since_followup: int | None
    match_score: float | None
    priority: FollowUpPriority
    reason: str


def get_eligible(
    priority: FollowUpPriority | None = None,
    limit: int = 10,
) -> list[EligibleFollowUp]:
    """Query applications eligible for follow-up, ranked by priority then match score.

    Args:
        priority: If set, only return this priority tier.
        limit: Max results per priority tier (applied per-tier when no priority specified).

    Returns:
        List of EligibleFollowUp sorted by priority (1 first) then match score descending.
    """
    now = datetime.utcnow()
    results: list[EligibleFollowUp] = []

    with session_scope() as s:
        if priority is None or priority == 1:
            p1 = _query_priority_1(s, now, limit)
            results.extend(p1)

        if priority is None or priority == 2:
            p2 = _query_priority_2(s, now, limit)
            results.extend(p2)

        if priority is None or priority == 3:
            p3 = _query_priority_3(s, now, limit)
            results.extend(p3)

        if priority is None or priority == 4:
            p4 = _query_priority_4(s, now, limit)
            results.extend(p4)

    results.sort(key=lambda r: (r.priority, -(r.match_score or 0)))
    return results


def _query_priority_1(session, now: datetime, limit: int) -> list[EligibleFollowUp]:
    """Day 7-10, no reply, no follow-up sent."""
    cutoff_start = now - timedelta(days=10)
    cutoff_end = now - timedelta(days=7)
    stmt = (
        select(
            Application.id,
            Application.job_id,
            Job.company,
            Job.title,
            Application.applied_at,
            Application.followup_sent_at,
            Job.match_score,
        )
        .join(Job, Application.job_id == Job.id)
        .where(
            Job.status == "applied",
            Application.days_to_reply.is_(None),
            Application.applied_at.between(cutoff_start, cutoff_end),
            Application.followup_sent_at.is_(None),
        )
        .order_by(Job.match_score.desc().nullslast())
        .limit(limit)
    )
    return [
        _build_eligible(row, priority=1, reason="Day 7-10 — follow-up #1 due")
        for row in session.execute(stmt).all()
    ]


def _query_priority_2(session, now: datetime, limit: int) -> list[EligibleFollowUp]:
    """Follow-up #1 sent >5d ago, no reply yet."""
    cutoff_lo = now - timedelta(days=14)  # oldest acceptable followup (sent at most 14d ago)
    cutoff_hi = now - timedelta(days=6)   # most recent acceptable (sent at least 6d ago)
    stmt = (
        select(
            Application.id,
            Application.job_id,
            Job.company,
            Job.title,
            Application.applied_at,
            Application.followup_sent_at,
            Job.match_score,
        )
        .join(Job, Application.job_id == Job.id)
        .where(
            Job.status == "applied",
            Application.days_to_reply.is_(None),
            Application.followup_sent_at.between(cutoff_lo, cutoff_hi),
        )
        .order_by(Application.followup_sent_at.asc().nullslast())
        .limit(limit)
    )
    return [
        _build_eligible(row, priority=2, reason="Follow-up #1 sent >5d ago — follow-up #2 due")
        for row in session.execute(stmt).all()
    ]


def _query_priority_3(session, now: datetime, limit: int) -> list[EligibleFollowUp]:
    """Interview stage, no date set >5d — scheduling nudge."""
    from sqlalchemy import exists, not_

    from job_hunt.models import InterviewRound

    has_scheduled = (
        select(InterviewRound.id)
        .where(
            InterviewRound.application_id == Application.id,
            InterviewRound.scheduled_at.isnot(None),
        )
        .correlate(Application)
    )
    now - timedelta(days=5)
    stmt = (
        select(
            Application.id,
            Application.job_id,
            Job.company,
            Job.title,
            Application.applied_at,
            Application.followup_sent_at,
            Job.match_score,
        )
        .join(Job, Application.job_id == Job.id)
        .where(
            Job.status == "interviewing",
            not_(exists(has_scheduled)),
        )
        .order_by(Job.match_score.desc().nullslast())
        .limit(limit)
    )
    return [
        _build_eligible(row, priority=3, reason="Interview stage — no date set >5d")
        for row in session.execute(stmt).all()
    ]


def _query_priority_4(session, now: datetime, limit: int) -> list[EligibleFollowUp]:
    """Stale >21d, no reply, no follow-up or follow-up sent >7d ago."""
    cutoff = now - timedelta(days=21)
    stmt = (
        select(
            Application.id,
            Application.job_id,
            Job.company,
            Job.title,
            Application.applied_at,
            Application.followup_sent_at,
            Job.match_score,
        )
        .join(Job, Application.job_id == Job.id)
        .where(
            Job.status == "applied",
            Application.days_to_reply.is_(None),
            Application.applied_at <= cutoff,
        )
        .order_by(Application.applied_at.asc().nullslast())
        .limit(limit)
    )
    return [
        _build_eligible(row, priority=4, reason=">21d stale — mark as ghosted")
        for row in session.execute(stmt).all()
    ]


def _build_eligible(row, priority: FollowUpPriority, reason: str) -> EligibleFollowUp:
    now = datetime.utcnow()
    applied_at = row.applied_at
    followup_sent_at = row.followup_sent_at
    days_since_apply = (now - applied_at).days if applied_at else 0
    days_since_followup = (now - followup_sent_at).days if followup_sent_at else None

    return EligibleFollowUp(
        application_id=row.id,
        job_id=row.job_id,
        company=row.company,
        title=row.title,
        applied_at=applied_at,
        followup_sent_at=followup_sent_at,
        days_since_apply=days_since_apply,
        days_since_followup=days_since_followup,
        match_score=row.match_score,
        priority=priority,
        reason=reason,
    )


# ── Sending ────────────────────────────────────────────────────────────────


def send_follow_up(
    eligible: EligibleFollowUp,
    contact_email: str | None = None,
    dry_run: bool = False,
) -> bool:
    """Send or simulate a follow-up for an eligible application.

    Args:
        eligible: The eligible follow-up to send.
        contact_email: If set, sends the email. If None, creates a draft.
        dry_run: If True, just logs what would be done.

    Returns:
        True if the action succeeded or was simulated.
    """
    applied_str = eligible.applied_at.strftime("%B %d") if eligible.applied_at else "recently"

    if eligible.priority == 1:
        subject, body = followup_one(eligible.company, eligible.title, applied_str)
    elif eligible.priority == 2:
        subject, body = followup_two(eligible.company, eligible.title)
    else:
        log.warning("Priority %s not supported for sending (no template)", eligible.priority)
        return False

    if dry_run:
        log.info(
            "DRY-RUN: would send follow-up #%s to %s for %s — %s",
            eligible.priority,
            contact_email or "<no-email>",
            eligible.company,
            subject,
        )
        return True

    if contact_email:
        from job_hunt.followup.gmail_send import send_email

        ok = send_email(to=contact_email, subject=subject, body=body)
        if ok:
            _record_sent(eligible.application_id)
        return ok
    else:
        from job_hunt.followup.gmail_send import create_draft

        draft_id = create_draft(
            to="recruiter@example.com",  # placeholder — user edits before sending
            subject=subject,
            body=body,
        )
        if draft_id:
            _record_sent(eligible.application_id)
            return True
        return False


def _record_sent(application_id: int) -> None:
    """Update the application's followup_sent_at timestamp."""
    with session_scope() as s:
        app = s.get(Application, application_id)
        if app is not None:
            app.followup_sent_at = datetime.utcnow()


def mark_ghosted(eligible: EligibleFollowUp, dry_run: bool = False) -> bool:
    """Mark an application as ghosted (moves to rejected status).

    Returns True if the application was marked as ghosted.
    """
    with session_scope() as s:
        app = s.get(Application, eligible.application_id)
        if app is None:
            log.warning("Application %d not found", eligible.application_id)
            return False

        job = s.get(Job, eligible.job_id)
        if job is None:
            log.warning("Job %d not found", eligible.job_id)
            return False

        if dry_run:
            log.info(
                "DRY-RUN: would mark %s — %s as ghosted",
                eligible.company,
                eligible.title,
            )
            return True

        job.status = "rejected"
        rejection = RejectionDetail(
            application_id=eligible.application_id,
            stage="applied",
            ghosted=True,
            reason_category="ghosted",
            reason_raw="No response after 21+ days — marked as ghosted by follow-up engine.",
            created_at=datetime.utcnow(),
        )
        s.add(rejection)
        log.info("Marked %s — %s as ghosted", eligible.company, eligible.title)
        return True


# ─── Summary ────────────────────────────────────────────────────────────────


def dry_run_summary(
    priority: FollowUpPriority | None = None,
    limit: int = 10,
) -> dict:
    """Produce a human-readable summary of eligible follow-ups."""
    eligible = get_eligible(priority=priority, limit=limit)
    counts: dict[int, int] = {1: 0, 2: 0, 3: 0, 4: 0}

    for e in eligible:
        counts[e.priority] = counts.get(e.priority, 0) + 1

    summary = f"\n{'='*60}\n"
    summary += f"  FOLLOW-UP ENGINE — {datetime.utcnow().strftime('%a %b %d, %Y')}\n"
    summary += f"{'='*60}\n"
    summary += f"  P1 (day 7-10, fu #1):   {counts[1]} eligible\n"
    summary += f"  P2 (fu #1 sent >5d):    {counts[2]} eligible\n"
    summary += f"  P3 (interview, no date):{counts[3]} eligible\n"
    summary += f"  P4 (>21d stale):        {counts[4]} eligible\n"
    summary += "  ───────────────────────────────────────────\n"
    summary += f"  TOTAL: {len(eligible)} actions\n"
    summary += f"{'='*60}\n\n"

    if not eligible:
        summary += "  No actions. Pipeline is clean.\n"
        return {"text": summary, "counts": counts, "eligible": []}

    for e in eligible:
        summary += f"  [{e.priority}] {e.company:25s} {e.title:35s} "
        summary += f"match={e.match_score:.0%} " if e.match_score else "match=--- "
        summary += f"applied={e.days_since_apply}d"
        if e.followup_sent_at:
            summary += (
                f" fu_sent={e.days_since_followup}d ago"
                if e.days_since_followup else " fu_sent=today"
            )
        summary += f"\n  {'':8s}{e.reason}\n"

    return {"text": summary, "counts": counts, "eligible": eligible}
