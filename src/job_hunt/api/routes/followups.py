"""Follow-up API endpoints — used by the Next.js Today view."""

from __future__ import annotations

from fastapi import APIRouter

from job_hunt.followup import EligibleFollowUp, get_eligible, mark_ghosted, send_follow_up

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
def list_followups(priority: int | None = None, limit: int = 20) -> dict:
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


@router.post("/api/followups/{application_id}/send")
def send_followup(application_id: int, contact_email: str | None = None) -> dict:
    """Send a follow-up for a specific application."""
    eligible = get_eligible(limit=100)
    target = next((e for e in eligible if e.application_id == application_id), None)
    if target is None:
        return {"ok": False, "error": "Application not eligible for follow-up"}
    ok = send_follow_up(target, contact_email=contact_email)
    return {"ok": ok}


@router.post("/api/followups/{application_id}/ghost")
def ghost_application(application_id: int) -> dict:
    """Mark a specific application as ghosted."""
    eligible = get_eligible(priority=4, limit=100)
    target = next((e for e in eligible if e.application_id == application_id), None)
    if target is None:
        return {"ok": False, "error": "Application not eligible for ghosting"}
    ok = mark_ghosted(target)
    return {"ok": ok}
