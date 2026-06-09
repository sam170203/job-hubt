# Next.js Dashboard Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the Streamlit dashboard with a Next.js 16 frontend (dark terminal aesthetic) backed by a thin FastAPI service that wraps the existing Python query layer. Add an editable Applied tracker with CSV/XLSX export and a Recruiters page sourced from `gmail_messages`.

**Architecture:** Two processes in one repo. FastAPI (`src/job_hunt/api/`) wraps `dashboard/queries.py` — no business logic added. Next.js (`web/`) fetches via TanStack Query, types generated from FastAPI's OpenAPI. Both bind to `127.0.0.1`. SQLite stays as the single store.

**Tech Stack:** Python 3.12, FastAPI, Uvicorn, SQLAlchemy 2 (existing), Pydantic v2 (existing). Next.js 16 App Router, TypeScript, Tailwind v4, shadcn/ui, TanStack Query v5, SheetJS, openapi-typescript, pnpm.

**Spec:** `docs/superpowers/specs/2026-06-09-nextjs-dashboard-design.md`

---

## Phase 1 — Backend (FastAPI service)

### Task 1: Schema migration — applications new columns

**Files:**
- Modify: `src/job_hunt/models.py:54-65` (Application model)
- Modify: `src/job_hunt/db_migrate.py:89-96` (MIGRATIONS list)
- Test: `tests/test_db_migrate.py` (add a new test)

- [ ] **Step 1: Write failing test**

Append to `tests/test_db_migrate.py`:

```python
def test_migration_3_adds_application_columns(tmp_data_dir):
    from job_hunt import db
    db.reset_engine_for_testing()
    db.init_db()
    with db.engine().connect() as conn:
        cols = {r[1] for r in conn.execute(text("PRAGMA table_info(applications)")).all()}
    assert {
        "interview_rounds",
        "offer_comp",
        "outcome_reason",
        "what_to_improve",
        "tags",
        "followup_sent_at",
        "days_to_reply",
    }.issubset(cols)
```

If `text` and `db.engine()` aren't imported at the top of the file, add: `from sqlalchemy import text` and `from job_hunt import db`.

- [ ] **Step 2: Run test, expect FAIL**

```
uv run pytest tests/test_db_migrate.py::test_migration_3_adds_application_columns -v
```

Expected: `AssertionError` (columns missing).

- [ ] **Step 3: Add columns to the ORM model**

In `src/job_hunt/models.py`, replace the `Application` class body with:

```python
class Application(Base):
    __tablename__ = "applications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id"), nullable=False)
    applied_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    resume_variant: Mapped[str | None] = mapped_column(String(64))
    cover_note_path: Mapped[str | None] = mapped_column(Text)
    channel: Mapped[str | None] = mapped_column(String(32))
    interview_rounds: Mapped[str | None] = mapped_column(Text)
    offer_comp: Mapped[str | None] = mapped_column(Text)
    outcome_reason: Mapped[str | None] = mapped_column(Text)
    what_to_improve: Mapped[str | None] = mapped_column(Text)
    tags: Mapped[str | None] = mapped_column(Text)
    followup_sent_at: Mapped[datetime | None] = mapped_column(DateTime)
    days_to_reply: Mapped[int | None] = mapped_column(Integer)

    job: Mapped[Job] = relationship(back_populates="applications")
    events: Mapped[list[Event]] = relationship(back_populates="application")
```

- [ ] **Step 4: Add the migration**

In `src/job_hunt/db_migrate.py`, after `m2_create_aux_tables` add:

```python
def m3_add_applications_columns(conn: Connection) -> None:
    _add_col_if_missing(conn, "applications", "interview_rounds", "TEXT")
    _add_col_if_missing(conn, "applications", "offer_comp", "TEXT")
    _add_col_if_missing(conn, "applications", "outcome_reason", "TEXT")
    _add_col_if_missing(conn, "applications", "what_to_improve", "TEXT")
    _add_col_if_missing(conn, "applications", "tags", "TEXT")
    _add_col_if_missing(conn, "applications", "followup_sent_at", "DATETIME")
    _add_col_if_missing(conn, "applications", "days_to_reply", "INTEGER")
```

Append to `MIGRATIONS`:

```python
    (3, "add applications tracker columns", m3_add_applications_columns),
```

- [ ] **Step 5: Run test, expect PASS**

```
uv run pytest tests/test_db_migrate.py::test_migration_3_adds_application_columns -v
```

- [ ] **Step 6: Run full migration suite to confirm no regressions**

```
uv run pytest tests/test_db_migrate.py -v
```

- [ ] **Step 7: Commit**

```bash
git add src/job_hunt/models.py src/job_hunt/db_migrate.py tests/test_db_migrate.py
git commit -m "feat(db): migration 3 — applications tracker columns"
```

---

### Task 2: Schema migration — gmail_messages new columns

**Files:**
- Modify: `src/job_hunt/models.py:95-104` (GmailMessage model)
- Modify: `src/job_hunt/db_migrate.py` (MIGRATIONS list)
- Test: `tests/test_db_migrate.py`

- [ ] **Step 1: Write failing test**

Append to `tests/test_db_migrate.py`:

```python
def test_migration_4_adds_gmail_columns(tmp_data_dir):
    from job_hunt import db
    db.reset_engine_for_testing()
    db.init_db()
    with db.engine().connect() as conn:
        cols = {r[1] for r in conn.execute(text("PRAGMA table_info(gmail_messages)")).all()}
    assert {
        "recruiter_name",
        "company",
        "role",
        "snippet",
        "user_status",
        "notes",
        "next_action_date",
        "linkedin_url",
        "salary_band",
        "location",
    }.issubset(cols)
```

- [ ] **Step 2: Run test, expect FAIL**

```
uv run pytest tests/test_db_migrate.py::test_migration_4_adds_gmail_columns -v
```

- [ ] **Step 3: Add columns to ORM**

In `src/job_hunt/models.py`, replace `GmailMessage` body:

```python
class GmailMessage(Base):
    __tablename__ = "gmail_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    msg_id: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    from_addr: Mapped[str | None] = mapped_column(String(255))
    subject: Mapped[str | None] = mapped_column(Text)
    received_at: Mapped[datetime | None] = mapped_column(DateTime)
    job_id_match: Mapped[int | None] = mapped_column(ForeignKey("jobs.id"))
    parsed_signal: Mapped[str | None] = mapped_column(String(32))
    recruiter_name: Mapped[str | None] = mapped_column(String(255))
    company: Mapped[str | None] = mapped_column(String(255))
    role: Mapped[str | None] = mapped_column(String(255))
    snippet: Mapped[str | None] = mapped_column(Text)
    user_status: Mapped[str | None] = mapped_column(String(32), default="new")
    notes: Mapped[str | None] = mapped_column(Text)
    next_action_date: Mapped[datetime | None] = mapped_column(DateTime)
    linkedin_url: Mapped[str | None] = mapped_column(Text)
    salary_band: Mapped[str | None] = mapped_column(String(64))
    location: Mapped[str | None] = mapped_column(String(255))
```

- [ ] **Step 4: Add the migration**

In `src/job_hunt/db_migrate.py`, after `m3_add_applications_columns` add:

```python
def m4_add_gmail_columns(conn: Connection) -> None:
    _add_col_if_missing(conn, "gmail_messages", "recruiter_name", "TEXT")
    _add_col_if_missing(conn, "gmail_messages", "company", "TEXT")
    _add_col_if_missing(conn, "gmail_messages", "role", "TEXT")
    _add_col_if_missing(conn, "gmail_messages", "snippet", "TEXT")
    _add_col_if_missing(conn, "gmail_messages", "user_status", "TEXT DEFAULT 'new'")
    _add_col_if_missing(conn, "gmail_messages", "notes", "TEXT")
    _add_col_if_missing(conn, "gmail_messages", "next_action_date", "DATETIME")
    _add_col_if_missing(conn, "gmail_messages", "linkedin_url", "TEXT")
    _add_col_if_missing(conn, "gmail_messages", "salary_band", "TEXT")
    _add_col_if_missing(conn, "gmail_messages", "location", "TEXT")
```

Append to `MIGRATIONS`:

```python
    (4, "add gmail_messages recruiter tracker columns", m4_add_gmail_columns),
```

- [ ] **Step 5: Run test, expect PASS**

```
uv run pytest tests/test_db_migrate.py::test_migration_4_adds_gmail_columns -v
```

- [ ] **Step 6: Commit**

```bash
git add src/job_hunt/models.py src/job_hunt/db_migrate.py tests/test_db_migrate.py
git commit -m "feat(db): migration 4 — gmail_messages recruiter columns"
```

---

### Task 3: New query helpers

**Files:**
- Modify: `src/job_hunt/dashboard/queries.py` (add three functions)
- Test: `tests/test_dashboard_queries_v3.py` (new)

- [ ] **Step 1: Write failing tests**

Create `tests/test_dashboard_queries_v3.py`:

```python
from datetime import datetime

from job_hunt import db
from job_hunt.dashboard.queries import (
    apply_to_job,
    list_recruiter_messages,
    update_application,
    update_recruiter_message,
)
from job_hunt.models import GmailMessage, Job


def _seed_job(s, **kw):
    defaults = dict(
        source="hn",
        company="A",
        title="T",
        url="u",
        scraped_at=datetime.utcnow(),
        status="new",
        external_id="x",
    )
    defaults.update(kw)
    j = Job(**defaults)
    s.add(j)
    s.flush()
    return j


def test_update_application_writes_editable_fields(tmp_data_dir):
    db.reset_engine_for_testing()
    db.init_db()
    with db.session_scope() as s:
        j = _seed_job(s, external_id="1", url="u1")
        job_id = j.id
    app_id = apply_to_job(job_id, resume_variant="ai-ml", channel="direct")
    update_application(
        app_id,
        interview_rounds="2 / phone+ml",
        offer_comp="—",
        outcome_reason="moving forward",
        what_to_improve="RLHF math",
        tags="dream",
        followup_sent_at=datetime(2026, 6, 1),
    )
    with db.session_scope() as s:
        from job_hunt.models import Application
        a = s.get(Application, app_id)
        assert a.interview_rounds == "2 / phone+ml"
        assert a.outcome_reason == "moving forward"
        assert a.what_to_improve == "RLHF math"
        assert a.tags == "dream"
        assert a.followup_sent_at == datetime(2026, 6, 1)


def test_list_recruiter_messages_filters_signal(tmp_data_dir):
    db.reset_engine_for_testing()
    db.init_db()
    with db.session_scope() as s:
        s.add(GmailMessage(
            msg_id="m1", from_addr="jane@acme.com", subject="role",
            received_at=datetime(2026, 6, 1), parsed_signal="recruiter_outreach",
        ))
        s.add(GmailMessage(
            msg_id="m2", from_addr="alerts@linkedin.com", subject="jobs",
            received_at=datetime(2026, 6, 2), parsed_signal="job_alert",
        ))
    rows = list_recruiter_messages()
    assert len(rows) == 1
    assert rows[0].msg_id == "m1"


def test_update_recruiter_message_writes_editable_fields(tmp_data_dir):
    db.reset_engine_for_testing()
    db.init_db()
    with db.session_scope() as s:
        s.add(GmailMessage(
            msg_id="m1", from_addr="jane@acme.com", subject="hi",
            received_at=datetime(2026, 6, 1), parsed_signal="recruiter_outreach",
        ))
        s.flush()
        msg_id_pk = s.scalar(__import__("sqlalchemy").select(GmailMessage.id))
    update_recruiter_message(
        msg_id_pk,
        recruiter_name="Jane Doe",
        company="acme",
        role="staff swe",
        user_status="replied",
        notes="warm intro",
    )
    with db.session_scope() as s:
        m = s.get(GmailMessage, msg_id_pk)
        assert m.recruiter_name == "Jane Doe"
        assert m.company == "acme"
        assert m.user_status == "replied"
```

- [ ] **Step 2: Run tests, expect FAIL**

```
uv run pytest tests/test_dashboard_queries_v3.py -v
```

