"""Feedback collection endpoints: outcome, rejection, interview rounds, offers.

Canonical endpoints are addressed by ``db:<job_id>`` and always target the
TrackerState record (see ``ensure_tracker_state``). Legacy endpoints that
target numeric ``Application`` ids are preserved under the ``/legacy/`` prefix.
"""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from job_hunt.api.deps import get_db
from job_hunt.api.routes.applications import ensure_tracker_state
from job_hunt.api.schemas import (
    InterviewRoundPatchRequest,
    InterviewRoundRequest,
    InterviewRoundResponse,
    OfferPatchRequest,
    OfferRequest,
    OfferResponse,
    OutcomeRequest,
    RejectionRequest,
    RejectionResponse,
)
from job_hunt.models import Application, InterviewRound, Job, Offer, RejectionDetail

router = APIRouter()


def _get_app(db: Session, application_id: int) -> Application:
    app = db.get(Application, application_id)
    if app is None:
        raise HTTPException(status_code=404, detail="Application not found")
    return app


def _get_job(db: Session, job_id: str) -> Job:
    try:
        db_job_id = int(job_id)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Invalid job id") from exc
    job = db.get(Job, db_job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


def _parse_dt(value: str | None) -> datetime | None:
    if value is None:
        return None
    return datetime.fromisoformat(value.rstrip("Z"))


def _rejection_response(detail: RejectionDetail) -> dict:
    return {
        "id": detail.id,
        "applicationId": detail.application_id,
        "trackerStateId": detail.tracker_state_id,
        "stage": detail.stage,
        "reasonCategory": detail.reason_category,
        "reasonRaw": detail.reason_raw,
        "feedbackText": detail.feedback_text,
        "ghosted": detail.ghosted,
        "createdAt": detail.created_at.isoformat() + "Z",
    }


def _interview_round_response(ir: InterviewRound) -> dict:
    return {
        "id": ir.id,
        "applicationId": ir.application_id,
        "trackerStateId": ir.tracker_state_id,
        "roundNumber": ir.round_number,
        "roundType": ir.round_type,
        "scheduledAt": ir.scheduled_at.isoformat() + "Z" if ir.scheduled_at else None,
        "durationMinutes": ir.duration_minutes,
        "interviewers": ir.interviewers,
        "topicsCovered": ir.topics_covered,
        "prepTimeMinutes": ir.prep_time_minutes,
        "selfRating": ir.self_rating,
        "outcome": ir.outcome,
        "notes": ir.notes,
        "createdAt": ir.created_at.isoformat() + "Z",
    }


def _offer_response(offer: Offer) -> dict:
    return {
        "id": offer.id,
        "applicationId": offer.application_id,
        "trackerStateId": offer.tracker_state_id,
        "salaryBase": offer.salary_base,
        "salaryBonus": offer.salary_bonus,
        "equityValue": offer.equity_value,
        "equityType": offer.equity_type,
        "signingBonus": offer.signing_bonus,
        "benefitsNotes": offer.benefits_notes,
        "deadline": offer.deadline.isoformat() + "Z" if offer.deadline else None,
        "decision": offer.decision,
        "decisionReason": offer.decision_reason,
        "counterAttempted": offer.counter_attempted,
        "counterResult": offer.counter_result,
        "createdAt": offer.created_at.isoformat() + "Z",
    }


# ── Canonical: addressed by db:<job_id>, owned by TrackerState ────────────


@router.post("/api/applications/db:{job_id}/outcome")
def set_outcome(
    job_id: str,
    body: OutcomeRequest,
    db: Session = Depends(get_db),
) -> dict:
    job = _get_job(db, job_id)
    ts = ensure_tracker_state(db, job.id)
    ts.stage = body.stage
    if body.savedAt is not None:
        ts.saved_at = _parse_dt(body.savedAt)
    if body.appliedAt is not None:
        ts.applied_at = _parse_dt(body.appliedAt)
    if body.resumeVersion is not None:
        ts.resume_version = body.resumeVersion
    if body.position is not None:
        ts.position = body.position
    ts.updated_at = datetime.utcnow()
    db.flush()
    return {
        "ok": True,
        "jobId": f"db:{job.id}",
        "trackerStateId": ts.id,
        "stage": ts.stage,
    }


@router.post("/api/applications/db:{job_id}/rejection", response_model=RejectionResponse)
def record_rejection(
    job_id: str,
    body: RejectionRequest,
    db: Session = Depends(get_db),
) -> dict:
    job = _get_job(db, job_id)
    ts = ensure_tracker_state(db, job.id)
    detail = RejectionDetail(
        tracker_state_id=ts.id,
        stage=body.stage,
        reason_category=body.reasonCategory,
        reason_raw=body.reasonRaw,
        feedback_text=body.feedbackText,
        ghosted=body.ghosted,
        created_at=datetime.utcnow(),
    )
    db.add(detail)
    ts.stage = body.stage
    ts.updated_at = datetime.utcnow()
    db.flush()
    return _rejection_response(detail)


@router.post(
    "/api/applications/db:{job_id}/interview-rounds",
    response_model=InterviewRoundResponse,
)
def add_interview_round(
    job_id: str,
    body: InterviewRoundRequest,
    db: Session = Depends(get_db),
) -> dict:
    job = _get_job(db, job_id)
    ts = ensure_tracker_state(db, job.id)
    ir = InterviewRound(
        tracker_state_id=ts.id,
        round_number=body.roundNumber,
        round_type=body.roundType,
        scheduled_at=_parse_dt(body.scheduledAt),
        duration_minutes=body.durationMinutes,
        interviewers=body.interviewers,
        topics_covered=body.topicsCovered,
        prep_time_minutes=body.prepTimeMinutes,
        self_rating=body.selfRating,
        outcome=body.outcome,
        notes=body.notes,
        created_at=datetime.utcnow(),
    )
    db.add(ir)
    db.flush()
    return _interview_round_response(ir)


@router.post("/api/applications/db:{job_id}/offer", response_model=OfferResponse)
def record_offer(
    job_id: str,
    body: OfferRequest,
    db: Session = Depends(get_db),
) -> dict:
    job = _get_job(db, job_id)
    ts = ensure_tracker_state(db, job.id)
    offer = Offer(
        tracker_state_id=ts.id,
        salary_base=body.salaryBase,
        salary_bonus=body.salaryBonus,
        equity_value=body.equityValue,
        equity_type=body.equityType,
        signing_bonus=body.signingBonus,
        benefits_notes=body.benefitsNotes,
        deadline=_parse_dt(body.deadline),
        decision=body.decision,
        decision_reason=body.decisionReason,
        counter_attempted=body.counterAttempted,
        counter_result=body.counterResult,
        created_at=datetime.utcnow(),
    )
    db.add(offer)
    db.flush()
    return _offer_response(offer)


# ── Record patches (by record id, no application context needed) ──────────


@router.patch("/api/interview-rounds/{round_id}/outcome", response_model=InterviewRoundResponse)
def patch_interview_round(
    round_id: int,
    body: InterviewRoundPatchRequest,
    db: Session = Depends(get_db),
) -> dict:
    ir = db.get(InterviewRound, round_id)
    if ir is None:
        raise HTTPException(status_code=404, detail="Interview round not found")
    if body.outcome is not None:
        ir.outcome = body.outcome
    if body.selfRating is not None:
        ir.self_rating = body.selfRating
    if body.notes is not None:
        ir.notes = body.notes
    db.flush()
    return _interview_round_response(ir)


@router.patch("/api/offers/{offer_id}/decision", response_model=OfferResponse)
def patch_offer_decision(
    offer_id: int,
    body: OfferPatchRequest,
    db: Session = Depends(get_db),
) -> dict:
    offer = db.get(Offer, offer_id)
    if offer is None:
        raise HTTPException(status_code=404, detail="Offer not found")
    if body.decision is not None:
        offer.decision = body.decision
    if body.decisionReason is not None:
        offer.decision_reason = body.decisionReason
    if body.counterAttempted is not None:
        offer.counter_attempted = body.counterAttempted
    if body.counterResult is not None:
        offer.counter_result = body.counterResult
    db.flush()
    return _offer_response(offer)


# ── Legacy: addressed by numeric Application.id, preserved for historical use ──


@router.post("/legacy/api/applications/{application_id}/outcome")
def legacy_set_outcome(
    application_id: int,
    body: OutcomeRequest,
    db: Session = Depends(get_db),
) -> dict:
    app = _get_app(db, application_id)
    app.stage = body.stage
    if body.savedAt is not None:
        app.saved_at = _parse_dt(body.savedAt)
    if body.appliedAt is not None:
        app.applied_at = _parse_dt(body.appliedAt)
    if body.resumeVersion is not None:
        app.resume_variant = body.resumeVersion
    if body.position is not None:
        app.position = body.position
    db.flush()

    existing = db.execute(
        select(RejectionDetail).where(
            RejectionDetail.application_id == application_id,
            RejectionDetail.stage == body.stage,
        )
    ).scalar_one_or_none()

    return {
        "ok": True,
        "applicationId": application_id,
        "stage": body.stage,
        "hasExistingRejection": existing is not None,
    }


@router.post(
    "/legacy/api/applications/{application_id}/rejection",
    response_model=RejectionResponse,
)
def legacy_record_rejection(
    application_id: int,
    body: RejectionRequest,
    db: Session = Depends(get_db),
) -> dict:
    app = _get_app(db, application_id)
    detail = RejectionDetail(
        application_id=application_id,
        stage=body.stage,
        reason_category=body.reasonCategory,
        reason_raw=body.reasonRaw,
        feedback_text=body.feedbackText,
        ghosted=body.ghosted,
        created_at=datetime.utcnow(),
    )
    db.add(detail)
    app.stage = body.stage
    db.flush()
    return _rejection_response(detail)


@router.post(
    "/legacy/api/applications/{application_id}/interview-rounds",
    response_model=InterviewRoundResponse,
)
def legacy_add_interview_round(
    application_id: int,
    body: InterviewRoundRequest,
    db: Session = Depends(get_db),
) -> dict:
    _get_app(db, application_id)
    ir = InterviewRound(
        application_id=application_id,
        round_number=body.roundNumber,
        round_type=body.roundType,
        scheduled_at=_parse_dt(body.scheduledAt),
        duration_minutes=body.durationMinutes,
        interviewers=body.interviewers,
        topics_covered=body.topicsCovered,
        prep_time_minutes=body.prepTimeMinutes,
        self_rating=body.selfRating,
        outcome=body.outcome,
        notes=body.notes,
        created_at=datetime.utcnow(),
    )
    db.add(ir)
    db.flush()
    return _interview_round_response(ir)


@router.post(
    "/legacy/api/applications/{application_id}/offer",
    response_model=OfferResponse,
)
def legacy_record_offer(
    application_id: int,
    body: OfferRequest,
    db: Session = Depends(get_db),
) -> dict:
    _get_app(db, application_id)
    offer = Offer(
        application_id=application_id,
        salary_base=body.salaryBase,
        salary_bonus=body.salaryBonus,
        equity_value=body.equityValue,
        equity_type=body.equityType,
        signing_bonus=body.signingBonus,
        benefits_notes=body.benefitsNotes,
        deadline=_parse_dt(body.deadline),
        decision=body.decision,
        decision_reason=body.decisionReason,
        counter_attempted=body.counterAttempted,
        counter_result=body.counterResult,
        created_at=datetime.utcnow(),
    )
    db.add(offer)
    db.flush()
    return _offer_response(offer)
