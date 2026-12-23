"""Email draft endpoints. Only ``/send`` sends, and only when called."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from job_hunt.api.deps import get_db
from job_hunt.api.ids import parse_job_id, require_job
from job_hunt.api.schemas import (
    CreateDraftRequest,
    DraftResponse,
    GmailStatusResponse,
    PatchDraftRequest,
    ResolveDraftRequest,
)
from job_hunt.clock import iso_z
from job_hunt.followup import gmail_send
from job_hunt.models import Draft
from job_hunt.tracker import drafts

router = APIRouter(prefix="/api", tags=["drafts"])


def _to_response(d: Draft) -> DraftResponse:
    return DraftResponse(
        id=d.id,
        jobId=f"db:{d.job_id}",
        company=d.job.company,
        title=d.job.title,
        kind=d.kind,
        recipient=d.recipient,
        subject=d.subject,
        body=d.body,
        status=d.status,
        error=d.error,
        updatedAt=iso_z(d.updated_at) or "",
        sentAt=iso_z(d.sent_at),
    )


def _get(db: Session, draft_id: int) -> Draft:
    draft = db.get(Draft, draft_id)
    if draft is None:
        raise HTTPException(status_code=404, detail="Draft not found")
    return draft


@router.get("/gmail/status")
def gmail_status() -> GmailStatusResponse:
    ok, reason = gmail_send.can_send()
    return GmailStatusResponse(canSend=ok, reason=reason)


@router.get("/drafts")
def list_drafts(jobId: str | None = None, db: Session = Depends(get_db)) -> list[DraftResponse]:
    stmt = select(Draft).order_by(Draft.updated_at.desc(), Draft.id.desc()).limit(200)
    if jobId is not None:
        stmt = stmt.where(Draft.job_id == parse_job_id(jobId))
    return [_to_response(d) for d in db.scalars(stmt)]


@router.post("/drafts", status_code=201)
def create_draft(
    body: CreateDraftRequest, response: Response, db: Session = Depends(get_db)
) -> DraftResponse:
    """Write a draft from a template, or return the unfinished one."""
    job = require_job(db, body.jobId)
    try:
        draft, created = drafts.get_or_create(db, job, body.kind)
    except drafts.DraftConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if not created:
        response.status_code = 200
    return _to_response(draft)


@router.patch("/drafts/{draft_id}")
def patch_draft(
    draft_id: int, body: PatchDraftRequest, db: Session = Depends(get_db)
) -> DraftResponse:
    draft = _get(db, draft_id)
    if body.recipient and not gmail_send.is_valid_email(body.recipient.strip()):
        raise HTTPException(status_code=422, detail="That email address is not valid")
    try:
        drafts.edit(db, draft, recipient=body.recipient, subject=body.subject, body=body.body)
    except drafts.DraftConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return _to_response(draft)


@router.delete("/drafts/{draft_id}", status_code=204)
def delete_draft(draft_id: int, db: Session = Depends(get_db)) -> None:
    draft = _get(db, draft_id)
    if draft.status not in drafts.EDITABLE:
        raise HTTPException(status_code=409, detail="Sent emails are kept as history")
    db.delete(draft)


@router.post("/drafts/{draft_id}/send")
def send_draft(draft_id: int, db: Session = Depends(get_db)) -> DraftResponse:
    draft = _get(db, draft_id)
    try:
        drafts.send(db, draft, gmail_send.deliver)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except drafts.DraftConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except gmail_send.GmailNotConfigured as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except gmail_send.GmailUncertain as exc:
        raise HTTPException(
            status_code=502,
            detail=f"{exc} Check your Gmail Sent folder, then tell JobOS whether it went out.",
        ) from exc
    except gmail_send.GmailRejected as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return _to_response(draft)


@router.post("/drafts/{draft_id}/resolve")
def resolve_draft(
    draft_id: int, body: ResolveDraftRequest, db: Session = Depends(get_db)
) -> DraftResponse:
    """Record an email the user sent by hand, or settle an uncertain send."""
    draft = _get(db, draft_id)
    try:
        drafts.resolve(db, draft, sent=body.sent)
    except drafts.DraftConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return _to_response(draft)
