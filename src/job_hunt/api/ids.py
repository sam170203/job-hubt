"""The website addresses jobs as ``db:<number>``."""

from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy.orm import Session

from job_hunt.models import Job


def parse_job_id(value: str) -> int:
    number = value.removeprefix("db:")
    if not value.startswith("db:") or not number.isdecimal() or len(number) > 18:
        raise HTTPException(status_code=422, detail=f"Invalid job id: {value!r}")
    return int(number)


def require_job(db: Session, value: str) -> Job:
    job = db.get(Job, parse_job_id(value))
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return job
