"""Weekly review endpoint."""

from __future__ import annotations

from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from job_hunt.api.deps import get_db
from job_hunt.api.schemas import ResumeWeekResponse, WeeklyReviewResponse
from job_hunt.tracker.weekly import build_review

router = APIRouter(prefix="/api/review", tags=["review"])


@router.get("/weekly")
def weekly_review(
    weekOf: date | None = Query(None, description="Any day in the week"),
    tz: str = Query("UTC", max_length=64, description="IANA time zone of the user"),
    db: Session = Depends(get_db),
) -> WeeklyReviewResponse:
    try:
        zone = ZoneInfo(tz)
    except (ZoneInfoNotFoundError, ValueError, OSError) as exc:
        raise HTTPException(status_code=422, detail=f"Unknown time zone: {tz}") from exc
    day = weekOf or datetime.now(UTC).astimezone(zone).date()
    if not 2000 <= day.year <= 2100:
        raise HTTPException(status_code=422, detail="Date out of range")
    r = build_review(db, day, zone)
    return WeeklyReviewResponse(
        weekStart=r.week_start.isoformat(),
        weekEnd=r.week_end.isoformat(),
        saved=r.saved,
        applied=r.applied,
        skipped=r.skipped,
        responses=r.responses,
        interviews=r.interviews,
        offers=r.offers,
        rejections=r.rejections,
        followUpsSent=r.follow_ups_sent,
        remindersDone=r.reminders_done,
        appliedByDay=r.applied_by_day,
        resumes=[
            ResumeWeekResponse(resumeId=x.resume_id, name=x.name, applied=x.applied)
            for x in r.resumes
        ],
        appliedTotal=r.applied_total,
        respondedTotal=r.responded_total,
    )
