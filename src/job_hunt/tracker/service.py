"""All changes to a tracked job go through :func:`tracked_change`.

That keeps history, resume counters and reminders consistent no matter which
endpoint made the change.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session
from sqlalchemy.sql.elements import ColumnElement

from job_hunt.clock import utcnow
from job_hunt.models import Resume, TrackerEvent, TrackerState
from job_hunt.tracker import reminders
from job_hunt.tracker.stages import APPLIED_OR_LATER, INTERVIEWING, UNTRACKED


def get_or_create_state(db: Session, job_id: int, stage: str = UNTRACKED) -> TrackerState:
    state = db.scalar(select(TrackerState).where(TrackerState.job_id == job_id))
    if state is None:
        state = TrackerState(
            job_id=job_id, stage=stage, hidden=False, position=1, updated_at=utcnow()
        )
        db.add(state)
        db.flush()
    return state


def record_event(
    db: Session,
    job_id: int,
    kind: str,
    now: datetime,
    from_stage: str | None = None,
    to_stage: str | None = None,
) -> None:
    db.add(
        TrackerEvent(
            job_id=job_id, kind=kind, from_stage=from_stage, to_stage=to_stage, happened_at=now
        )
    )


@contextmanager
def tracked_change(
    db: Session, state: TrackerState, now: datetime | None = None, *, is_new: bool = False
) -> Iterator[TrackerState]:
    """Edit ``state`` inside the block; side effects follow when it ends."""
    now = now or utcnow()
    old_stage = UNTRACKED if is_new else state.stage
    old_hidden = False if is_new else state.hidden
    old_snooze = None if is_new else state.snoozed_until
    old_resume = None if is_new else state.resume_id

    yield state

    state.updated_at = now
    if state.stage != old_stage:
        record_event(db, state.job_id, "stage", now, old_stage, state.stage)
    if state.hidden != old_hidden:
        record_event(db, state.job_id, "skipped" if state.hidden else "unskipped", now)
    if state.snoozed_until != old_snooze:
        record_event(db, state.job_id, "snoozed" if state.snoozed_until else "unsnoozed", now)
    db.flush()

    for resume_id in {old_resume, state.resume_id} - {None}:
        _recount_resume(db, resume_id)
    reminders.reconcile(db, state, now)
    db.flush()


def _recount_resume(db: Session, resume_id: str | None) -> None:
    """Derive a resume's counters from its jobs, so repeats cannot inflate them."""
    resume = db.get(Resume, resume_id)
    if resume is None:
        return

    def count(*conditions: ColumnElement[bool]) -> int:
        stmt = select(func.count()).select_from(TrackerState)
        return db.scalar(stmt.where(TrackerState.resume_id == resume_id, *conditions)) or 0

    reached_interview = select(TrackerEvent.job_id).where(TrackerEvent.to_stage.in_(INTERVIEWING))
    reached_offer = select(TrackerEvent.job_id).where(TrackerEvent.to_stage == "Offer")
    resume.applications_count = count(TrackerState.stage.in_(APPLIED_OR_LATER))
    resume.interviews_count = count(
        TrackerState.stage.in_(INTERVIEWING) | TrackerState.job_id.in_(reached_interview)
    )
    resume.offers_count = count(
        (TrackerState.stage == "Offer") | TrackerState.job_id.in_(reached_offer)
    )
