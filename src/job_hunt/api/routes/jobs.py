"""Job listing endpoints."""

from __future__ import annotations

import re
from datetime import timedelta
from types import SimpleNamespace

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from job_hunt.api.deps import get_db
from job_hunt.api.routes.applications import to_state_response
from job_hunt.api.schemas import (
    JobMatchResponse,
    JobResponse,
    RecommendationResponse,
    ScoredResumeResponse,
    SyncStatusResponse,
    TodayQueueItem,
)
from job_hunt.clock import utcnow
from job_hunt.intelligence.match_engine import (
    ScoredResume,
    match_resume_to_job,
    rank_resumes,
)
from job_hunt.intelligence.recommendations import recommend_job
from job_hunt.models import Job, Resume, TrackerState

router = APIRouter()


def _extract_tagline(jd_text: str | None) -> str:
    if not jd_text:
        return ""
    text = jd_text.strip()
    # Split on ". " or "\n" and find first sentence 20-120 chars
    parts = re.split(r"\.\s+|\n", text)
    for part in parts:
        part = part.strip()
        if 20 <= len(part) <= 120:
            return part
    # Fallback: first 100 chars
    return text[:100]


def _to_response(job: Job) -> JobResponse:
    posted = (job.posted_at or job.scraped_at).isoformat() + "Z"
    discovered = job.scraped_at.isoformat() + "Z"

    return JobResponse(
        id=f"db:{job.id}",
        company=job.company,
        title=job.title,
        location=job.location or "Unknown",
        country=job.country,
        salary=None,
        workMode=job.work_mode,
        tier=job.company_tier,
        matchScore=job.match_score,
        skills=job.tech_tags or [],
        postedAt=posted,
        source=job.source,
        url=job.url,
        jdExcerpt=(job.jd_text or "")[:300],
        tagline=_extract_tagline(job.jd_text),
        discoveredAt=discovered,
    )


