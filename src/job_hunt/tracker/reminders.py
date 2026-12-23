"""Reminders derived from a job's tracker state.

``reconcile`` compares the reminders a job *should* have with the ones it has.
Running it again changes nothing. A reminder the user finished or dismissed is
never recreated, because its key names the real-world occasion (for example,
"follow-up 1 for the application sent at T").
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from job_hunt.clock import parse_utc
from job_hunt.models import InterviewRound, Offer, Reminder, TrackerState
from job_hunt.tracker.stages import IN_PROCESS

log = logging.getLogger(__name__)

STALE_SAVE_AFTER = timedelta(days=5)
FOLLOW_UP_1_AFTER = timedelta(days=7)
FOLLOW_UP_2_AFTER = timedelta(days=6)
NO_REPLY_AFTER = timedelta(days=21)
PREP_BEFORE = timedelta(days=1)
OFFER_BEFORE = timedelta(days=2)

OPEN, DONE, DISMISSED, CLOSED = "open", "done", "dismissed", "closed"
CUSTOM = "custom"


@dataclass(frozen=True)
class Wanted:
    kind: str
    key: str
    due_at: datetime
    note: str
    expires_at: datetime | None = None


def _outcome(state: TrackerState) -> dict:
    """The website stores rounds and offer details as one JSON document."""
    if not state.outcome_data:
        return {}
    try:
        data = json.loads(state.outcome_data)
    except ValueError:
        log.warning("Unreadable outcome_data for job_id=%s", state.job_id)
        return {}
    return data if isinstance(data, dict) else {}


def _parse(value: object) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        return parse_utc(value)
    except ValueError:
        return None


def _interview_times(db: Session, state: TrackerState) -> set[datetime]:
    times = set(
        db.scalars(
            select(InterviewRound.scheduled_at).where(
                InterviewRound.tracker_state_id == state.id,
                InterviewRound.scheduled_at.is_not(None),
            )
        )
    )
    rounds = _outcome(state).get("rounds")
    for item in rounds if isinstance(rounds, list) else []:
        if isinstance(item, dict) and item.get("outcome", "pending") == "pending":
            times.add(_parse(item.get("scheduledAt")))
    return {t for t in times if t is not None}


def _offer_deadlines(db: Session, state: TrackerState) -> set[datetime]:
    outcome = _outcome(state)
    if outcome.get("offerDecision"):
        return set()
    times = set(
        db.scalars(
            select(Offer.deadline).where(
                Offer.tracker_state_id == state.id,
                Offer.deadline.is_not(None),
                Offer.decision.is_(None),
            )
        )
    )
    times.add(_parse(outcome.get("offerDeadline")))
    return {t for t in times if t is not None}


def _applied(db: Session, state: TrackerState, applied_at: datetime) -> list[Wanted]:
    base = f"{state.job_id}:{applied_at.isoformat()}"
    no_reply_due = applied_at + NO_REPLY_AFTER

    first_key = f"follow_up_1:{base}"
    first = db.scalar(select(Reminder).where(Reminder.dedupe_key == first_key))
    second: Wanted | None = None
    if first is not None and first.status == DONE and first.resolved_at is not None:
        due = first.resolved_at + FOLLOW_UP_2_AFTER
        no_reply_due = max(no_reply_due, due + timedelta(days=7))
        second = Wanted(
            "follow_up_2",
            f"follow_up_2:{base}",
            due,
            "Still no reply. Send a second follow-up.",
            no_reply_due,
        )

    wanted = [
        Wanted(
            "follow_up_1",
            first_key,
            applied_at + FOLLOW_UP_1_AFTER,
            "A week since you applied. Send a follow-up.",
            no_reply_due,
        ),
        Wanted(
            "no_reply",
            f"no_reply:{base}",
            no_reply_due,
            "No reply for a long time. Consider closing this one.",
        ),
    ]
    return [*wanted, second] if second else wanted


def _wanted(db: Session, state: TrackerState) -> list[Wanted]:
    job = state.job_id
    if state.hidden:
        return []
    if state.stage == "Interested" and state.saved_at:
        return [
            Wanted(
                "stale_save",
                f"stale_save:{job}:{state.saved_at.isoformat()}",
                state.saved_at + STALE_SAVE_AFTER,
                "Saved but not applied yet. Apply or skip it.",
            )
        ]
    if state.stage == "Applied" and state.applied_at:
        return _applied(db, state, state.applied_at)
    if state.stage in IN_PROCESS:
        return [
            Wanted(
                "interview_prep",
                f"interview_prep:{job}:{at.isoformat()}",
                at - PREP_BEFORE,
                "Interview coming up. Prepare for it.",
                at,
            )
            for at in _interview_times(db, state)
        ]
    if state.stage == "Offer":
        return [
            Wanted(
                "offer_deadline",
                f"offer_deadline:{job}:{at.isoformat()}",
                at - OFFER_BEFORE,
                "Offer deadline is close. Decide or ask for more time.",
                at,
            )
            for at in _offer_deadlines(db, state)
        ]
    return []


def reconcile(db: Session, state: TrackerState, now: datetime) -> None:
    """Make the job's automatic reminders match its current state. Idempotent."""
    db.flush()
    wanted = {w.key: w for w in _wanted(db, state)}
    existing: dict[str, Reminder] = {
        r.dedupe_key or "": r
        for r in db.scalars(
            select(Reminder).where(Reminder.job_id == state.job_id, Reminder.kind != CUSTOM)
        )
    }
    for key, item in wanted.items():
        row = existing.get(key)
        if row is None:
            db.add(
                Reminder(
                    job_id=state.job_id,
                    kind=item.kind,
                    dedupe_key=key,
                    note=item.note,
                    due_at=item.due_at,
                    expires_at=item.expires_at,
                    status=OPEN,
                    created_at=now,
                )
            )
        elif row.status in (OPEN, CLOSED):
            row.status = OPEN
            row.resolved_at = None
            row.due_at = item.due_at
            row.expires_at = item.expires_at
    for key, row in existing.items():
        if key not in wanted and row.status == OPEN:
            row.status = CLOSED
            row.resolved_at = now


def reconcile_all(db: Session, now: datetime) -> int:
    """Backfill for jobs tracked before reminders existed. Returns jobs checked."""
    states = db.scalars(select(TrackerState)).all()
    for state in states:
        reconcile(db, state, now)
    return len(states)


def list_open(db: Session, now: datetime, *, due_only: bool, limit: int = 100) -> list[Reminder]:
    effective = func.coalesce(Reminder.snoozed_until, Reminder.due_at)
    stmt = select(Reminder).where(
        Reminder.status == OPEN,
        or_(Reminder.expires_at.is_(None), Reminder.expires_at > now),
    )
    if due_only:
        stmt = stmt.where(effective <= now)
    return list(db.scalars(stmt.order_by(effective, Reminder.id).limit(limit)))


def resolve(db: Session, reminder: Reminder, status: str, now: datetime) -> None:
    """Mark done or dismissed. Finishing follow-up 1 schedules follow-up 2."""
    reminder.status = status
    reminder.resolved_at = now
    db.flush()
    state = db.scalar(select(TrackerState).where(TrackerState.job_id == reminder.job_id))
    if state is not None:
        reconcile(db, state, now)
    db.flush()


def complete_kind(db: Session, job_id: int, kind: str, now: datetime) -> None:
    """Finish the open reminder of this kind, if any (a sent draft does this)."""
    row = db.scalar(
        select(Reminder).where(
            Reminder.job_id == job_id, Reminder.kind == kind, Reminder.status == OPEN
        )
    )
    if row is not None:
        resolve(db, row, DONE, now)
