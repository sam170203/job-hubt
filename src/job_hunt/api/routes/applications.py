"""Tracker state (application state) endpoints."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from job_hunt.api.deps import get_db
from job_hunt.api.schemas import (
    ApplicationStateResponse,
    PatchApplicationRequest,
    UpsertApplicationRequest,
)
from job_hunt.models import Resume, TrackerState

router = APIRouter()


def _parse_job_id(job_id_str: str) -> int:
    """Parse 'db:123' → 123. Raises ValueError if not in that format."""
    if not job_id_str.startswith("db:"):
        raise ValueError(f"Invalid job_id format: {job_id_str!r}")
    return int(job_id_str[3:])


def ensure_tracker_state(db: Session, job_id: int) -> TrackerState:
    """Return the canonical tracker state for a job, creating it if missing."""
    state = db.scalar(select(TrackerState).where(TrackerState.job_id == job_id))
    if state is None:
        state = TrackerState(job_id=job_id, stage="Interested", updated_at=datetime.utcnow())
        db.add(state)
        db.flush()
    return state


def _to_response(ts: TrackerState) -> ApplicationStateResponse:
    return ApplicationStateResponse(
        jobId=f"db:{ts.job_id}",
        stage=ts.stage,
        savedAt=ts.saved_at.isoformat() + "Z" if ts.saved_at else None,
        appliedAt=ts.applied_at.isoformat() + "Z" if ts.applied_at else None,
        resumeVersion=ts.resume_version,
        resumeId=ts.resume_id,
        hidden=ts.hidden,
        position=ts.position,
        outcomeData=ts.outcome_data,
    )


def _increment_resume_counter(db: Session, resume_id: str | None, field: str) -> None:
    if not resume_id:
        return
    resume = db.execute(select(Resume).where(Resume.id == resume_id)).scalar_one_or_none()
    if resume:
        setattr(resume, field, getattr(resume, field) + 1)


def _parse_dt(value: str | None) -> datetime | None:
    if value is None:
        return None
    # Strip trailing Z and parse as naive UTC datetime
    return datetime.fromisoformat(value.rstrip("Z"))


@router.get("/api/applications", response_model=list[ApplicationStateResponse])
def list_applications(db: Session = Depends(get_db)) -> list[ApplicationStateResponse]:
    rows = db.execute(select(TrackerState)).scalars().all()
    return [_to_response(r) for r in rows]


@router.post("/api/applications", response_model=ApplicationStateResponse)
def upsert_application(
    body: UpsertApplicationRequest,
    db: Session = Depends(get_db),
) -> ApplicationStateResponse:
    try:
        db_job_id = _parse_job_id(body.jobId)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    existing = db.execute(
        select(TrackerState).where(TrackerState.job_id == db_job_id)
    ).scalar_one_or_none()

    now = datetime.utcnow()
    if existing is not None:
        prev_stage = existing.stage
        prev_resume_id = existing.resume_id
        existing.stage = body.stage
        existing.saved_at = _parse_dt(body.savedAt)
        existing.applied_at = _parse_dt(body.appliedAt)
        existing.resume_version = body.resumeVersion
        if body.resumeId is not None:
            existing.resume_id = body.resumeId
        existing.hidden = body.hidden
        existing.position = body.position
        if body.outcomeData is not None:
            existing.outcome_data = body.outcomeData
        existing.updated_at = now
        # Increment applications_count when resume first linked at Applied stage
        if body.resumeId and not prev_resume_id and body.stage == "Applied":
            _increment_resume_counter(db, body.resumeId, "applications_count")
        db.flush()
        return _to_response(existing)
    else:
        ts = TrackerState(
            job_id=db_job_id,
            stage=body.stage,
            saved_at=_parse_dt(body.savedAt),
            applied_at=_parse_dt(body.appliedAt),
            resume_version=body.resumeVersion,
            resume_id=body.resumeId,
            hidden=body.hidden,
            position=body.position,
            outcome_data=body.outcomeData,
            updated_at=now,
        )
        db.add(ts)
        db.flush()
        if body.resumeId and body.stage == "Applied":
            _increment_resume_counter(db, body.resumeId, "applications_count")
        return _to_response(ts)


@router.patch("/api/applications/{job_id}", response_model=ApplicationStateResponse)
def patch_application(
    job_id: str,
    body: PatchApplicationRequest,
    db: Session = Depends(get_db),
) -> ApplicationStateResponse:
    try:
        db_job_id = _parse_job_id(job_id)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    ts = db.execute(
        select(TrackerState).where(TrackerState.job_id == db_job_id)
    ).scalar_one_or_none()

    if ts is None:
        raise HTTPException(status_code=404, detail="Tracker state not found")

    prev_stage = ts.stage
    if body.stage is not None:
        ts.stage = body.stage
    if body.savedAt is not None:
        ts.saved_at = _parse_dt(body.savedAt)
    if body.appliedAt is not None:
        ts.applied_at = _parse_dt(body.appliedAt)
    if body.resumeVersion is not None:
        ts.resume_version = body.resumeVersion
    if body.resumeId is not None:
        ts.resume_id = body.resumeId
    if body.hidden is not None:
        ts.hidden = body.hidden
    if body.position is not None:
        ts.position = body.position
    if body.outcomeData is not None:
        ts.outcome_data = body.outcomeData
    ts.updated_at = datetime.utcnow()

    # Increment counters on stage transitions
    if body.stage and body.stage != prev_stage and ts.resume_id:
        if body.stage == "Interview":
            _increment_resume_counter(db, ts.resume_id, "interviews_count")
        elif body.stage == "Offer":
            _increment_resume_counter(db, ts.resume_id, "offers_count")

    db.flush()
    return _to_response(ts)
