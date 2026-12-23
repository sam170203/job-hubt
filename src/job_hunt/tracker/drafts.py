"""Editable emails. Nothing leaves without an explicit send.

A draft moves ``draft -> sending -> sent``. If Gmail refuses, it becomes
``failed`` and can be retried. If the connection drops midway the result is
``unknown``: only the user can check their Sent folder, so we ask rather than
risk mailing a recruiter twice.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Any, Literal

from sqlalchemy import CursorResult, select, update
from sqlalchemy.orm import Session

from job_hunt.clock import utcnow
from job_hunt.followup import templates
from job_hunt.followup.gmail_send import (
    GmailError,
    GmailUncertain,
    is_valid_email,
)
from job_hunt.models import Draft, Job, TrackerState
from job_hunt.tracker import reminders
from job_hunt.tracker.recipients import resolve_recruiter_email
from job_hunt.tracker.service import record_event

log = logging.getLogger(__name__)

DraftKind = Literal["follow_up_1", "follow_up_2", "scheduling", "outreach"]
Deliver = Callable[[str, str, str], str]

EDITABLE = ("draft", "failed")
UNFINISHED = ("draft", "failed", "sending", "unknown")


#: A send older than this was interrupted (for example, by a restart).
SENDING_GRACE = timedelta(minutes=2)


class DraftConflict(Exception):
    """The draft is not in a state that allows this action."""


def _render(
    kind: DraftKind, job: Job, state: TrackerState | None, contact: str | None
) -> tuple[str, str]:
    if kind == "follow_up_1":
        applied = state.applied_at if state else None
        if applied is None:
            raise DraftConflict("Mark the job as applied before drafting a follow-up.")
        applied_on = f"{applied:%B} {applied.day}"
        return templates.followup_one(job.company, job.title, applied_on, contact)
    if kind == "follow_up_2":
        return templates.followup_two(job.company, job.title, contact)
    if kind == "scheduling":
        return templates.scheduling_nudge(job.company, job.title, contact)
    return templates.outreach_intro(job.company, job.title, contact)


def get_or_create(db: Session, job: Job, kind: DraftKind) -> tuple[Draft, bool]:
    """Return the unfinished draft of this kind, or write a new one."""
    existing = db.scalar(
        select(Draft)
        .where(Draft.job_id == job.id, Draft.kind == kind, Draft.status.in_(UNFINISHED))
        .order_by(Draft.id.desc())
    )
    if existing is not None:
        return existing, False
    state = db.scalar(select(TrackerState).where(TrackerState.job_id == job.id))
    email, name = resolve_recruiter_email(db, job.id, job.company)
    subject, body = _render(kind, job, state, name)
    now = utcnow()
    draft = Draft(
        job_id=job.id,
        kind=kind,
        recipient=email,
        subject=subject,
        body=body,
        status="draft",
        created_at=now,
        updated_at=now,
    )
    db.add(draft)
    db.flush()
    return draft, True


def edit(
    db: Session,
    draft: Draft,
    *,
    recipient: str | None = None,
    subject: str | None = None,
    body: str | None = None,
) -> None:
    if draft.status not in EDITABLE:
        raise DraftConflict("This email can no longer be edited.")
    if recipient is not None:
        draft.recipient = recipient.strip() or None
    if subject is not None:
        draft.subject = subject
    if body is not None:
        draft.body = body
    draft.updated_at = utcnow()
    db.flush()


def _finish_sent(db: Session, draft: Draft, now: datetime, message_id: str | None) -> None:
    draft.status = "sent"
    draft.error = None
    draft.sent_at = now
    draft.updated_at = now
    draft.gmail_message_id = message_id
    record_event(db, draft.job_id, "email_sent", now)
    reminders.complete_kind(db, draft.job_id, draft.kind, now)


def send(db: Session, draft: Draft, deliver: Deliver) -> None:
    """Send exactly once. Commits, because the claim must be visible to others."""
    if not draft.recipient or not is_valid_email(draft.recipient):
        raise ValueError("Add a valid recipient address first.")
    if not draft.subject.strip() or not draft.body.strip():
        raise ValueError("The email needs a subject and a body.")

    # Atomic claim: of two simultaneous clicks, one updates the row.
    claimed: CursorResult[Any] = db.execute(  # type: ignore[assignment]
        update(Draft)
        .where(Draft.id == draft.id, Draft.status.in_(EDITABLE))
        .values(status="sending", error=None, updated_at=utcnow())
        .execution_options(synchronize_session=False)
    )
    db.commit()
    db.refresh(draft)
    if claimed.rowcount != 1:
        raise DraftConflict("This email was already sent or is being sent.")

    try:
        message_id = deliver(draft.recipient, draft.subject, draft.body)
    except GmailUncertain as exc:
        draft.status, draft.error = "unknown", str(exc)
        db.commit()
        raise
    except GmailError as exc:
        draft.status, draft.error = "failed", str(exc)
        db.commit()
        raise
    except Exception:
        # Unforeseen: we cannot prove it was not sent.
        draft.status, draft.error = "unknown", "Unexpected error while sending."
        db.commit()
        raise
    _finish_sent(db, draft, utcnow(), message_id)
    db.commit()


def resolve(db: Session, draft: Draft, *, sent: bool) -> None:
    """The user tells us what happened: sent it by hand, or it never went out."""
    if draft.status == "sent":
        raise DraftConflict("This email is already marked as sent.")
    if draft.status == "sending" and utcnow() - draft.updated_at < SENDING_GRACE:
        raise DraftConflict("This email is still being sent. Wait a moment.")
    if sent:
        _finish_sent(db, draft, utcnow(), None)
    else:
        draft.status, draft.error, draft.updated_at = "draft", None, utcnow()
    db.flush()