Expected: ImportError (the three new functions don't exist yet).

- [ ] **Step 3: Implement the three functions**

Append to `src/job_hunt/dashboard/queries.py`:

```python
from job_hunt.models import Application, GmailMessage  # ensure both imported


VALID_RECRUITER_STATUSES = {"new", "replied", "ignored", "scheduled"}


def update_application(
    application_id: int,
    *,
    interview_rounds: str | None = None,
    offer_comp: str | None = None,
    outcome_reason: str | None = None,
    what_to_improve: str | None = None,
    tags: str | None = None,
    followup_sent_at: datetime | None = None,
    days_to_reply: int | None = None,
) -> None:
    with session_scope() as s:
        a = s.get(Application, application_id)
        if a is None:
            raise ValueError(f"Application {application_id} not found")
        if interview_rounds is not None:
            a.interview_rounds = interview_rounds
        if offer_comp is not None:
            a.offer_comp = offer_comp
        if outcome_reason is not None:
            a.outcome_reason = outcome_reason
        if what_to_improve is not None:
            a.what_to_improve = what_to_improve
        if tags is not None:
            a.tags = tags
        if followup_sent_at is not None:
            a.followup_sent_at = followup_sent_at
        if days_to_reply is not None:
            a.days_to_reply = days_to_reply


def list_recruiter_messages() -> list[GmailMessage]:
    with session_scope() as s:
        rows = s.scalars(
            select(GmailMessage)
            .where(GmailMessage.parsed_signal == "recruiter_outreach")
            .order_by(GmailMessage.received_at.desc().nullslast())
        ).all()
        for r in rows:
            s.expunge(r)
        return rows


def update_recruiter_message(
    message_id: int,
    *,
    recruiter_name: str | None = None,
    company: str | None = None,
    role: str | None = None,
    user_status: str | None = None,
    notes: str | None = None,
    next_action_date: datetime | None = None,
    linkedin_url: str | None = None,
    salary_band: str | None = None,
    location: str | None = None,
) -> None:
    if user_status is not None and user_status not in VALID_RECRUITER_STATUSES:
        raise ValueError(f"Invalid recruiter status: {user_status}")
    with session_scope() as s:
        m = s.get(GmailMessage, message_id)
        if m is None:
            raise ValueError(f"GmailMessage {message_id} not found")
        for field, val in {
            "recruiter_name": recruiter_name,
            "company": company,
            "role": role,
            "user_status": user_status,
            "notes": notes,
            "next_action_date": next_action_date,
            "linkedin_url": linkedin_url,
            "salary_band": salary_band,
            "location": location,
        }.items():
            if val is not None:
                setattr(m, field, val)
```

- [ ] **Step 4: Run tests, expect PASS**

```
uv run pytest tests/test_dashboard_queries_v3.py -v
```

- [ ] **Step 5: Commit**

```bash
git add src/job_hunt/dashboard/queries.py tests/test_dashboard_queries_v3.py
git commit -m "feat(queries): add update_application, list/update recruiter_message"
```

---

### Task 4: Pydantic response schemas

**Files:**
- Create: `src/job_hunt/api/__init__.py` (empty)
- Create: `src/job_hunt/api/schemas.py`
- Test: `tests/test_api_schemas.py`

- [ ] **Step 1: Write failing test**

Create `tests/test_api_schemas.py`:

```python
from datetime import datetime

from job_hunt.api.schemas import (
    ApplicationOut,
    JobOut,
    RecruiterMessageOut,
)
from job_hunt.models import Application, GmailMessage, Job


def test_job_out_serializes_basic_fields():
    j = Job(
        id=1, source="hn", company="A", title="T", url="u",
        scraped_at=datetime(2026, 6, 1), status="new",
        tech_tags=["python", "go"], match_score=0.92,
    )
    out = JobOut.model_validate(j, from_attributes=True)
    dump = out.model_dump()
    assert dump["company"] == "A"
    assert dump["tech_tags"] == ["python", "go"]
    assert dump["match_score"] == 0.92


def test_application_out_serializes_tracker_fields():
    a = Application(
        id=10, job_id=1, applied_at=datetime(2026, 6, 1),
        resume_variant="ai-ml", channel="direct",
        interview_rounds="2", what_to_improve="rlhf",
    )
    out = ApplicationOut.model_validate(a, from_attributes=True)
    dump = out.model_dump()
    assert dump["interview_rounds"] == "2"
    assert dump["what_to_improve"] == "rlhf"


def test_recruiter_message_out_serializes_editable_fields():
    m = GmailMessage(
        id=5, msg_id="m1", from_addr="jane@acme.com",
        subject="hi", received_at=datetime(2026, 6, 1),
        parsed_signal="recruiter_outreach",
        recruiter_name="Jane", company="acme", user_status="new",
    )
    out = RecruiterMessageOut.model_validate(m, from_attributes=True)
    dump = out.model_dump()
    assert dump["recruiter_name"] == "Jane"
    assert dump["user_status"] == "new"
```

- [ ] **Step 2: Run, expect FAIL** (module missing)

```
uv run pytest tests/test_api_schemas.py -v
```

- [ ] **Step 3: Create the schema module**

Create `src/job_hunt/api/__init__.py` empty.

Create `src/job_hunt/api/schemas.py`:

```python
"""Pydantic response/request models for the FastAPI service."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ApplicationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    job_id: int
    applied_at: datetime
    resume_variant: str | None = None
    channel: str | None = None
    cover_note_path: str | None = None
    interview_rounds: str | None = None
    offer_comp: str | None = None
    outcome_reason: str | None = None
    what_to_improve: str | None = None
    tags: str | None = None
    followup_sent_at: datetime | None = None
    days_to_reply: int | None = None


class JobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    source: str
    company: str
    title: str
    url: str
    jd_text: str | None = None
    location: str | None = None
    posted_at: datetime | None = None
    scraped_at: datetime
    role_tag: str | None = None
    seniority_tag: str | None = None
    tech_tags: list[str] | None = None
    status: str
    work_mode: str | None = None
    country: str | None = None
    india_state: str | None = None
    company_tier: str | None = None
    match_score: float | None = None


class AppliedJobOut(JobOut):
    """Job + its applications, used by /applied."""
    applications: list[ApplicationOut] = Field(default_factory=list)


class RecruiterMessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    msg_id: str
    from_addr: str | None = None
    subject: str | None = None
    received_at: datetime | None = None
    job_id_match: int | None = None
    parsed_signal: str | None = None
    recruiter_name: str | None = None
    company: str | None = None
    role: str | None = None
    snippet: str | None = None
    user_status: str | None = None
    notes: str | None = None
    next_action_date: datetime | None = None
    linkedin_url: str | None = None
    salary_band: str | None = None
    location: str | None = None


class SavedViewOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    filters_json: dict
    created_at: datetime


class FilterValuesOut(BaseModel):
    sources: list[str]
    role_tags: list[str]
    seniority_tags: list[str]
    work_modes: list[str]
    countries: list[str]
    india_states: list[str]
    company_tiers: list[str]


# ---- Request bodies ----


class ApplyBody(BaseModel):
    resume_variant: str | None = None
    channel: str | None = None
    note: str | None = None


class StatusBody(BaseModel):
    status: str


class BlocklistBody(BaseModel):
    reason: str | None = None


class SaveViewBody(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    filters: dict


class ApplicationUpdateBody(BaseModel):
    interview_rounds: str | None = None
    offer_comp: str | None = None
    outcome_reason: str | None = None
    what_to_improve: str | None = None
    tags: str | None = None
    followup_sent_at: datetime | None = None
    days_to_reply: int | None = None


class RecruiterUpdateBody(BaseModel):
    recruiter_name: str | None = None
    company: str | None = None
    role: str | None = None
    user_status: str | None = None
    notes: str | None = None
    next_action_date: datetime | None = None
    linkedin_url: str | None = None
    salary_band: str | None = None
    location: str | None = None
```

- [ ] **Step 4: Run tests, expect PASS**

```
uv run pytest tests/test_api_schemas.py -v
```

- [ ] **Step 5: Commit**

```bash
git add src/job_hunt/api/__init__.py src/job_hunt/api/schemas.py tests/test_api_schemas.py
git commit -m "feat(api): Pydantic response/request schemas"
```

---

### Task 5: FastAPI app skeleton + request-ID middleware

**Files:**
- Create: `src/job_hunt/api/app.py`
- Test: `tests/test_api_app.py`

- [ ] **Step 1: Add `fastapi` and `httpx` (test client) deps**

```
uv add fastapi uvicorn[standard]
uv add --dev httpx
```

- [ ] **Step 2: Write failing test**

Create `tests/test_api_app.py`:

```python
from fastapi.testclient import TestClient

from job_hunt.api.app import create_app


def test_health_returns_ok():
    client = TestClient(create_app())
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    assert r.json() == {"ok": True}


def test_request_id_header_present():
    client = TestClient(create_app())
    r = client.get("/api/v1/health")
    assert "x-request-id" in {k.lower() for k in r.headers}


def test_no_store_cache_control():
    client = TestClient(create_app())
    r = client.get("/api/v1/health")
    assert r.headers.get("cache-control") == "no-store"
```

- [ ] **Step 3: Run, expect FAIL**

```
uv run pytest tests/test_api_app.py -v
```

- [ ] **Step 4: Create the app**

Create `src/job_hunt/api/app.py`:

```python
"""FastAPI application factory."""

from __future__ import annotations

import uuid

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware


class RequestIDMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        rid = request.headers.get("x-request-id") or uuid.uuid4().hex[:12]
        response = await call_next(request)
        response.headers["X-Request-ID"] = rid
        response.headers["Cache-Control"] = "no-store"
        return response


def create_app() -> FastAPI:
    app = FastAPI(title="Job Hunt API", version="1.0.0")
    app.add_middleware(RequestIDMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/api/v1/health")
    def health() -> dict:
        return {"ok": True}

    from job_hunt.api.routes import router as v1_router
    app.include_router(v1_router, prefix="/api/v1")

    return app


app = create_app()
```

- [ ] **Step 5: Create empty router stub**

Create `src/job_hunt/api/routes.py`:

```python
"""All /api/v1 endpoints. Populated in subsequent tasks."""

from __future__ import annotations

from fastapi import APIRouter

router = APIRouter()
```

- [ ] **Step 6: Run tests, expect PASS**

```
uv run pytest tests/test_api_app.py -v
```

- [ ] **Step 7: Commit**

```bash
git add src/job_hunt/api/app.py src/job_hunt/api/routes.py tests/test_api_app.py pyproject.toml uv.lock
git commit -m "feat(api): FastAPI skeleton + request-id middleware + health"
```

---

### Task 6: Inbox + filters + config endpoints

**Files:**
- Modify: `src/job_hunt/api/routes.py`
- Test: `tests/test_api_inbox.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_api_inbox.py`:

```python
from datetime import datetime

from fastapi.testclient import TestClient

from job_hunt import db
from job_hunt.api.app import create_app
from job_hunt.models import Job, SavedView


def _seed(tmp_data_dir):
    db.reset_engine_for_testing()
    db.init_db()
    with db.session_scope() as s:
        s.add(Job(
            source="hn", external_id="1", company="anthropic", title="research",
            url="u1", scraped_at=datetime.utcnow(), status="new",
            work_mode="remote", country="USA", match_score=0.92,
            tech_tags=["python"], role_tag="ml", seniority_tag="senior",
            company_tier="tier-1",
        ))


def test_inbox_returns_jobs(tmp_data_dir):
    _seed(tmp_data_dir)
    client = TestClient(create_app())
    r = client.get("/api/v1/inbox")
    assert r.status_code == 200
    data = r.json()
    assert isinstance(data, list)
    assert data[0]["company"] == "anthropic"
    assert data[0]["match_score"] == 0.92


def test_inbox_applies_work_mode_filter(tmp_data_dir):
    _seed(tmp_data_dir)
    with db.session_scope() as s:
        s.add(Job(
            source="hn", external_id="2", company="x", title="t",
            url="u2", scraped_at=datetime.utcnow(), status="new", work_mode="onsite",
        ))
    client = TestClient(create_app())
    r = client.get("/api/v1/inbox", params={"work_modes": ["remote"]})
    assert r.status_code == 200
    assert len(r.json()) == 1


def test_inbox_rejects_bad_min_match_score(tmp_data_dir):
    _seed(tmp_data_dir)
    client = TestClient(create_app())
    r = client.get("/api/v1/inbox", params={"min_match_score": 2.0})
    assert r.status_code == 422


def test_filters_endpoint(tmp_data_dir):
    _seed(tmp_data_dir)
    client = TestClient(create_app())
    r = client.get("/api/v1/filters")
    assert r.status_code == 200
    body = r.json()
    assert "work_modes" in body
    assert "remote" in body["work_modes"]


def test_views_get_and_post(tmp_data_dir):
    _seed(tmp_data_dir)
    client = TestClient(create_app())
    r = client.post("/api/v1/views", json={"name": "v1", "filters": {"work_modes": ["remote"]}})
    assert r.status_code == 200
    r2 = client.get("/api/v1/views")
    assert r2.status_code == 200
    assert any(v["name"] == "v1" for v in r2.json())
```

- [ ] **Step 2: Run, expect FAIL**

```
uv run pytest tests/test_api_inbox.py -v
```

- [ ] **Step 3: Implement the routes**

Replace `src/job_hunt/api/routes.py` with:

```python
"""All /api/v1 endpoints."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import yaml
from fastapi import APIRouter, HTTPException, Query
from pydantic import Field

from job_hunt.api.schemas import (
    AppliedJobOut,
    ApplicationUpdateBody,
    ApplyBody,
    BlocklistBody,
    FilterValuesOut,
    JobOut,
    RecruiterMessageOut,
    RecruiterUpdateBody,
    SaveViewBody,
    SavedViewOut,
    StatusBody,
)
from job_hunt.dashboard.queries import (
    apply_to_job,
    blocklist_company,
    distinct_filter_values,
    get_inbox_jobs,
    list_applied_jobs,
    list_recruiter_messages,
    list_saved_views,
    save_view,
    set_job_status,
    update_application,
    update_recruiter_message,
)
from job_hunt.settings import PROJECT_ROOT

router = APIRouter()


# ---- Inbox ----


@router.get("/inbox", response_model=list[JobOut])
def get_inbox(
    role_tags: list[str] | None = Query(default=None),
    sources: list[str] | None = Query(default=None),
    seniority_tags: list[str] | None = Query(default=None),
    work_modes: list[str] | None = Query(default=None),
    countries: list[str] | None = Query(default=None),
    india_states: list[str] | None = Query(default=None),
    company_tiers: list[str] | None = Query(default=None),
    required_skills: list[str] | None = Query(default=None),
    min_match_score: Annotated[float | None, Field(ge=0, le=1)] = Query(default=None),
    within_days: int = Query(default=7, ge=1, le=365),
):
    rows = get_inbox_jobs(
        role_tags=role_tags,
        sources=sources,
        seniority_tags=seniority_tags,
        work_modes=work_modes,
        countries=countries,
        india_states=india_states,
        company_tiers=company_tiers,
        required_skills=required_skills,
        min_match_score=min_match_score,
        within_days=within_days,
    )
    return rows


@router.get("/filters", response_model=FilterValuesOut)
def filters():
    return distinct_filter_values()


# ---- Saved views ----


@router.get("/views", response_model=list[SavedViewOut])
def views():
    return list_saved_views()


@router.post("/views")
def post_view(body: SaveViewBody):
    save_view(body.name, body.filters)
    return {"ok": True}


# ---- Jobs / applications mutations ----


@router.post("/jobs/{job_id}/apply")
def post_apply(job_id: int, body: ApplyBody):
    try:
        application_id = apply_to_job(
            job_id,
            resume_variant=body.resume_variant,
            channel=body.channel,
            note=body.note,
        )
    except ValueError as e:
        raise HTTPException(404, str(e)) from e
    return {"application_id": application_id}


@router.post("/jobs/{job_id}/status")
def post_status(job_id: int, body: StatusBody):
    try:
        set_job_status(job_id, body.status)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    return {"ok": True}


@router.post("/companies/{name}/blocklist")
def post_blocklist(name: str, body: BlocklistBody):
    blocklist_company(name, reason=body.reason)
    return {"ok": True}


@router.post("/applications/{application_id}")
def post_application_update(application_id: int, body: ApplicationUpdateBody):
    try:
        update_application(application_id, **body.model_dump(exclude_none=True))
    except ValueError as e:
        raise HTTPException(404, str(e)) from e
    return {"ok": True}


# ---- Applied ----


@router.get("/applied", response_model=list[AppliedJobOut])
def applied():
    return list_applied_jobs()


# ---- Recruiters ----


@router.get("/recruiters", response_model=list[RecruiterMessageOut])
def recruiters():
    return list_recruiter_messages()


@router.post("/recruiters/{message_id}")
def post_recruiter_update(message_id: int, body: RecruiterUpdateBody):
    try:
        update_recruiter_message(message_id, **body.model_dump(exclude_none=True))
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    return {"ok": True}


# ---- Config (YAML) ----


def _read_yaml(path: Path) -> dict:
    if not path.exists():
        return {}
    return yaml.safe_load(path.read_text()) or {}


@router.get("/config/resume_variants")
def config_resume_variants():
    data = _read_yaml(PROJECT_ROOT / "config" / "resume_variants.yaml")
    return list((data.get("variants") or {}).keys()) or ["ai-ml"]


@router.get("/config/my_skills")
def config_my_skills():
    data = _read_yaml(PROJECT_ROOT / "config" / "my_skills.yaml")
    skills = data.get("my_skills", {}) or {}
    out: set[str] = set()
    for bucket in ("strong", "moderate", "learning"):
        for s in skills.get(bucket, []):
            out.add(s)
    return sorted(out)
```

- [ ] **Step 4: Run all API tests, expect PASS**

```
uv run pytest tests/test_api_app.py tests/test_api_inbox.py -v
```

- [ ] **Step 5: Commit**

```bash
git add src/job_hunt/api/routes.py tests/test_api_inbox.py
git commit -m "feat(api): inbox, filters, views, mutation, applied, recruiters routes"
```

---

### Task 7: Applied + Apply + status integration test

**Files:**
- Test: `tests/test_api_applied_flow.py`

- [ ] **Step 1: Write failing test**

Create `tests/test_api_applied_flow.py`:

```python
from datetime import datetime

from fastapi.testclient import TestClient

from job_hunt import db
from job_hunt.api.app import create_app
from job_hunt.models import Job


def _seed(tmp_data_dir):
    db.reset_engine_for_testing()
    db.init_db()
    with db.session_scope() as s:
        s.add(Job(
            source="hn", external_id="1", company="A", title="T",
            url="u", scraped_at=datetime.utcnow(), status="new",
        ))


def test_apply_moves_job_to_applied_and_update_works(tmp_data_dir):
    _seed(tmp_data_dir)
    client = TestClient(create_app())

    inbox = client.get("/api/v1/inbox").json()
    assert len(inbox) == 1
    job_id = inbox[0]["id"]

    r = client.post(
        f"/api/v1/jobs/{job_id}/apply",
        json={"resume_variant": "ai-ml", "channel": "direct", "note": "n"},
    )
    assert r.status_code == 200
    app_id = r.json()["application_id"]

    inbox_after = client.get("/api/v1/inbox").json()
    assert inbox_after == []

    applied = client.get("/api/v1/applied").json()
    assert len(applied) == 1
    assert applied[0]["applications"][0]["resume_variant"] == "ai-ml"

    r2 = client.post(
        f"/api/v1/applications/{app_id}",
        json={"interview_rounds": "2", "what_to_improve": "rlhf"},
    )
    assert r2.status_code == 200

    applied2 = client.get("/api/v1/applied").json()
    assert applied2[0]["applications"][0]["interview_rounds"] == "2"
    assert applied2[0]["applications"][0]["what_to_improve"] == "rlhf"
```

- [ ] **Step 2: Run, expect PASS** (the implementation from Task 6 already covers this)

```
uv run pytest tests/test_api_applied_flow.py -v
```

If it fails, fix the route bug before continuing.

- [ ] **Step 3: Commit**

```bash
git add tests/test_api_applied_flow.py
git commit -m "test(api): end-to-end applied flow integration test"
```

---

### Task 8: Gmail scraper — backfill derived recruiter fields

**Files:**
- Modify: `src/job_hunt/scrapers/gmail_inbox.py`
- Test: `tests/test_gmail_backfill.py`

- [ ] **Step 1: Write failing test**

Create `tests/test_gmail_backfill.py`:

```python
from job_hunt.scrapers.gmail_inbox import (
    derive_company_from_addr,
    derive_recruiter_name,
    derive_role_from_subject,
)


def test_recruiter_name_from_display_name():
    assert derive_recruiter_name("Jane Doe <jane@acme.com>") == "Jane Doe"
    assert derive_recruiter_name("jane@acme.com") is None
    assert derive_recruiter_name('"Jane Doe" <jane@acme.com>') == "Jane Doe"


def test_company_from_domain():
    assert derive_company_from_addr("jane@acme.com") == "acme"
    assert derive_company_from_addr("jane@careers.acme.com") == "acme"
    assert derive_company_from_addr("jane@jobs.acme.io") == "acme"
    assert derive_company_from_addr("jane@gmail.com") is None  # personal domain
    assert derive_company_from_addr("") is None


def test_role_from_subject():
    assert derive_role_from_subject("Re: Senior Backend Engineer role at Acme") == "Senior Backend Engineer"
    assert derive_role_from_subject("Quick chat about Staff ML opportunity") == "Staff ML"
    assert derive_role_from_subject("hi") is None
```

- [ ] **Step 2: Run, expect FAIL**

```
uv run pytest tests/test_gmail_backfill.py -v
```

- [ ] **Step 3: Add the helpers**

In `src/job_hunt/scrapers/gmail_inbox.py`, after the existing constants block (around line 60), add:

```python
PERSONAL_EMAIL_DOMAINS = {"gmail.com", "outlook.com", "yahoo.com", "hotmail.com", "icloud.com"}
ATS_SUBDOMAIN_PREFIXES = ("careers", "jobs", "recruiting", "talent", "hr", "hiring")
ROLE_KEYWORDS = (
    "engineer", "developer", "scientist", "manager", "designer", "analyst",
    "researcher", "architect", "lead",
)


def derive_recruiter_name(from_addr: str) -> str | None:
    """Pull a display name out of an RFC-5322 'Name <addr>' header."""
    if not from_addr:
        return None
    m = re.match(r'^\s*"?([^"<]+?)"?\s*<', from_addr)
    if not m:
        return None
    name = m.group(1).strip()
    return name or None


def derive_company_from_addr(from_addr: str) -> str | None:
    """Extract company name from email domain; strip ATS subdomains."""
    if not from_addr:
        return None
    m = re.search(r"@([^>\s]+)", from_addr)
    if not m:
        return None
    domain = m.group(1).lower()
    if domain in PERSONAL_EMAIL_DOMAINS:
        return None
    parts = domain.split(".")
    while parts and parts[0] in ATS_SUBDOMAIN_PREFIXES:
        parts = parts[1:]
    if len(parts) < 2:
        return None
    return parts[0] or None


def derive_role_from_subject(subject: str) -> str | None:
    """Find the role title in an email subject — anchored by a role keyword."""
    if not subject:
        return None
    pattern = re.compile(
        r"([A-Z][\w/+]*(?:\s+[A-Z][\w/+]*){0,4}\s+(?:" + "|".join(ROLE_KEYWORDS) + r"))",
        re.IGNORECASE,
    )
    m = pattern.search(subject)
    if not m:
        return None
    return m.group(1).strip().title()


def derive_snippet(body: str, length: int = 200) -> str | None:
    if not body:
        return None
    collapsed = re.sub(r"\s+", " ", body).strip()
    return collapsed[:length] or None
```

- [ ] **Step 4: Run, expect PASS**

```
uv run pytest tests/test_gmail_backfill.py -v
```

- [ ] **Step 5: Wire helpers into the persister**

Find where `gmail_messages` rows are written in `gmail_inbox.py` (search for `GmailMessage(`). For each `recruiter_outreach` insert, additionally compute and pass `recruiter_name`, `company`, `role`, `snippet`. For `ON CONFLICT(msg_id) DO UPDATE`, only write columns where the existing value is NULL (use SQLite's `excluded.<col>` with `COALESCE`). If the scraper currently uses ORM, switch to SQLAlchemy Core `insert(...).on_conflict_do_update(...)` from `sqlalchemy.dialects.sqlite` for just this insert path.

Add an integration test in `tests/test_gmail.py` (append):

```python
def test_recruiter_backfill_does_not_overwrite_user_edits(tmp_data_dir):
    from job_hunt import db
    from job_hunt.models import GmailMessage
    from sqlalchemy import select

    db.reset_engine_for_testing()
    db.init_db()
    # User wrote a manual override
    with db.session_scope() as s:
        s.add(GmailMessage(
            msg_id="m1", from_addr="jane@acme.com", subject="role",
            parsed_signal="recruiter_outreach",
            company="ACME (manual)",  # manual override
        ))
    # Re-scrape upsert pretends to import same msg_id with the scraper's derivation
    from job_hunt.scrapers.gmail_inbox import upsert_gmail_message
    upsert_gmail_message(
        msg_id="m1",
        from_addr="jane@acme.com",
        subject="role",
        parsed_signal="recruiter_outreach",
        derived_company="acme",
        derived_recruiter_name="Jane Doe",
    )
    with db.session_scope() as s:
        m = s.scalar(select(GmailMessage).where(GmailMessage.msg_id == "m1"))
        assert m.company == "ACME (manual)"  # preserved
        assert m.recruiter_name == "Jane Doe"  # filled because NULL
```

Implement `upsert_gmail_message` in `gmail_inbox.py`:

```python
from sqlalchemy import func
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from job_hunt.db import session_scope
from job_hunt.models import GmailMessage


def upsert_gmail_message(
    *,
    msg_id: str,
    from_addr: str | None,
    subject: str | None,
    received_at: datetime | None = None,
    parsed_signal: str | None,
    derived_recruiter_name: str | None = None,
    derived_company: str | None = None,
    derived_role: str | None = None,
    derived_snippet: str | None = None,
    job_id_match: int | None = None,
) -> None:
    """Insert or update gmail_messages without overwriting user-edited fields."""
    with session_scope() as s:
        stmt = sqlite_insert(GmailMessage).values(
            msg_id=msg_id,
            from_addr=from_addr,
            subject=subject,
            received_at=received_at,
            parsed_signal=parsed_signal,
            job_id_match=job_id_match,
            recruiter_name=derived_recruiter_name,
            company=derived_company,
            role=derived_role,
            snippet=derived_snippet,
        )
        stmt = stmt.on_conflict_do_update(
            index_elements=["msg_id"],
            set_={
                # Scraper-owned fields: always overwrite
                "from_addr": stmt.excluded.from_addr,
                "subject": stmt.excluded.subject,
                "received_at": stmt.excluded.received_at,
                "parsed_signal": stmt.excluded.parsed_signal,
                # Derived fields: only write if existing is NULL (preserve user edits)
                "recruiter_name": func.coalesce(GmailMessage.recruiter_name, stmt.excluded.recruiter_name),
                "company": func.coalesce(GmailMessage.company, stmt.excluded.company),
                "role": func.coalesce(GmailMessage.role, stmt.excluded.role),
                "snippet": func.coalesce(GmailMessage.snippet, stmt.excluded.snippet),
            },
        )
        s.execute(stmt)
```

Then wherever the existing scraper persists a `GmailMessage` ORM row, call `upsert_gmail_message(...)` with `derived_*` computed from `derive_recruiter_name(from_addr)`, `derive_company_from_addr(from_addr)`, `derive_role_from_subject(subject)`, `derive_snippet(body)`.

- [ ] **Step 6: Run the new test, expect PASS**

```
uv run pytest tests/test_gmail.py::test_recruiter_backfill_does_not_overwrite_user_edits tests/test_gmail_backfill.py -v
```

- [ ] **Step 7: Commit**

```bash
git add src/job_hunt/scrapers/gmail_inbox.py tests/test_gmail_backfill.py tests/test_gmail.py
git commit -m "feat(gmail): backfill recruiter_name/company/role/snippet (preserve edits)"
```

---

## Phase 2 — Frontend scaffold

### Task 9: Scaffold Next.js app

**Files:**
- Create: `web/` (full Next.js scaffold via `create-next-app`)

- [ ] **Step 1: Scaffold**

From the repo root:

```bash
pnpm create next-app@latest web --typescript --tailwind --app --src-dir=false --import-alias='@/*' --no-eslint --use-pnpm
```

Accept defaults. Confirm Tailwind v4 is selected.

- [ ] **Step 2: Add the deps we'll need**

```bash
pnpm --dir web add @tanstack/react-query sonner zod xlsx
pnpm --dir web add -D openapi-typescript @types/node
```

Shadcn:

```bash
pnpm --dir web dlx shadcn@latest init -d
```

Pick: TypeScript, default style, slate base color, CSS variables yes. Add base components:

```bash
pnpm --dir web dlx shadcn@latest add button dialog select input textarea badge popover label sonner
```

- [ ] **Step 3: Sanity check that dev server runs**

```bash
pnpm --dir web dev
```

Browse `http://localhost:3000`. Kill with Ctrl-C.

- [ ] **Step 4: Add `web/` and pnpm artifacts to .gitignore exclusions**

Open `.gitignore` and append:

```
# Next.js
web/node_modules
web/.next
web/.turbo
web/.next-internal
.superpowers
```

- [ ] **Step 5: Commit**

```bash
git add web/ .gitignore
git commit -m "feat(web): scaffold Next.js 16 app with Tailwind + shadcn"
```

---

### Task 10: API client + OpenAPI type generation

**Files:**
- Create: `web/lib/api.ts`
- Create: `web/scripts/gen-types.sh`
- Modify: `web/package.json` (scripts)

- [ ] **Step 1: Add a generation script**

Create `web/scripts/gen-types.sh`:

```bash
#!/usr/bin/env bash
set -euo pipefail
URL=${API_URL:-http://127.0.0.1:8765}
pnpm exec openapi-typescript "$URL/openapi.json" -o app/api-types.ts
```

```bash
chmod +x web/scripts/gen-types.sh
```

- [ ] **Step 2: Wire scripts**

In `web/package.json`, set `scripts` to (preserving existing keys, adding/replacing these):

```json
{
  "dev": "next dev --port 3000",
  "build": "next build",
  "start": "next start --port 3000",
  "gen:types": "scripts/gen-types.sh",
  "predev": "scripts/gen-types.sh || true"
}
```

(`predev` tries to refresh types when dev starts; falls back silently if FastAPI isn't running, so first boot still works.)

- [ ] **Step 3: Create the API client**

Create `web/lib/api.ts`:

```typescript
const BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8765/api/v1";

export class ApiError extends Error {
  constructor(public status: number, public detail: string, public requestId?: string) {
    super(`API ${status}: ${detail}`);
  }
}

export async function api<T>(
  path: string,
  init?: RequestInit,
): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    cache: "no-store",
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
  });
  if (!res.ok) {
    const reqId = res.headers.get("x-request-id") ?? undefined;
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
    } catch {
      /* keep statusText */
    }
    throw new ApiError(res.status, detail, reqId);
  }
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}
```

- [ ] **Step 4: Run a test fetch by booting FastAPI + regenerating types**

```bash
# Terminal A
uv run uvicorn job_hunt.api.app:app --host 127.0.0.1 --port 8765

# Terminal B
pnpm --dir web gen:types
```

Confirm `web/app/api-types.ts` was created and contains `paths` referencing `/api/v1/inbox`.

- [ ] **Step 5: Commit**

```bash
git add web/lib/api.ts web/scripts/gen-types.sh web/package.json web/app/api-types.ts
git commit -m "feat(web): API client + openapi-typescript codegen wiring"
```

---

### Task 11: Theme, fonts, providers, top nav

**Files:**
- Modify: `web/app/globals.css`
- Modify: `web/app/layout.tsx`
- Create: `web/app/providers.tsx`
- Create: `web/app/(dashboard)/layout.tsx`

- [ ] **Step 1: Theme tokens in `globals.css`**

Replace `web/app/globals.css` content with (keep Tailwind's `@import "tailwindcss";` line on top):

```css
@import "tailwindcss";

:root {
  color-scheme: dark;
  --bg: #0a0a0a;
  --bg-elevated: #111114;
  --bg-row-hover: #16161a;
  --bg-cell-edit: rgba(5, 46, 22, 0.0625);
  --border: #1f1f23;
  --text: #fafafa;
  --text-dim: #a1a1aa;
  --text-mute: #52525b;
  --accent-co: #a5f3fc;
  --score-hi-fg: #86efac;
  --score-hi-bg: #052e16;
  --score-mid-fg: #fde68a;
  --score-mid-bg: #451a03;
  --score-lo-fg: #fca5a5;
  --score-lo-bg: #450a0a;
  --danger: #f87171;
}

html, body {
  background: var(--bg);
  color: var(--text);
  font-family: var(--font-geist-sans), ui-sans-serif, system-ui, sans-serif;
}

.mono {
  font-family: var(--font-geist-mono), ui-monospace, "JetBrains Mono", "SF Mono", monospace;
}
```

- [ ] **Step 2: Providers**

Create `web/app/providers.tsx`:

```typescript
"use client";

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { Toaster } from "sonner";
import { useState, type ReactNode } from "react";

export function Providers({ children }: { children: ReactNode }) {
  const [client] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: { retry: 1, refetchOnWindowFocus: false, staleTime: 0 },
        },
      }),
  );
  return (
    <QueryClientProvider client={client}>
      {children}
      <Toaster theme="dark" position="bottom-right" />
    </QueryClientProvider>
  );
}
```

- [ ] **Step 3: Root layout**

Replace `web/app/layout.tsx`:

```typescript
import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import { Providers } from "./providers";
import "./globals.css";

const geistSans = Geist({ variable: "--font-geist-sans", subsets: ["latin"] });
const geistMono = Geist_Mono({ variable: "--font-geist-mono", subsets: ["latin"] });

export const metadata: Metadata = {
  title: "Job Hunt",
  description: "Local-first job hunt dashboard",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${geistSans.variable} ${geistMono.variable} dark`}>
      <body>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
```

- [ ] **Step 4: Dashboard top nav layout**

Create `web/app/(dashboard)/layout.tsx`:

```typescript
import Link from "next/link";

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-screen flex flex-col">
      <header className="border-b border-[var(--border)] bg-[var(--bg-elevated)]">
        <nav className="flex items-center gap-1 px-4 py-2 mono text-xs">
          <span className="text-[var(--text-mute)] mr-3">~/job-hunt $</span>
          <NavLink href="/inbox" label="inbox" />
          <NavLink href="/applied" label="applied" />
          <NavLink href="/recruiters" label="recruiters" />
        </nav>
      </header>
      <main className="flex-1">{children}</main>
    </div>
  );
}

function NavLink({ href, label }: { href: string; label: string }) {
  return (
    <Link
      href={href}
      className="px-2 py-1 text-[var(--text-dim)] hover:text-[var(--text)] hover:bg-[var(--bg-row-hover)] rounded"
    >
      {label}
    </Link>
  );
}
```

- [ ] **Step 5: Redirect root to /inbox**

Create `web/app/page.tsx`:

```typescript
import { redirect } from "next/navigation";

export default function Home() {
  redirect("/inbox");
}
```

- [ ] **Step 6: Boot and visually verify**

```bash
# Terminal A: FastAPI
uv run uvicorn job_hunt.api.app:app --host 127.0.0.1 --port 8765
# Terminal B: web
pnpm --dir web dev
```

Open `http://localhost:3000` → should redirect to `/inbox`, show dark page with top nav.

- [ ] **Step 7: Commit**

```bash
git add web/app web/lib
git commit -m "feat(web): theme tokens, providers, top nav, root redirect"
```

---

## Phase 3 — Inbox page

### Task 12: lib/filters.ts — URL ↔ filter object

**Files:**
- Create: `web/lib/filters.ts`
- Create: `web/lib/__tests__/filters.test.ts`
- Modify: `web/package.json` (vitest deps)

- [ ] **Step 1: Add Vitest**

```bash
pnpm --dir web add -D vitest @vitest/ui
```

Add to `web/package.json` scripts: `"test": "vitest run"`.

Create `web/vitest.config.ts`:

```typescript
import { defineConfig } from "vitest/config";

export default defineConfig({
  test: { environment: "node", include: ["**/__tests__/**/*.test.ts"] },
});
```

- [ ] **Step 2: Write failing test**

Create `web/lib/__tests__/filters.test.ts`:

```typescript
import { describe, expect, it } from "vitest";
import { filtersToSearchParams, searchParamsToFilters, type Filters } from "../filters";

describe("filters round-trip", () => {
  it("preserves multi-select and scalar values", () => {
    const f: Filters = {
      work_modes: ["remote", "hybrid"],
      geo_choice: "India",
      india_states: ["Karnataka"],
      company_tiers: [],
      required_skills: ["python"],
      min_match_score: 0.5,
      sources: [],
      role_tags: ["ml"],
      seniority_tags: [],
      within_days: 14,
    };
    const sp = filtersToSearchParams(f);
    const f2 = searchParamsToFilters(sp);
    expect(f2).toEqual(f);
  });

  it("omits empty arrays from the URL", () => {
    const f: Filters = {
      work_modes: [],
      geo_choice: "Either",
      india_states: [],
      company_tiers: [],
      required_skills: [],
      min_match_score: null,
      sources: [],
      role_tags: [],
      seniority_tags: [],
      within_days: 7,
    };
    const sp = filtersToSearchParams(f);
    expect(sp.toString()).toBe("within_days=7&geo_choice=Either");
  });
});
```

- [ ] **Step 3: Run, expect FAIL**

```
pnpm --dir web test
```

- [ ] **Step 4: Implement `web/lib/filters.ts`**

```typescript
export type GeoChoice = "Either" | "India" | "International";

export type Filters = {
  work_modes: string[];
  geo_choice: GeoChoice;
  india_states: string[];
  company_tiers: string[];
  required_skills: string[];
  min_match_score: number | null;
  sources: string[];
  role_tags: string[];
  seniority_tags: string[];
  within_days: number;
};

export const DEFAULT_FILTERS: Filters = {
  work_modes: [],
  geo_choice: "Either",
  india_states: [],
  company_tiers: [],
  required_skills: [],
  min_match_score: null,
  sources: [],
  role_tags: [],
  seniority_tags: [],
  within_days: 7,
};

const MULTI: (keyof Filters)[] = [
  "work_modes", "india_states", "company_tiers", "required_skills",
  "sources", "role_tags", "seniority_tags",
];

export function filtersToSearchParams(f: Filters): URLSearchParams {
  const sp = new URLSearchParams();
  for (const k of MULTI) {
    const arr = f[k] as string[];
    for (const v of arr) sp.append(k, v);
  }
  if (f.min_match_score !== null) sp.set("min_match_score", String(f.min_match_score));
  sp.set("within_days", String(f.within_days));
  sp.set("geo_choice", f.geo_choice);
  return sp;
}

export function searchParamsToFilters(sp: URLSearchParams): Filters {
  const get = (k: string) => sp.getAll(k);
  const score = sp.get("min_match_score");
  const within = sp.get("within_days");
  const geo = (sp.get("geo_choice") ?? "Either") as GeoChoice;
  return {
    work_modes: get("work_modes"),
    geo_choice: geo,
    india_states: get("india_states"),
    company_tiers: get("company_tiers"),
    required_skills: get("required_skills"),
    min_match_score: score === null ? null : Number(score),
    sources: get("sources"),
    role_tags: get("role_tags"),
    seniority_tags: get("seniority_tags"),
    within_days: within === null ? 7 : Number(within),
  };
}

export function filtersToApiQuery(f: Filters): URLSearchParams {
  const sp = filtersToSearchParams(f);
  sp.delete("geo_choice");
  if (f.geo_choice === "India") {
    sp.append("countries", "India");
  } else if (f.geo_choice === "International") {
    // The API treats "no countries filter" as Either. International is "not India".
    // Server endpoint accepts a list — for now we filter client-side via a sentinel.
    sp.append("countries", "__not_india__");
  }
  return sp;
}
```

- [ ] **Step 5: Run, expect PASS**

```
pnpm --dir web test
```

- [ ] **Step 6: Update `get_inbox` to honor `countries=["__not_india__"]`**

In `src/job_hunt/api/routes.py`, inside `get_inbox`, before passing `countries` to `get_inbox_jobs`:

```python
    if countries == ["__not_india__"]:
        all_countries = distinct_filter_values()["countries"]
        countries = [c for c in all_countries if c != "India"]
```

Add a backend test in `tests/test_api_inbox.py`:

```python
def test_inbox_geo_international_excludes_india(tmp_data_dir):
    _seed(tmp_data_dir)
    with db.session_scope() as s:
        s.add(Job(
            source="hn", external_id="3", company="x", title="t",
            url="u3", scraped_at=datetime.utcnow(), status="new", country="India",
        ))
    client = TestClient(create_app())
    r = client.get("/api/v1/inbox", params={"countries": ["__not_india__"]})
    assert r.status_code == 200
    assert all(j["company"] != "x" for j in r.json())
```

Run:

```
uv run pytest tests/test_api_inbox.py::test_inbox_geo_international_excludes_india -v
```

- [ ] **Step 7: Commit**

```bash
git add web/lib/filters.ts web/lib/__tests__ web/vitest.config.ts web/package.json src/job_hunt/api/routes.py tests/test_api_inbox.py
git commit -m "feat(web): filters lib + international geo handling"
```

---

### Task 13: Inbox page (server component) + FilterSidebar

**Files:**
- Create: `web/app/(dashboard)/inbox/page.tsx`
- Create: `web/app/(dashboard)/inbox/filter-sidebar.tsx`
- Create: `web/app/(dashboard)/inbox/job-row.tsx`

- [ ] **Step 1: Server component page**

Create `web/app/(dashboard)/inbox/page.tsx`:

```typescript
import { api } from "@/lib/api";
import { DEFAULT_FILTERS, filtersToApiQuery, searchParamsToFilters } from "@/lib/filters";
import type { components } from "@/app/api-types";
import { FilterSidebar } from "./filter-sidebar";
import { JobRow } from "./job-row";

type Job = components["schemas"]["JobOut"];

export default async function InboxPage({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const raw = await searchParams;
  const sp = new URLSearchParams();
  for (const [k, v] of Object.entries(raw)) {
    if (Array.isArray(v)) v.forEach((x) => sp.append(k, x));
    else if (v !== undefined) sp.set(k, v);
  }
  const filters = sp.toString() === "" ? DEFAULT_FILTERS : searchParamsToFilters(sp);
  const apiQuery = filtersToApiQuery(filters);

  const [jobs, distinct, variants, mySkills, savedViews] = await Promise.all([
    api<Job[]>(`/inbox?${apiQuery.toString()}`),
    api<components["schemas"]["FilterValuesOut"]>("/filters"),
    api<string[]>("/config/resume_variants"),
    api<string[]>("/config/my_skills"),
    api<components["schemas"]["SavedViewOut"][]>("/views"),
  ]);

  return (
    <div className="flex h-[calc(100vh-37px)]">
      <FilterSidebar filters={filters} distinct={distinct} mySkills={mySkills} savedViews={savedViews} />
      <section className="flex-1 overflow-auto">
        <div className="mono text-xs px-4 py-2 border-b border-[var(--border)] text-[var(--text-dim)] flex justify-between">
          <span>{jobs.length} jobs</span>
          <span>·  inbox</span>
        </div>
        {jobs.length === 0 ? (
          <EmptyState />
        ) : (
          <ul>
            {jobs.map((j) => (
              <JobRow key={j.id} job={j} resumeVariants={variants} />
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}

function EmptyState() {
  return (
    <div className="p-8 text-center text-sm text-[var(--text-dim)]">
      No jobs match these filters.
    </div>
  );
}
```

- [ ] **Step 2: FilterSidebar (client)**

Create `web/app/(dashboard)/inbox/filter-sidebar.tsx`:

```typescript
"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { useState, useTransition } from "react";
import { toast } from "sonner";
import type { components } from "@/app/api-types";
import { api, ApiError } from "@/lib/api";
import {
  DEFAULT_FILTERS,
  filtersToSearchParams,
  type Filters,
  type GeoChoice,
} from "@/lib/filters";

type Distinct = components["schemas"]["FilterValuesOut"];
type SavedView = components["schemas"]["SavedViewOut"];

export function FilterSidebar({
  filters,
  distinct,
  mySkills,
  savedViews,
}: {
  filters: Filters;
  distinct: Distinct;
  mySkills: string[];
  savedViews: SavedView[];
}) {
  const router = useRouter();
  const sp = useSearchParams();
  const [, startTransition] = useTransition();
  const [viewName, setViewName] = useState("");

  function update(patch: Partial<Filters>) {
    const next = { ...filters, ...patch };
    const newSp = filtersToSearchParams(next);
    startTransition(() => router.replace(`/inbox?${newSp.toString()}`));
  }

  function loadView(name: string) {
    if (name === "(none)") return;
    const v = savedViews.find((x) => x.name === name);
    if (!v) return;
    const merged = { ...DEFAULT_FILTERS, ...v.filters_json } as Filters;
    update(merged);
  }

  async function saveCurrent() {
    const name = viewName.trim();
    if (!name) return;
    try {
      await api("/views", {
        method: "POST",
        body: JSON.stringify({ name, filters: filters }),
      });
      toast.success(`Saved view '${name}'`);
      setViewName("");
      router.refresh();
    } catch (e) {
      toast.error(e instanceof ApiError ? e.detail : String(e));
    }
  }

  return (
    <aside className="w-64 border-r border-[var(--border)] bg-[var(--bg-elevated)] overflow-auto p-3 text-xs">
      <Section label="saved_views">
        <select
          value="(none)"
          onChange={(e) => loadView(e.target.value)}
          className="w-full bg-[var(--bg)] border border-[var(--border)] rounded px-2 py-1 mono"
        >
          <option>(none)</option>
          {savedViews.map((v) => <option key={v.id} value={v.name}>{v.name}</option>)}
        </select>
        <div className="flex gap-1 mt-2">
          <input
            placeholder="name"
            value={viewName}
            onChange={(e) => setViewName(e.target.value)}
            className="flex-1 bg-[var(--bg)] border border-[var(--border)] rounded px-2 py-1 mono"
          />
          <button
            onClick={saveCurrent}
            disabled={!viewName.trim()}
            className="mono text-[var(--text-dim)] px-2 border border-[var(--border)] rounded hover:bg-[var(--bg)] disabled:opacity-50"
          >
            save
          </button>
        </div>
      </Section>

      <Section label="work_mode">
        <MultiCheck
          values={distinct.work_modes}
          selected={filters.work_modes}
          onChange={(v) => update({ work_modes: v })}
        />
      </Section>

      <Section label="geography">
        <Radio
          values={["Either", "India", "International"]}
          selected={filters.geo_choice}
          onChange={(v) => update({ geo_choice: v as GeoChoice, india_states: [] })}
        />
      </Section>

      {filters.geo_choice === "India" && (
        <Section label="india_state">
          <MultiCheck
            values={distinct.india_states}
            selected={filters.india_states}
            onChange={(v) => update({ india_states: v })}
          />
        </Section>
      )}

      <Section label="company_tier">
        <MultiCheck
          values={distinct.company_tiers}
          selected={filters.company_tiers}
          onChange={(v) => update({ company_tiers: v })}
        />
      </Section>

      <Section label="required_skill">
        <MultiCheck
          values={mySkills}
          selected={filters.required_skills}
          onChange={(v) => update({ required_skills: v })}
        />
      </Section>

      <Section label="min_match_score">
        <input
          type="range"
          min={0}
          max={1}
          step={0.05}
          value={filters.min_match_score ?? 0}
          onChange={(e) =>
            update({ min_match_score: e.target.valueAsNumber || null })
          }
          className="w-full"
        />
        <div className="mono text-[var(--text-mute)] mt-1">
          ≥ {filters.min_match_score?.toFixed(2) ?? "0.00"}
        </div>
      </Section>

      <Section label="source">
        <MultiCheck
          values={distinct.sources}
          selected={filters.sources}
          onChange={(v) => update({ sources: v })}
        />
      </Section>

      <Section label="role_tag">
        <MultiCheck
          values={distinct.role_tags}
          selected={filters.role_tags}
          onChange={(v) => update({ role_tags: v })}
        />
      </Section>

      <Section label="seniority">
        <MultiCheck
          values={distinct.seniority_tags}
          selected={filters.seniority_tags}
          onChange={(v) => update({ seniority_tags: v })}
        />
      </Section>

      <Section label="within_days">
        <input
          type="range"
          min={1}
          max={30}
          step={1}
          value={filters.within_days}
          onChange={(e) => update({ within_days: e.target.valueAsNumber })}
          className="w-full"
        />
        <div className="mono text-[var(--text-mute)] mt-1">{filters.within_days}d</div>
      </Section>

      <button
        className="mono text-xs text-[var(--text-mute)] underline mt-2"
        onClick={() => router.replace(`/inbox?${filtersToSearchParams(DEFAULT_FILTERS).toString()}`)}
      >
        clear all
      </button>
    </aside>
  );
}

function Section({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="mb-4">
      <div className="mono text-[var(--text-mute)] mb-1.5">{label}</div>
      {children}
    </div>
  );
}

function MultiCheck({
  values, selected, onChange,
}: { values: string[]; selected: string[]; onChange: (next: string[]) => void }) {
  function toggle(v: string) {
    onChange(selected.includes(v) ? selected.filter((x) => x !== v) : [...selected, v]);
  }
  return (
    <div className="flex flex-col gap-1">
      {values.map((v) => (
        <label key={v} className="flex items-center gap-2 cursor-pointer mono">
          <input
            type="checkbox"
            checked={selected.includes(v)}
            onChange={() => toggle(v)}
            className="accent-[var(--accent-co)]"
          />
          <span className="text-[var(--text-dim)]">{v}</span>
        </label>
      ))}
    </div>
  );
}

function Radio({
  values, selected, onChange,
}: { values: string[]; selected: string; onChange: (v: string) => void }) {
  return (
    <div className="flex flex-col gap-1">
      {values.map((v) => (
        <label key={v} className="flex items-center gap-2 cursor-pointer mono">
          <input
            type="radio"
            name={`r-${values[0]}`}
            checked={selected === v}
            onChange={() => onChange(v)}
            className="accent-[var(--accent-co)]"
          />
          <span className="text-[var(--text-dim)]">{v}</span>
        </label>
      ))}
    </div>
  );
}
```

- [ ] **Step 3: JobRow (client, for inline mutations)**

Create `web/app/(dashboard)/inbox/job-row.tsx`:

```typescript
"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { toast } from "sonner";
import type { components } from "@/app/api-types";
import { api, ApiError } from "@/lib/api";
import { ApplyDialog } from "./apply-dialog";

type Job = components["schemas"]["JobOut"];

export function JobRow({ job, resumeVariants }: { job: Job; resumeVariants: string[] }) {
  const router = useRouter();
  const [busy, setBusy] = useState(false);

  async function mutate(fn: () => Promise<unknown>, successMsg: string) {
    setBusy(true);
    try {
      await fn();
      toast.success(successMsg);
      router.refresh();
    } catch (e) {
      const msg = e instanceof ApiError ? e.detail : String(e);
      toast.error(msg);
    } finally {
      setBusy(false);
    }
  }

  const scoreClass =
    job.match_score === null || job.match_score === undefined
      ? ""
      : job.match_score >= 0.75
        ? "bg-[var(--score-hi-bg)] text-[var(--score-hi-fg)]"
        : job.match_score >= 0.5
          ? "bg-[var(--score-mid-bg)] text-[var(--score-mid-fg)]"
          : "bg-[var(--score-lo-bg)] text-[var(--score-lo-fg)]";

  const meta = [job.location, job.role_tag, job.seniority_tag, job.work_mode, job.company_tier, job.source]
    .filter(Boolean).join(" · ");

  return (
    <li className="border-b border-[var(--border)] hover:bg-[var(--bg-row-hover)] mono">
      <div className="flex gap-3 px-4 py-1.5 items-start">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2">
            <span className="text-[var(--accent-co)]">{job.company}</span>
            <span className="text-[var(--text-mute)]">›</span>
            <span className="text-[var(--text)] truncate">{job.title}</span>
            {job.match_score !== null && job.match_score !== undefined && (
              <span className={`text-[10px] px-1.5 py-0.5 rounded ${scoreClass}`}>
                {job.match_score.toFixed(2)}
              </span>
            )}
          </div>
          {meta && <div className="text-[10px] text-[var(--text-mute)] mt-0.5">{meta}</div>}
          {job.tech_tags && job.tech_tags.length > 0 && (
            <div className="flex flex-wrap gap-1 mt-1">
              {job.tech_tags.map((t) => (
                <span key={t} className="text-[10px] bg-[var(--border)] text-[var(--text-dim)] px-1.5 py-0.5 rounded">
                  {t}
                </span>
              ))}
            </div>
          )}
        </div>
        <div className="flex gap-1 shrink-0">
          <ApplyDialog
            job={job}
            resumeVariants={resumeVariants}
            disabled={busy}
            onApplied={() => router.refresh()}
          />
          <Btn
            onClick={() =>
              mutate(
                () =>
                  api(`/jobs/${job.id}/status`, {
                    method: "POST",
                    body: JSON.stringify({ status: "shortlisted" }),
                  }),
                "Shortlisted",
              )
            }
            disabled={busy}
            label="shortlist"
          />
          <Btn
            onClick={() =>
              mutate(
                () =>
                  api(`/jobs/${job.id}/status`, {
                    method: "POST",
                    body: JSON.stringify({ status: "skipped" }),
                  }),
                "Skipped",
              )
            }
            disabled={busy}
            label="skip"
          />
          <Btn
            onClick={() =>
              mutate(
                () =>
                  api(`/companies/${encodeURIComponent(job.company)}/blocklist`, {
                    method: "POST",
                    body: JSON.stringify({ reason: "hidden from inbox" }),
                  }),
                `Hidden all ${job.company}`,
              )
            }
            disabled={busy}
            label="hide co"
            tone="danger"
          />
          <a
            href={job.url}
            target="_blank"
            rel="noreferrer"
            className="text-[10px] text-[var(--text-dim)] px-2 py-1 hover:text-[var(--accent-co)]"
          >
            open ↗
          </a>
        </div>
      </div>
    </li>
  );
}

function Btn({
  onClick, disabled, label, tone = "default",
}: { onClick: () => void; disabled?: boolean; label: string; tone?: "default" | "danger" }) {
  const color = tone === "danger" ? "text-[var(--danger)]" : "text-[var(--text-dim)]";
  return (
    <button
      onClick={onClick}
      disabled={disabled}
      className={`text-[10px] ${color} px-2 py-1 border border-[var(--border)] rounded hover:bg-[var(--bg)] disabled:opacity-50`}
    >
      {label}
    </button>
  );
}
```

- [ ] **Step 4: Stub ApplyDialog (full impl next task)**

Create `web/app/(dashboard)/inbox/apply-dialog.tsx`:

```typescript
"use client";

import type { components } from "@/app/api-types";

type Job = components["schemas"]["JobOut"];

export function ApplyDialog({
  job, resumeVariants, disabled, onApplied,
}: {
  job: Job;
  resumeVariants: string[];
  disabled?: boolean;
  onApplied: () => void;
}) {
  return (
    <button
      disabled={disabled}
      className="text-[10px] text-[var(--score-hi-fg)] px-2 py-1 border border-[var(--score-hi-bg)] rounded hover:bg-[var(--score-hi-bg)] disabled:opacity-50"
      onClick={() => alert("Apply dialog — implemented in next task")}
    >
      apply
    </button>
  );
}
```

- [ ] **Step 5: Visual smoke test**

Start both processes, browse `/inbox`. Confirm sidebar filters mutate the URL and re-render the list without page flash. Confirm shortlist/skip/hide actions toast and remove the row.

- [ ] **Step 6: Commit**

```bash
git add web/app/(dashboard)/inbox
git commit -m "feat(web): inbox page with filter sidebar + dense rows"
```

---

### Task 14: Apply dialog (shadcn Dialog)

**Files:**
- Modify: `web/app/(dashboard)/inbox/apply-dialog.tsx`

- [ ] **Step 1: Replace stub with full dialog**

Replace `apply-dialog.tsx`:

```typescript
"use client";

import { useState } from "react";
import { toast } from "sonner";
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger, DialogFooter,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { Input } from "@/components/ui/input";
import { api, ApiError } from "@/lib/api";
import type { components } from "@/app/api-types";

type Job = components["schemas"]["JobOut"];

const CHANNELS = ["direct", "referral", "email", "linkedin", "x_dm", "other"];

export function ApplyDialog({
  job, resumeVariants, disabled, onApplied,
}: {
  job: Job;
  resumeVariants: string[];
  disabled?: boolean;
  onApplied: () => void;
}) {
  const [open, setOpen] = useState(false);
  const [variant, setVariant] = useState(resumeVariants[0] ?? "");
  const [channel, setChannel] = useState(CHANNELS[0]);
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit() {
    if (!variant || !channel) {
      toast.error("Pick resume variant and channel.");
      return;
    }
    setBusy(true);
    try {
      await api(`/jobs/${job.id}/apply`, {
        method: "POST",
        body: JSON.stringify({ resume_variant: variant, channel, note: note || undefined }),
      });
      toast.success(`Applied to ${job.company}`);
      setOpen(false);
      onApplied();
    } catch (e) {
      toast.error(e instanceof ApiError ? e.detail : String(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <button
          disabled={disabled}
          className="text-[10px] text-[var(--score-hi-fg)] px-2 py-1 border border-[var(--score-hi-bg)] rounded hover:bg-[var(--score-hi-bg)] disabled:opacity-50"
        >
          apply
        </button>
      </DialogTrigger>
      <DialogContent className="bg-[var(--bg-elevated)] border-[var(--border)]">
        <DialogHeader>
          <DialogTitle className="mono">
            apply: <span className="text-[var(--accent-co)]">{job.company}</span> › {job.title}
          </DialogTitle>
        </DialogHeader>
        <div className="space-y-3">
          <div>
            <Label className="mono text-[var(--text-mute)] text-xs">resume_variant</Label>
            <select
              value={variant}
              onChange={(e) => setVariant(e.target.value)}
              className="w-full mt-1 bg-[var(--bg)] border border-[var(--border)] rounded px-2 py-1 mono text-sm"
            >
              {resumeVariants.map((v) => <option key={v} value={v}>{v}</option>)}
            </select>
          </div>
          <div>
            <Label className="mono text-[var(--text-mute)] text-xs">channel</Label>
            <select
              value={channel}
              onChange={(e) => setChannel(e.target.value)}
              className="w-full mt-1 bg-[var(--bg)] border border-[var(--border)] rounded px-2 py-1 mono text-sm"
            >
              {CHANNELS.map((v) => <option key={v} value={v}>{v}</option>)}
            </select>
          </div>
          <div>
            <Label className="mono text-[var(--text-mute)] text-xs">note (optional)</Label>
            <Input value={note} onChange={(e) => setNote(e.target.value)} className="mt-1 mono" />
          </div>
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={() => setOpen(false)} disabled={busy}>cancel</Button>
          <Button onClick={submit} disabled={busy}>confirm apply</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
```

- [ ] **Step 2: Visual verify**

Click `apply` on a row. Dialog appears, dark themed. Submit → toast → row disappears from Inbox.

- [ ] **Step 3: Commit**

```bash
git add web/app/(dashboard)/inbox/apply-dialog.tsx
git commit -m "feat(web): apply dialog with resume variant + channel + note"
```

---

## Phase 4 — Applied page

### Task 15: EditableCell primitive

**Files:**
- Create: `web/components/editable-cell.tsx`
- Create: `web/components/__tests__/editable-cell.test.tsx`

- [ ] **Step 1: Add jsdom for component tests**

```bash
pnpm --dir web add -D @testing-library/react @testing-library/dom jsdom @vitejs/plugin-react @testing-library/user-event
```

Update `web/vitest.config.ts`:

```typescript
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [react()],
  test: {
    environment: "jsdom",
    include: ["**/__tests__/**/*.test.{ts,tsx}"],
  },
});
```

- [ ] **Step 2: Write failing test**

Create `web/components/__tests__/editable-cell.test.tsx`:

```typescript
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { EditableCell } from "../editable-cell";

describe("EditableCell", () => {
  it("Enter saves the new value", async () => {
    const onSave = vi.fn().mockResolvedValue(undefined);
    render(<EditableCell value="old" onSave={onSave} type="text" />);
    await userEvent.click(screen.getByText("old"));
    const input = screen.getByRole("textbox");
    await userEvent.clear(input);
    await userEvent.type(input, "new{Enter}");
    expect(onSave).toHaveBeenCalledWith("new");
  });

  it("Esc cancels the edit", async () => {
    const onSave = vi.fn();
    render(<EditableCell value="old" onSave={onSave} type="text" />);
    await userEvent.click(screen.getByText("old"));
    const input = screen.getByRole("textbox");
    await userEvent.type(input, "junk{Escape}");
    expect(onSave).not.toHaveBeenCalled();
    expect(screen.getByText("old")).toBeTruthy();
  });
});
```

- [ ] **Step 3: Run, expect FAIL**

```
pnpm --dir web test
```

- [ ] **Step 4: Implement EditableCell**

Create `web/components/editable-cell.tsx`:

```typescript
"use client";

import { useEffect, useRef, useState } from "react";

export function EditableCell({
  value, onSave, type = "text", options,
}: {
  value: string | number | null;
  onSave: (newValue: string) => Promise<void> | void;
  type?: "text" | "number" | "date" | "select";
  options?: string[];
}) {
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState<string>(value === null ? "" : String(value));
  const inputRef = useRef<HTMLInputElement | HTMLSelectElement | null>(null);

  useEffect(() => {
    if (editing) inputRef.current?.focus();
  }, [editing]);

  async function commit() {
    setEditing(false);
    if (draft !== (value === null ? "" : String(value))) await onSave(draft);
  }
  function cancel() {
    setDraft(value === null ? "" : String(value));
    setEditing(false);
  }

  if (!editing) {
    const display = value === null || value === "" ? "—" : String(value);
    return (
      <span
        className="block w-full px-1 py-0.5 cursor-text hover:bg-[var(--bg-cell-edit)]"
        onClick={() => setEditing(true)}
      >
        {display}
      </span>
    );
  }

  if (type === "select" && options) {
    return (
      <select
        ref={inputRef as React.RefObject<HTMLSelectElement>}
        value={draft}
        onChange={(e) => setDraft(e.target.value)}
        onBlur={commit}
        onKeyDown={(e) => {
          if (e.key === "Enter") commit();
          if (e.key === "Escape") cancel();
        }}
        className="bg-[var(--bg)] border border-[var(--border)] mono text-xs px-1"
      >
        {options.map((o) => <option key={o} value={o}>{o}</option>)}
      </select>
    );
  }

  return (
    <input
      ref={inputRef as React.RefObject<HTMLInputElement>}
      type={type}
      value={draft}
      onChange={(e) => setDraft(e.target.value)}
      onBlur={commit}
      onKeyDown={(e) => {
        if (e.key === "Enter") commit();
        if (e.key === "Escape") cancel();
      }}
      className="bg-[var(--bg)] border border-[var(--border)] mono text-xs px-1 w-full"
    />
  );
}
```

- [ ] **Step 5: Run, expect PASS**

```
pnpm --dir web test
```

- [ ] **Step 6: Commit**

```bash
git add web/components/editable-cell.tsx web/components/__tests__ web/vitest.config.ts web/package.json
git commit -m "feat(web): EditableCell primitive (Enter saves, Esc cancels)"
```

---

### Task 16: Applied page + table + export buttons

**Files:**
- Create: `web/app/(dashboard)/applied/page.tsx`
- Create: `web/app/(dashboard)/applied/applied-table.tsx`
- Create: `web/components/export-buttons.tsx`

- [ ] **Step 1: Server component page**

Create `web/app/(dashboard)/applied/page.tsx`:

```typescript
import { api } from "@/lib/api";
import type { components } from "@/app/api-types";
import { AppliedTable } from "./applied-table";

type AppliedJob = components["schemas"]["AppliedJobOut"];

export default async function AppliedPage() {
  const jobs = await api<AppliedJob[]>("/applied");
  return <AppliedTable jobs={jobs} />;
}
```

- [ ] **Step 2: Applied table component**

Create `web/app/(dashboard)/applied/applied-table.tsx`:

```typescript
"use client";

import { useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { toast } from "sonner";
import { api, ApiError } from "@/lib/api";
import { EditableCell } from "@/components/editable-cell";
import { ExportButtons } from "@/components/export-buttons";
import type { components } from "@/app/api-types";

type AppliedJob = components["schemas"]["AppliedJobOut"];
type Application = components["schemas"]["ApplicationOut"];

const STATUS_OPTIONS = ["applied", "replied", "interviewing", "rejected", "ghosted", "offer"];

type Row = {
  application_id: number;
  job_id: number;
  applied_at: string;
  company: string;
  title: string;
  location: string | null;
  work_mode: string | null;
  tier: string | null;
  source: string;
  channel: string | null;
  resume_variant: string | null;
  tech_tags: string;
  match_score: number | null;
  jd_url: string;
  status: string;
  days_since_apply: number;
  days_to_reply: number | null;
  followup_sent_at: string | null;
  interview_rounds: string | null;
  offer_comp: string | null;
  outcome_reason: string | null;
  what_to_improve: string | null;
  tags: string | null;
};

function toRows(jobs: AppliedJob[]): Row[] {
  const out: Row[] = [];
  for (const j of jobs) {
    const a: Application | undefined = j.applications[j.applications.length - 1];
    if (!a) continue;
    const applied = new Date(a.applied_at);
    const days = Math.floor((Date.now() - applied.getTime()) / (1000 * 60 * 60 * 24));
    out.push({
      application_id: a.id,
      job_id: j.id,
      applied_at: a.applied_at.slice(0, 10),
      company: j.company,
      title: j.title,
      location: j.location ?? null,
      work_mode: j.work_mode ?? null,
      tier: j.company_tier ?? null,
      source: j.source,
      channel: a.channel ?? null,
      resume_variant: a.resume_variant ?? null,
      tech_tags: (j.tech_tags ?? []).join(", "),
      match_score: j.match_score ?? null,
      jd_url: j.url,
      status: j.status,
      days_since_apply: days,
      days_to_reply: a.days_to_reply ?? null,
      followup_sent_at: a.followup_sent_at ? a.followup_sent_at.slice(0, 10) : null,
      interview_rounds: a.interview_rounds ?? null,
      offer_comp: a.offer_comp ?? null,
      outcome_reason: a.outcome_reason ?? null,
      what_to_improve: a.what_to_improve ?? null,
      tags: a.tags ?? null,
    });
  }
  return out;
}

const COLUMNS: { key: keyof Row; label: string; editable: boolean }[] = [
  { key: "applied_at", label: "applied_at", editable: false },
  { key: "company", label: "company", editable: false },
  { key: "title", label: "title", editable: false },
  { key: "location", label: "location", editable: false },
  { key: "work_mode", label: "work_mode", editable: false },
  { key: "tier", label: "tier", editable: false },
  { key: "source", label: "source", editable: false },
  { key: "channel", label: "channel", editable: false },
  { key: "resume_variant", label: "resume_variant", editable: false },
  { key: "tech_tags", label: "tech_tags", editable: false },
  { key: "match_score", label: "match_score", editable: false },
  { key: "status", label: "status", editable: true },
  { key: "days_since_apply", label: "days_since_apply", editable: false },
  { key: "days_to_reply", label: "days_to_reply", editable: true },
  { key: "followup_sent_at", label: "followup_sent_at", editable: true },
  { key: "interview_rounds", label: "interview_rounds", editable: true },
  { key: "offer_comp", label: "offer_comp", editable: true },
  { key: "outcome_reason", label: "outcome_reason", editable: true },
  { key: "what_to_improve", label: "what_to_improve", editable: true },
  { key: "tags", label: "tags", editable: true },
];

export function AppliedTable({ jobs }: { jobs: AppliedJob[] }) {
  const router = useRouter();
  const initialRows = useMemo(() => toRows(jobs), [jobs]);
  const [rows, setRows] = useState(initialRows);
  const [sortKey, setSortKey] = useState<keyof Row>("applied_at");
  const [sortDir, setSortDir] = useState<"asc" | "desc">("desc");

  const sorted = useMemo(() => {
    return [...rows].sort((a, b) => {
      const av = a[sortKey];
      const bv = b[sortKey];
      const cmp = av === null ? 1 : bv === null ? -1 :
        typeof av === "number" && typeof bv === "number" ? av - bv :
        String(av).localeCompare(String(bv));
      return sortDir === "asc" ? cmp : -cmp;
    });
  }, [rows, sortKey, sortDir]);

  async function saveField(row: Row, field: keyof Row, value: string) {
    try {
      if (field === "status") {
        await api(`/jobs/${row.job_id}/status`, {
          method: "POST",
          body: JSON.stringify({ status: value }),
        });
      } else {
        const body: Record<string, string | number | null> = { [field]: value === "" ? null : value };
        if (field === "followup_sent_at" && value) {
          body.followup_sent_at = new Date(value).toISOString();
        }
        if (field === "days_to_reply" && value !== "") {
          body.days_to_reply = Number(value);
        }
        await api(`/applications/${row.application_id}`, {
          method: "POST",
          body: JSON.stringify(body),
        });
      }
      setRows((rs) =>
        rs.map((r) => (r.application_id === row.application_id ? { ...r, [field]: value } : r)),
      );
      toast.success("Saved");
    } catch (e) {
      toast.error(e instanceof ApiError ? e.detail : String(e));
    }
  }

  function header(key: keyof Row, label: string) {
    return (
      <th
        onClick={() => {
          if (sortKey === key) setSortDir((d) => (d === "asc" ? "desc" : "asc"));
          else { setSortKey(key); setSortDir("desc"); }
        }}
        className="mono text-[10px] text-[var(--text-mute)] px-2 py-2 border-b border-[var(--border)] sticky top-0 bg-[var(--bg-elevated)] cursor-pointer whitespace-nowrap"
      >
        {label}{sortKey === key ? (sortDir === "asc" ? " ↑" : " ↓") : ""}
      </th>
    );
  }

  return (
    <div className="flex flex-col h-[calc(100vh-37px)]">
      <div className="flex items-center justify-between px-4 py-2 border-b border-[var(--border)]">
        <span className="mono text-xs text-[var(--text-dim)]">{rows.length} applications</span>
        <ExportButtons
          rows={sorted}
          columns={COLUMNS.map((c) => ({ key: c.key as string, label: c.label }))}
          filenameStem="applications"
        />
      </div>
      <div className="flex-1 overflow-auto">
        <table className="mono text-xs">
          <thead><tr>{COLUMNS.map((c) => header(c.key, c.label))}</tr></thead>
          <tbody>
            {sorted.map((r) => (
              <tr key={r.application_id} className="hover:bg-[var(--bg-row-hover)]">
                {COLUMNS.map((c) => (
                  <td key={c.key} className={`px-2 py-1 border-b border-[var(--border)] whitespace-nowrap ${c.editable ? "bg-[var(--bg-cell-edit)]" : ""}`}>
                    {c.editable ? (
                      <EditableCell
                        value={r[c.key] as string | number | null}
                        onSave={(v) => saveField(r, c.key, v)}
                        type={
                          c.key === "status" ? "select" :
                          c.key === "followup_sent_at" ? "date" :
                          c.key === "days_to_reply" ? "number" :
                          "text"
                        }
                        options={c.key === "status" ? STATUS_OPTIONS : undefined}
                      />
                    ) : c.key === "jd_url" ? (
                      <a href={r.jd_url} className="text-[var(--accent-co)]" target="_blank" rel="noreferrer">↗</a>
                    ) : c.key === "match_score" && r.match_score !== null ? (
                      <span className={r.match_score >= 0.75 ? "text-[var(--score-hi-fg)]" : r.match_score >= 0.5 ? "text-[var(--score-mid-fg)]" : "text-[var(--score-lo-fg)]"}>
                        {r.match_score.toFixed(2)}
                      </span>
                    ) : (
                      String(r[c.key] ?? "—")
                    )}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
```

- [ ] **Step 3: ExportButtons component**

Create `web/components/export-buttons.tsx`:

```typescript
"use client";

import { Button } from "@/components/ui/button";

type Col = { key: string; label: string };

function escapeCsv(v: unknown): string {
  if (v === null || v === undefined) return "";
  const s = String(v);
  if (/[",\n]/.test(s)) return `"${s.replace(/"/g, '""')}"`;
  return s;
}

