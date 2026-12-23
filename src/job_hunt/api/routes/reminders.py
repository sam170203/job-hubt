"""Reminder endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from job_hunt.api.deps import get_db
from job_hunt.api.ids import require_job
from job_hunt.api.schemas import (
    CreateReminderRequest,
    ReminderActionRequest,
    ReminderResponse,
)
from job_hunt.clock import iso_z, utcnow
from job_hunt.models import Reminder
from job_hunt.tracker import reminders

router = APIRouter(prefix="/api/reminders", tags=["reminders"])


def _to_response(r: Reminder) -> ReminderResponse:
    return ReminderResponse(
        id=r.id,
        jobId=f"db:{r.job_id}",
        company=r.job.company,
        title=r.job.title,
        kind=r.kind,
        note=r.note,
        dueAt=iso_z(r.due_at) or "",
        snoozedUntil=iso_z(r.snoozed_until),
        status=r.status,
    )


@router.get("")
def list_reminders(
    due: bool = Query(True, description="Only reminders that are due now"),
    db: Session = Depends(get_db),
) -> list[ReminderResponse]:
    return [_to_response(r) for r in reminders.list_open(db, utcnow(), due_only=due)]


@router.post("", status_code=201)
def create_reminder(body: CreateReminderRequest, db: Session = Depends(get_db)) -> ReminderResponse:
    job = require_job(db, body.jobId)
    row = Reminder(
        job_id=job.id,
        kind=reminders.CUSTOM,
        note=body.note.strip(),
        due_at=body.dueAt,
        status=reminders.OPEN,
        created_at=utcnow(),
    )
    db.add(row)
    db.flush()
    return _to_response(row)


@router.post("/{reminder_id}/action")
def act_on_reminder(
    reminder_id: int, body: ReminderActionRequest, db: Session = Depends(get_db)
) -> ReminderResponse:
    row = db.get(Reminder, reminder_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Reminder not found")
    if row.status != reminders.OPEN:
        raise HTTPException(status_code=409, detail="This reminder is already closed")
    now = utcnow()
    if body.action == "snooze":
        if body.until is None or body.until <= now:
            raise HTTPException(status_code=422, detail="Choose a time in the future")
        row.snoozed_until = body.until
        db.flush()
    else:
        status = reminders.DONE if body.action == "done" else reminders.DISMISSED
        reminders.resolve(db, row, status, now)
    return _to_response(row)
