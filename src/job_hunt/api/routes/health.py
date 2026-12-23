"""Probes for a load balancer or container runtime. No login, no private data."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, Response
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from job_hunt.api.deps import get_db

router = APIRouter(tags=["health"])
log = logging.getLogger(__name__)


@router.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/readyz")
def readyz(response: Response, db: Session = Depends(get_db)) -> dict[str, str]:
    try:
        db.execute(text("SELECT 1 FROM tracker_events LIMIT 1"))
    except SQLAlchemyError:
        log.exception("Database is not ready")
        response.status_code = 503
        return {"status": "database unavailable"}
    return {"status": "ready"}