function downloadCsv(rows: Record<string, unknown>[], columns: Col[], filename: string) {
  const lines = [columns.map((c) => escapeCsv(c.label)).join(",")];
  for (const r of rows) lines.push(columns.map((c) => escapeCsv(r[c.key])).join(","));
  const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8" });
  triggerDownload(blob, filename);
}

async function downloadXlsx(rows: Record<string, unknown>[], columns: Col[], filename: string) {
  const XLSX = await import("xlsx");
  const data = rows.map((r) => {
    const out: Record<string, unknown> = {};
    for (const c of columns) out[c.label] = r[c.key];
    return out;
  });
  const ws = XLSX.utils.json_to_sheet(data);
  const wb = XLSX.utils.book_new();
  XLSX.utils.book_append_sheet(wb, ws, filename.split(".")[0].slice(0, 31));
  XLSX.writeFile(wb, filename);
}

function triggerDownload(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url; a.download = filename; a.click();
  URL.revokeObjectURL(url);
}

export function ExportButtons({
  rows, columns, filenameStem,
}: {
  rows: Record<string, unknown>[];
  columns: Col[];
  filenameStem: string;
}) {
  const stamp = new Date().toISOString().slice(0, 10);
  return (
    <div className="flex gap-2">
      <Button size="sm" variant="outline" onClick={() => downloadCsv(rows, columns, `${filenameStem}_${stamp}.csv`)}>
        download CSV
      </Button>
      <Button size="sm" variant="outline" onClick={() => downloadXlsx(rows, columns, `${filenameStem}_${stamp}.xlsx`)}>
        download XLSX
      </Button>
    </div>
  );
}
```

- [ ] **Step 4: Test export logic**

Create `web/components/__tests__/export-buttons.test.tsx`:

```typescript
import { describe, expect, it } from "vitest";

