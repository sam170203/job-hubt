"""Weekly review computed from recorded facts only."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import InstrumentedAttribute
from sqlalchemy.sql.elements import ColumnElement

from job_hunt.clock import to_naive_utc
from job_hunt.models import Draft, Reminder, Resume, TrackerEvent, TrackerState
from job_hunt.tracker.stages import APPLIED_OR_LATER, INTERVIEWING, RESPONDED


@dataclass(frozen=True)
class ResumeWeek:
    resume_id: str
    name: str
    applied: int


@dataclass(frozen=True)
class WeeklyReview:
    week_start: date
    week_end: date
    saved: int
    applied: int
    skipped: int
    responses: int
    interviews: int
    offers: int
    rejections: int
    follow_ups_sent: int
    reminders_done: int
    applied_by_day: list[int]
    resumes: list[ResumeWeek]
    applied_total: int
    responded_total: int


def week_bounds(day: date, tz: ZoneInfo) -> tuple[date, datetime, datetime]:
    """Monday of the week, and its start and end as naive UTC instants."""
    monday = day - timedelta(days=day.weekday())
    start = to_naive_utc(datetime.combine(monday, time.min, tz))
    end = to_naive_utc(datetime.combine(monday + timedelta(days=7), time.min, tz))
    return monday, start, end


def build_review(db: Session, day: date, tz: ZoneInfo) -> WeeklyReview:
    monday, start, end = week_bounds(day, tz)

    def within(column: InstrumentedAttribute[Any]) -> ColumnElement[bool]:
        return (column >= start) & (column < end)

    def jobs_reaching(stages: frozenset[str] | set[str]) -> int:
        """Distinct jobs, so moving a card back and forth counts once."""
        return (
            db.scalar(
                select(func.count(func.distinct(TrackerEvent.job_id))).where(
                    TrackerEvent.kind == "stage",
                    TrackerEvent.to_stage.in_(stages),
                    within(TrackerEvent.happened_at),
                )
            )
            or 0
        )

    def count(model: type, *conditions: ColumnElement[bool]) -> int:
        return db.scalar(select(func.count()).select_from(model).where(*conditions)) or 0

    # Use the date on the application itself: the user may log it days later.
    applied = db.execute(
        select(TrackerState.applied_at, TrackerState.resume_id).where(
            TrackerState.stage.in_(APPLIED_OR_LATER), within(TrackerState.applied_at)
        )
    ).all()
    by_day = [0] * 7
    by_resume: dict[str, int] = {}
    for applied_at, resume_id in applied:
        local = applied_at.replace(tzinfo=UTC).astimezone(tz)
        by_day[local.weekday()] += 1
        if resume_id:
            by_resume[resume_id] = by_resume.get(resume_id, 0) + 1
    names = {
        r.id: r.name for r in db.scalars(select(Resume).where(Resume.id.in_(by_resume.keys())))
    }

    return WeeklyReview(
        week_start=monday,
        week_end=monday + timedelta(days=6),
        saved=count(TrackerState, within(TrackerState.saved_at)),
        applied=len(applied),
        skipped=db.scalar(
            select(func.count(func.distinct(TrackerEvent.job_id))).where(
                TrackerEvent.kind == "skipped", within(TrackerEvent.happened_at)
            )
        )
        or 0,
        responses=jobs_reaching(RESPONDED),
        interviews=jobs_reaching(INTERVIEWING),
        offers=jobs_reaching({"Offer"}),
        rejections=jobs_reaching({"Rejected"}),
        follow_ups_sent=count(Draft, Draft.status == "sent", within(Draft.sent_at)),
        reminders_done=count(Reminder, Reminder.status == "done", within(Reminder.resolved_at)),
        applied_by_day=by_day,
        resumes=sorted(
            (ResumeWeek(rid, names.get(rid, "Deleted resume"), n) for rid, n in by_resume.items()),
            key=lambda r: (-r.applied, r.name),
        ),
        applied_total=count(TrackerState, TrackerState.stage.in_(APPLIED_OR_LATER)),
        responded_total=count(TrackerState, TrackerState.stage.in_(RESPONDED)),
    )
