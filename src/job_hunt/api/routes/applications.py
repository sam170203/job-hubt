"""Tracker state (application state) endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from job_hunt.api.deps import get_db
from job_hunt.api.ids import parse_job_id, require_job
from job_hunt.api.schemas import (
    ActivityResponse,
    ApplicationStateResponse,
    PatchApplicationRequest,
    SnoozeRequest,
    UpsertApplicationRequest,
)
from job_hunt.clock import iso_z, utcnow
from job_hunt.models import Resume, TrackerEvent, TrackerState
from job_hunt.tracker.service import get_or_create_state, tracked_change
from job_hunt.tracker.stages import UNTRACKED

router = APIRouter()


def to_state_response(ts: TrackerState) -> ApplicationStateResponse:
    return ApplicationStateResponse(
        jobId=f"db:{ts.job_id}",
        stage=None if ts.stage == UNTRACKED else ts.stage,
        savedAt=iso_z(ts.saved_at),
        appliedAt=iso_z(ts.applied_at),
        resumeVersion=ts.resume_version,
        resumeId=ts.resume_id,
        hidden=ts.hidden,
        position=ts.position,
        outcomeData=ts.outcome_data,
        snoozedUntil=iso_z(ts.snoozed_until),
    )


def _require_resume(db: Session, resume_id: str | None) -> None:
    if resume_id is not None and db.get(Resume, resume_id) is None:
        raise HTTPException(status_code=422, detail="Unknown resume")


@router.get("/api/applications", response_model=list[ApplicationStateResponse])
def list_applications(db: Session = Depends(get_db)) -> list[ApplicationStateResponse]:
    return [to_state_response(r) for r in db.scalars(select(TrackerState))]


def _stage_or_none(stage: str | None) -> str | None:
    return None if stage == UNTRACKED else stage


@router.get("/api/activity")
def list_activity(
    limit: int = Query(20, ge=1, le=200), db: Session = Depends(get_db)
) -> list[ActivityResponse]:
    """What the user did, newest first."""
    stmt = (
        select(TrackerEvent)
        .order_by(TrackerEvent.happened_at.desc(), TrackerEvent.id.desc())
        .limit(limit)
    )
    return [
        ActivityResponse(
            id=e.id,
            ts=iso_z(e.happened_at) or "",
            kind=e.kind,
            jobId=f"db:{e.job_id}",
            company=e.job.company,
            title=e.job.title,
            fromStage=_stage_or_none(e.from_stage),
            toStage=_stage_or_none(e.to_stage),
        )
        for e in db.scalars(stmt)
    ]


@router.post("/api/applications", response_model=ApplicationStateResponse)
def upsert_application(
    body: UpsertApplicationRequest,
    db: Session = Depends(get_db),
) -> ApplicationStateResponse:
    job = require_job(db, body.jobId)
    _require_resume(db, body.resumeId)
    state = get_or_create_state(db, job.id)
    with tracked_change(db, state):
        state.stage = body.stage or UNTRACKED
        state.saved_at = body.savedAt
        state.applied_at = body.appliedAt
        state.resume_version = body.resumeVersion
        if body.resumeId is not None:
            state.resume_id = body.resumeId
        state.hidden = body.hidden
        state.position = body.position
        if body.outcomeData is not None:
            state.outcome_data = body.outcomeData
    return to_state_response(state)


_PATCH_COLUMNS = {
    "savedAt": "saved_at",
    "appliedAt": "applied_at",
    "resumeVersion": "resume_version",
    "resumeId": "resume_id",
    "outcomeData": "outcome_data",
}


@router.patch("/api/applications/{job_id}", response_model=ApplicationStateResponse)
def patch_application(
    job_id: str,
    body: PatchApplicationRequest,
    db: Session = Depends(get_db),
) -> ApplicationStateResponse:
    state = db.scalar(select(TrackerState).where(TrackerState.job_id == parse_job_id(job_id)))
    if state is None:
        raise HTTPException(status_code=404, detail="Tracker state not found")
    _require_resume(db, body.resumeId)

    sent = body.model_fields_set
    with tracked_change(db, state):
        if "stage" in sent:
            state.stage = body.stage or UNTRACKED
        for field, column in _PATCH_COLUMNS.items():
            if field in sent:
                setattr(state, column, getattr(body, field))
        if body.hidden is not None:
            state.hidden = body.hidden
        if body.position is not None:
            state.position = body.position
    return to_state_response(state)


@router.post("/api/applications/{job_id}/snooze", response_model=ApplicationStateResponse)
def snooze_application(
    job_id: str,
    body: SnoozeRequest,
    db: Session = Depends(get_db),
) -> ApplicationStateResponse:
    """Hide a job from the Today queue until a time. ``until: null`` ends the snooze."""
    now = utcnow()
    if body.until is not None and body.until <= now:
        raise HTTPException(status_code=422, detail="Choose a time in the future")
    state = get_or_create_state(db, require_job(db, job_id).id)
    with tracked_change(db, state, now):
        state.snoozed_until = body.until
    return to_state_response(state)