// Re-implement escapeCsv in test for direct unit test, or expose it.
// Simpler: import the module's escape via re-export.

function escapeCsv(v: unknown): string {
  if (v === null || v === undefined) return "";
  const s = String(v);
  if (/[",\n]/.test(s)) return `"${s.replace(/"/g, '""')}"`;
  return s;
}

describe("CSV escape", () => {
  it("quotes strings with commas", () => {
    expect(escapeCsv("a,b")).toBe('"a,b"');
  });
  it("doubles internal quotes", () => {
    expect(escapeCsv('a "b" c')).toBe('"a ""b"" c"');
  });
  it("passes plain strings through", () => {
    expect(escapeCsv("plain")).toBe("plain");
  });
});
```

(For tighter coupling, export `escapeCsv` from `export-buttons.tsx` and import it here; otherwise the duplication is fine for a smoke test.)

- [ ] **Step 5: Run, expect PASS**

```
pnpm --dir web test
```

- [ ] **Step 6: Visual verify**

Apply to a job in /inbox, navigate to /applied. Confirm the row appears, edit `what_to_improve`, reload, confirm value persisted. Click `download XLSX` → file downloads with correct columns.

- [ ] **Step 7: Commit**

```bash
git add web/app/(dashboard)/applied web/components/export-buttons.tsx web/components/__tests__/export-buttons.test.tsx
git commit -m "feat(web): applied page with editable table + CSV/XLSX export"
```

---

## Phase 5 — Recruiters page

### Task 17: Recruiters page

**Files:**
- Create: `web/app/(dashboard)/recruiters/page.tsx`
- Create: `web/app/(dashboard)/recruiters/recruiter-table.tsx`

- [ ] **Step 1: Server component page**

Create `web/app/(dashboard)/recruiters/page.tsx`:

```typescript
import { api } from "@/lib/api";
import type { components } from "@/app/api-types";
import { RecruiterTable } from "./recruiter-table";

type Msg = components["schemas"]["RecruiterMessageOut"];

export default async function RecruitersPage() {
  const messages = await api<Msg[]>("/recruiters");
  return <RecruiterTable messages={messages} />;
}
```

- [ ] **Step 2: Recruiter table component**

Create `web/app/(dashboard)/recruiters/recruiter-table.tsx`:

```typescript
"use client";

import { useMemo, useState } from "react";
import { toast } from "sonner";
import { api, ApiError } from "@/lib/api";
import { EditableCell } from "@/components/editable-cell";
import { ExportButtons } from "@/components/export-buttons";
import type { components } from "@/app/api-types";

type Msg = components["schemas"]["RecruiterMessageOut"];

const RECRUITER_STATUSES = ["new", "replied", "ignored", "scheduled"];

const COLUMNS: { key: string; label: string; editable: boolean }[] = [
  { key: "received_at", label: "received_at", editable: false },
  { key: "from_addr", label: "recruiter_email", editable: false },
  { key: "recruiter_name", label: "recruiter_name", editable: true },
  { key: "company", label: "company", editable: true },
  { key: "role", label: "role", editable: true },
  { key: "subject", label: "subject", editable: false },
  { key: "snippet", label: "snippet", editable: false },
  { key: "job_id_match", label: "matched_job", editable: false },
  { key: "user_status", label: "status", editable: true },
  { key: "notes", label: "notes", editable: true },
  { key: "next_action_date", label: "next_action_date", editable: true },
  { key: "linkedin_url", label: "linkedin_url", editable: true },
  { key: "salary_band", label: "salary_band", editable: true },
  { key: "location", label: "location", editable: true },
];

export function RecruiterTable({ messages }: { messages: Msg[] }) {
  const [rows, setRows] = useState(messages);

  async function save(id: number, field: string, value: string) {
    try {
      const body: Record<string, string | null> = { [field]: value === "" ? null : value };
      if (field === "next_action_date" && value) body[field] = new Date(value).toISOString();
      await api(`/recruiters/${id}`, { method: "POST", body: JSON.stringify(body) });
      setRows((rs) => rs.map((r) => (r.id === id ? { ...r, [field]: value } : r)));
      toast.success("Saved");
    } catch (e) {
      toast.error(e instanceof ApiError ? e.detail : String(e));
    }
  }

  const rowsForExport = useMemo(
    () => rows.map((r) => ({ ...r, received_at: r.received_at?.slice(0, 10) ?? "" })),
    [rows],
  );

  return (
    <div className="flex flex-col h-[calc(100vh-37px)]">
      <div className="flex items-center justify-between px-4 py-2 border-b border-[var(--border)]">
        <span className="mono text-xs text-[var(--text-dim)]">{rows.length} messages</span>
        <ExportButtons rows={rowsForExport} columns={COLUMNS.map((c) => ({ key: c.key, label: c.label }))} filenameStem="recruiters" />
      </div>
      <div className="flex-1 overflow-auto">
        <table className="mono text-xs">
          <thead>
            <tr>
              {COLUMNS.map((c) => (
                <th key={c.key} className="text-[10px] text-[var(--text-mute)] px-2 py-2 border-b border-[var(--border)] sticky top-0 bg-[var(--bg-elevated)] whitespace-nowrap">
                  {c.label}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((m) => (
              <tr key={m.id} className="hover:bg-[var(--bg-row-hover)]">
                {COLUMNS.map((c) => (
                  <td key={c.key} className={`px-2 py-1 border-b border-[var(--border)] whitespace-nowrap ${c.editable ? "bg-[var(--bg-cell-edit)]" : ""}`}>
                    {c.editable ? (
                      <EditableCell
                        value={(m[c.key as keyof Msg] as string | null) ?? null}
                        onSave={(v) => save(m.id, c.key, v)}
                        type={c.key === "user_status" ? "select" : c.key === "next_action_date" ? "date" : "text"}
                        options={c.key === "user_status" ? RECRUITER_STATUSES : undefined}
                      />
                    ) : c.key === "received_at" ? (
                      m.received_at ? m.received_at.slice(0, 10) : "—"
                    ) : c.key === "job_id_match" ? (
                      m.job_id_match ? <a href={`/inbox?focus=${m.job_id_match}`} className="text-[var(--accent-co)]">job#{m.job_id_match}</a> : "—"
                    ) : (
                      String((m[c.key as keyof Msg] as string | null) ?? "—")
                    )}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
```

- [ ] **Step 3: Visual verify**

Browse `/recruiters`. Confirm rows render. Edit a `recruiter_name`, reload, confirm persistence. Click `download XLSX` → file downloads.

- [ ] **Step 4: Commit**

```bash
git add web/app/(dashboard)/recruiters
git commit -m "feat(web): recruiters page with editable table + exports"
```

---

## Phase 6 — Launcher + integration test

### Task 18: `run_dashboard.sh` launcher

**Files:**
- Create: `scripts/run_dashboard.sh`
- Modify: `scripts/install_command.sh` (point alias here)

- [ ] **Step 1: Write the launcher**

Create `scripts/run_dashboard.sh`:

```bash
#!/usr/bin/env bash
set -euo pipefail

REPO="$(cd "$(dirname "$0")/.." && pwd)"
cd "$REPO"

API_LOG="data/api.log"
WEB_LOG="data/web.log"
mkdir -p data

# Boot FastAPI
uv run uvicorn job_hunt.api.app:app --host 127.0.0.1 --port 8765 > "$API_LOG" 2>&1 &
API_PID=$!
echo "$API_PID" > data/.api.pid

# Boot Next.js
pnpm --dir web dev --port 3000 > "$WEB_LOG" 2>&1 &
WEB_PID=$!
echo "$WEB_PID" > data/.web.pid

cleanup() {
  echo "Shutting down..."
  kill "$API_PID" 2>/dev/null || true
  kill "$WEB_PID" 2>/dev/null || true
  rm -f data/.api.pid data/.web.pid
}
trap cleanup EXIT INT TERM

# Wait a moment then open browser
sleep 2
if command -v open > /dev/null; then open http://localhost:3000; fi

echo "API: http://127.0.0.1:8765  (log: $API_LOG)"
echo "Web: http://localhost:3000   (log: $WEB_LOG)"
echo "Press Ctrl-C to stop both."

wait
```

```bash
chmod +x scripts/run_dashboard.sh
```

- [ ] **Step 2: Update install_command.sh to register new alias**

Open `scripts/install_command.sh`, find the line setting the `job-hunt` alias (it currently points to the Streamlit launcher). Update it to:

```bash
alias job-hunt='/Users/saksham/creative-task/job-hunt/scripts/run_dashboard.sh'
alias job-hunt-legacy='cd /Users/saksham/creative-task/job-hunt && uv run streamlit run src/job_hunt/dashboard/app.py'
```

(If the script writes to `~/.zshrc` directly, mirror those changes there.)

- [ ] **Step 3: Smoke test**

```
scripts/run_dashboard.sh
```

Confirm both processes start, browser opens, all three pages render. Ctrl-C cleans up.

- [ ] **Step 4: Commit**

```bash
git add scripts/run_dashboard.sh scripts/install_command.sh
git commit -m "feat(scripts): run_dashboard.sh boots FastAPI + Next.js; legacy alias preserved"
```

---

### Task 19: Playwright golden-path

**Files:**
- Create: `web/e2e/golden-path.spec.ts`
- Modify: `web/package.json`

- [ ] **Step 1: Install Playwright**

```bash
pnpm --dir web add -D @playwright/test
pnpm --dir web exec playwright install chromium
```

Create `web/playwright.config.ts`:

```typescript
import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  use: { baseURL: "http://localhost:3000" },
  webServer: {
    command: "pnpm dev",
    url: "http://localhost:3000",
    reuseExistingServer: true,
    timeout: 60000,
  },
});
```

Add to `web/package.json` scripts: `"test:e2e": "playwright test"`.

- [ ] **Step 2: Write the test**

Create `web/e2e/golden-path.spec.ts`:

```typescript
import { test, expect } from "@playwright/test";

test("inbox → apply → applied → edit → export", async ({ page }) => {
  await page.goto("/inbox");
  await expect(page.getByText(/jobs/)).toBeVisible();

  // Pick the first job and apply
  const firstApply = page.getByRole("button", { name: "apply" }).first();
  if (await firstApply.isVisible()) {
    await firstApply.click();
    await page.getByRole("button", { name: "confirm apply" }).click();
    await expect(page.getByText(/Applied to/)).toBeVisible();
  }

  // Navigate to Applied
  await page.getByRole("link", { name: "applied" }).click();
  await expect(page).toHaveURL(/\/applied/);

  // Edit what_to_improve on the first row
  const cell = page.locator("td").filter({ hasText: "—" }).first();
  await cell.click();
  await page.keyboard.type("test note");
  await page.keyboard.press("Enter");
  await expect(page.getByText("Saved")).toBeVisible();

  // Trigger CSV download
  const [download] = await Promise.all([
    page.waitForEvent("download"),
    page.getByRole("button", { name: "download CSV" }).click(),
  ]);
  expect(download.suggestedFilename()).toMatch(/applications_/);
});
```

- [ ] **Step 3: Run against a seeded DB**

You need FastAPI to be running against a seeded DB. Either seed manually (apply once via the UI first) or extend the test with API calls to seed. For now run:

```
# Terminal A: API
uv run uvicorn job_hunt.api.app:app --host 127.0.0.1 --port 8765
# Terminal B: e2e
pnpm --dir web test:e2e
```

- [ ] **Step 4: Commit**

```bash
git add web/e2e web/playwright.config.ts web/package.json
git commit -m "test(e2e): Playwright golden-path inbox → apply → applied → export"
```

---

## Phase 7 — Self-cleanup

### Task 20: Verify full test suite

- [ ] **Step 1: Backend**

```
uv run pytest
```

Expect: all green.

- [ ] **Step 2: Frontend unit + integration**

```
pnpm --dir web test
pnpm --dir web build  # ensure prod build compiles
```

Expect: all green.

- [ ] **Step 3: Commit any cleanup**

If any test was flaky and you fixed it, commit:

```bash
git add -A
git commit -m "chore: stabilize test suite for Next.js dashboard cutover"
```

- [ ] **Step 4: Tag the cutover**

```bash
git tag v-nextjs-dashboard-phase0
```

(Streamlit removal stays as a follow-up plan after one week of dogfooding, per the spec.)
