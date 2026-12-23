"""FastAPI application."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from job_hunt.api import errors
from job_hunt.api.deps import require_auth
from job_hunt.api.routes import (
    applications,
    auth,
    drafts,
    feedback,
    followups,
    health,
    jobs,
    reminders,
    resumes,
    review,
    skills,
)
from job_hunt.clock import utcnow
from job_hunt.db import init_db, session_scope
from job_hunt.observability import configure_logging, request_context
from job_hunt.settings import cors_origins
from job_hunt.tracker.reminders import reconcile_all


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    configure_logging()
    init_db()
    with session_scope() as s:
        reconcile_all(s, utcnow())
    yield


app = FastAPI(title="JobOS API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.middleware("http")(request_context)
errors.install(app)

# Public: liveness probes and the login itself.
app.include_router(health.router)
app.include_router(auth.router)

for module in (
    jobs,
    applications,
    followups,
    feedback,
    resumes,
    skills,
    reminders,
    drafts,
    review,
):
    app.include_router(module.router, dependencies=[Depends(require_auth)])