@router.get("/api/jobs", response_model=list[JobResponse])
def list_jobs(
    limit: int = Query(200, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    q: str | None = Query(None),
    tracked: bool = Query(False, description="Only jobs the user has acted on"),
    db: Session = Depends(get_db),
) -> list[JobResponse]:
    stmt = select(Job).where(Job.hidden == False)  # noqa: E712
    if q:
        pattern = f"%{q}%"
        stmt = stmt.where(Job.company.ilike(pattern) | Job.title.ilike(pattern))
    if tracked:
        stmt = stmt.where(Job.id.in_(select(TrackerState.job_id)))
    stmt = stmt.order_by(Job.scraped_at.desc()).offset(offset).limit(limit)
    jobs = db.execute(stmt).scalars().all()
    return [_to_response(j) for j in jobs]


@router.get("/api/jobs/{job_id}", response_model=JobResponse)
def get_job(job_id: int, db: Session = Depends(get_db)) -> JobResponse:
    job = db.get(Job, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return _to_response(job)


@router.get("/api/sync/status", response_model=SyncStatusResponse)
def sync_status(db: Session = Depends(get_db)) -> SyncStatusResponse:
    job_count: int = db.execute(select(func.count()).select_from(Job)).scalar_one()

    last_sync_dt = db.execute(select(func.max(Job.scraped_at))).scalar_one()
    last_sync: str | None = None
    if last_sync_dt is not None:
        last_sync = last_sync_dt.isoformat() + "Z"

    cutoff = utcnow() - timedelta(hours=24)
    new_today: int = db.execute(
        select(func.count()).select_from(Job).where(Job.scraped_at >= cutoff)
    ).scalar_one()

    return SyncStatusResponse(lastSync=last_sync, jobCount=job_count, newToday=new_today)


@router.get("/api/jobs/{job_id}/matches", response_model=JobMatchResponse)
def match_job_to_resumes(
    job_id: int,
    db: Session = Depends(get_db),
) -> JobMatchResponse:
    job = db.get(Job, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")

    resumes = (
        db.execute(
            select(Resume).where(Resume.is_active == True)  # noqa: E712
        )
        .scalars()
        .all()
    )

    if not resumes:
        return JobMatchResponse(matches=[])

    jd_skills = [SimpleNamespace(name=s, importance=0.5) for s in (job.tech_tags or [])]
    jd_text = job.jd_text or ""

    scored: list[ScoredResume] = []
    for r in resumes:
        result = match_resume_to_job(
            resume_skills=r.extracted_skills or [],
            resume_text=r.extracted_text,
            resume_role_profile=r.role_profile,
            jd_skills=jd_skills,
            jd_text=jd_text,
            jd_role_profile=job.role_tag,
            jd_seniority=job.seniority_tag,
        )
        scored.append(ScoredResume(resume_id=r.id, resume_name=r.name, result=result))

    ranked = rank_resumes(scored)

    return JobMatchResponse(
        matches=[
            ScoredResumeResponse(
                resumeId=s.resume_id,
                resumeName=s.resume_name,
                score=s.result.score,
                matchedSkills=s.result.matched_skills,
                missingSkills=s.result.missing_skills,
                atsScore=s.result.ats_score,
                skillOverlap=s.result.skill_overlap,
                experienceAlignment=s.result.experience_alignment,
                roleAlignment=s.result.role_alignment,
                seniorityAlignment=s.result.seniority_alignment,
                keywordDensity=s.result.keyword_density,
                educationMatch=s.result.education_match,
                missingPenalty=s.result.missing_penalty,
                confidenceLabel=s.result.confidence_label,
            )
            for s in ranked
        ]
    )


@router.get("/api/jobs/{job_id}/recommendation", response_model=RecommendationResponse)
def get_recommendation(
    job_id: int,
    db: Session = Depends(get_db),
) -> RecommendationResponse:
    job = db.get(Job, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")

    resumes = (
        db.execute(
            select(Resume).where(Resume.is_active == True)  # noqa: E712
        )
        .scalars()
        .all()
    )
    tracker_state = db.scalar(select(TrackerState).where(TrackerState.job_id == job.id))
    now = utcnow()

    rec = recommend_job(job, resumes, tracker_state, now)

    return RecommendationResponse(
        jobId=f"db:{job.id}",
        score=rec.score,
        decision=rec.decision,
        reasons=rec.reasons,
        matchedSkills=rec.matched_skills,
        missingSkills=rec.missing_skills,
        bestResumeId=rec.best_resume_id,
        bestResumeName=rec.best_resume_name,
    )


@router.get("/api/today/queue", response_model=list[TodayQueueItem])
def today_queue(
    limit: int = Query(15, ge=1, le=50),
    db: Session = Depends(get_db),
) -> list[TodayQueueItem]:
    jobs = (
        db.execute(
            select(Job).where(Job.hidden == False)  # noqa: E712
        )
        .scalars()
        .all()
    )
    resumes = (
        db.execute(
            select(Resume).where(Resume.is_active == True)  # noqa: E712
        )
        .scalars()
        .all()
    )
    states = {ts.job_id: ts for ts in db.execute(select(TrackerState)).scalars().all()}
    now = utcnow()

    items: list[TodayQueueItem] = []
    for job in jobs:
        ts = states.get(job.id)
        if ts is not None and (ts.hidden or (ts.snoozed_until and ts.snoozed_until > now)):
            continue

        rec = recommend_job(job, resumes, tracker_state=ts, now=now)
        if rec.decision == "skip":
            continue

        items.append(
            TodayQueueItem(
                job=_to_response(job),
                recommendation=RecommendationResponse(
                    jobId=f"db:{job.id}",
                    score=rec.score,
                    decision=rec.decision,
                    reasons=rec.reasons,
                    matchedSkills=rec.matched_skills,
                    missingSkills=rec.missing_skills,
                    bestResumeId=rec.best_resume_id,
                    bestResumeName=rec.best_resume_name,
                ),
                state=to_state_response(ts) if ts is not None else None,
            )
        )

    items.sort(
        key=lambda item: (
            item.recommendation.score,
            (item.job.postedAt or item.job.discoveredAt or ""),
        ),
        reverse=True,
    )
    return items[:limit]
