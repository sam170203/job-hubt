"""Follow-up API endpoints — legacy ``applications`` rows (Streamlit, CLI).

The website uses reminders and drafts, which follow the tracker state."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, HTTPException, Query

from job_hunt.followup import (
    EligibleFollowUp,
    FollowUpPriority,
    get_eligible,
    mark_ghosted,
    send_follow_up,
)
from job_hunt.followup.gmail_send import is_valid_email

router = APIRouter()


def _to_dict(e: EligibleFollowUp) -> dict:
    return {
        "applicationId": e.application_id,
        "jobId": f"db:{e.job_id}",
        "company": e.company,
        "title": e.title,
        "appliedAt": e.applied_at.isoformat() if e.applied_at else None,
        "followupSentAt": e.followup_sent_at.isoformat() if e.followup_sent_at else None,
        "daysSinceApply": e.days_since_apply,
        "daysSinceFollowup": e.days_since_followup,
        "matchScore": e.match_score,
        "priority": e.priority,
        "reason": e.reason,
    }


@router.get("/api/followups")
def list_followups(
    priority: Literal[1, 2, 3, 4] | None = None, limit: int = Query(20, ge=1, le=200)
) -> dict:
    """List eligible follow-ups, grouped by priority."""
    eligible = get_eligible(priority=priority, limit=limit)
    groups: dict[str, list[dict]] = {"p1": [], "p2": [], "p3": [], "p4": []}
    for e in eligible:
        key = f"p{e.priority}"
        groups[key].append(_to_dict(e))
    return {
        "total": len(eligible),
        "counts": {k: len(v) for k, v in groups.items()},
        "groups": groups,
    }


def _find(application_id: int, priority: FollowUpPriority | None = None) -> EligibleFollowUp:
    for item in get_eligible(priority=priority, limit=1000):
        if item.application_id == application_id:
            return item
    raise HTTPException(status_code=409, detail="This application is not due for that action")


@router.post("/api/followups/{application_id}/send")
def send_followup(application_id: int, contact_email: str) -> dict:
    """Send a follow-up for a legacy application. The address is required."""
    if not is_valid_email(contact_email):
        raise HTTPException(status_code=422, detail="That email address is not valid")
    if send_follow_up(_find(application_id), contact_email=contact_email) != "sent":
        raise HTTPException(status_code=502, detail="The email was not confirmed as sent")
    return {"ok": True}


@router.post("/api/followups/{application_id}/ghost")
def ghost_application(application_id: int) -> dict:
    """Mark a legacy application as ghosted."""
    return {"ok": mark_ghosted(_find(application_id, priority=4))}
