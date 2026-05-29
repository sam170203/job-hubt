---
name: Full-stack architecture (Next.js + FastAPI) — Design Spec
description: Converts the single-process Streamlit job-hunt system into a Next.js BFF + FastAPI + Arq worker monorepo, deployable to a small VPS while remaining local-first.
type: spec
---

# Full-stack architecture (Next.js + FastAPI) — Design Spec

**Date:** 2026-05-29
**Owner:** Saksham Mudgal Sharma
**Status:** Brainstorming complete, pending user spec review before planning.
**Supersedes for delivery surface:** `docs/superpowers/specs/2026-05-26-job-hunt-system-design.md` §8 (Streamlit dashboard) and §12 (cron-on-host scheduling). Data model and pipeline behaviour from that spec are preserved.

---

## 1. Goal

Convert the existing single-user, local-first job-hunt system from a single Streamlit process into a full-stack architecture:

- A **Next.js 15 frontend** that acts as the only public-facing service (also a BFF — Backend-for-Frontend).
- A **separate FastAPI backend** that owns all business logic, data access, and OpenAPI contract.
- A **separate Arq worker** that runs scrapers, the pipeline, and the analyzer on a schedule and on demand.

The system must remain **runnable locally on the Mac with one command**, while also being deployable to a small VPS so the dashboard can be used from any device. All existing Python code (scrapers, pipeline, analyzer, SQLAlchemy models) is preserved and shared between the API and worker.

## 2. Non-goals

- Not a rewrite of the scrapers, pipeline, or analyzer. They stay as Python modules in `src/job_hunt/`.
- Not multi-tenant. Single user, allowlist-gated.
- Not a Postgres migration. SQLite stays everywhere (file-per-environment).
- Not a switch to GraphQL or tRPC. REST + OpenAPI-generated client only.
- Not a rebuild of the data model. Schemas from the 2026-05-26 spec are preserved with one addition (`pipeline_runs`).

## 3. Decisions (locked from brainstorming)

| Area | Decision |
|---|---|
| Deployment | Local-first, deployable to small VPS (single host, no orchestrator). |
| Backend | FastAPI (Python). Hybrid: keep all existing scrapers/pipeline/analyzer as a shared package. |
| Background jobs | Arq + Redis. Cron and on-demand both go through the queue. |
| Auth | Google OAuth via NextAuth.js, email allowlist (`AUTH_ALLOWED_EMAILS` env var). |
| API style | REST. FastAPI emits OpenAPI; `openapi-typescript` generates the TS client. |
| Database | SQLite everywhere (`data/jobs.db` locally, mounted volume on VPS). |
| Repo | Monorepo. `apps/web/`, `apps/api/`, `apps/worker/`, shared `src/job_hunt/`. |
| Frontend stack | Next.js 15 App Router + TypeScript + Tailwind + shadcn/ui + TanStack Query. |
| Topology | Next.js is the only public origin. FastAPI bound to 127.0.0.1, trusts an internal-secret header. |
| Rollout | Phased: Streamlit stays alive until Next.js reaches parity per page, then deleted page-by-page. |

## 4. Architecture topology

```
┌─────────────────────────────────────────────────────────────┐
│  Browser (you)                                              │
│  Only origin: https://job-hunt.example.com                  │
└──────────────────────────┬──────────────────────────────────┘
                           │ HTTPS, session cookie
                           ▼
┌─────────────────────────────────────────────────────────────┐
│  apps/web — Next.js 15 (BFF)              port :3000        │
│  - Server Components fetch initial data server-to-server    │
│  - Route Handlers app/api/* proxy mutations to FastAPI      │
│  - NextAuth.js owns the session (Google OAuth + allowlist)  │
│  - Tailwind + shadcn/ui + TanStack Query (client state)     │
└──────────────────────────┬──────────────────────────────────┘
                           │ HTTP, internal-only
                           │ Header: X-Internal-Secret: ****
                           ▼
┌─────────────────────────────────────────────────────────────┐
│  apps/api — FastAPI                       port :8000        │
│  - Bound to 127.0.0.1                                       │
│  - Trusts shared secret header; no per-user auth            │
│  - Auto-generates /openapi.json (drives TS codegen)         │
│  - Imports src/job_hunt/ for models, queries, pipeline      │
└──────────┬────────────────────────────────────────┬─────────┘
           │ SQLAlchemy                             │ enqueue
           ▼                                        ▼
┌──────────────────────┐              ┌─────────────────────────┐
│  data/jobs.db        │              │  Redis (port :6379)     │
│  SQLite, WAL mode    │              │  Arq queue + scheduler  │
└──────────────────────┘              └──────────┬──────────────┘
           ▲                                     │
           │ writes (pipeline only)              │ dequeue
           │                                     ▼
           │                          ┌──────────────────────────┐
           └──────────────────────────│  apps/worker — Arq       │
                                      │  - Runs scrapers         │
                                      │  - Runs pipeline         │
                                      │  - Runs weekly analyzer  │
                                      │  - Cron: daily 09:00 IST │
                                      └──────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│  src/job_hunt/dashboard — Streamlit (legacy)  port :8501    │
│  - Direct SQLAlchemy access; no HTTP                        │
│  - Kept alive during phased migration; deleted when web     │
│    side reaches parity per page                             │
└─────────────────────────────────────────────────────────────┘
```

**Five processes total** in the deployable setup: `web`, `api`, `worker`, `redis`, `streamlit` (transitional).
- Dev mode (Mac): `docker compose up` brings all five up; or `honcho start` via `Procfile` if Docker is not desired.
- Prod mode (VPS): `docker compose` on the host, behind Caddy/Nginx (Caddy preferred for automatic TLS).

**Invariants:**
1. The browser only talks to Next.js. FastAPI never faces the internet.
2. Only the worker writes to `jobs` via the pipeline. The API writes only user-action tables (`applications`, `events`, `notes`, `status` updates on jobs).
3. The shared Python package `src/job_hunt/` is imported by both `api` and `worker` — they don't duplicate logic.
4. The API is stateless. All state lives in SQLite (durable) and Redis (queue/ephemeral).

## 5. Components & responsibilities

### `apps/api/` — FastAPI service
- `main.py` — app bootstrap, CORS disabled, internal-secret middleware, OpenAPI metadata.
- `routers/jobs.py` — `GET /jobs` (filtered, paginated), `GET /jobs/{id}`, `PATCH /jobs/{id}` (status, notes, hidden).
- `routers/applications.py` — `POST /applications`, `GET /applications/{id}`, `POST /applications/{id}/events`.
- `routers/views.py` — `GET/POST/DELETE /saved-views`.
- `routers/analytics.py` — `GET /analytics/response-rates`, `GET /analytics/funnel`, `GET /analytics/today`.
- `routers/runs.py` — `POST /runs/scrape` (enqueue), `GET /runs/{id}` (status), `GET /runs` (recent).
- `deps.py` — internal-secret check, DB session, pagination params.
- `schemas/` — Pydantic request/response models. These ARE the OpenAPI contract.

The API is a thin HTTP layer over `src/job_hunt/db.py` and `src/job_hunt/pipeline/`. No business logic here.

### `apps/worker/` — Arq worker
- `worker.py` — Arq `WorkerSettings`, function registry, cron schedule (daily 09:00 IST scrape, Sunday 18:00 IST weekly report).
- `tasks/scrape.py` — replaces `scripts/run_scrapers.sh`: run scrapers in parallel where safe (Wellfound, HN, X), then pipeline serially (normalize → dedupe → enrich), then Gmail.
- `tasks/analyze.py` — runs weekly report.
- Run statuses written to a new `pipeline_runs` table so the UI can show "last scrape: 12 min ago, 47 new jobs."

### `apps/web/` — Next.js 15
- `app/(auth)/login/page.tsx` — Google sign-in.
- `app/(app)/inbox/page.tsx` — Server Component, data pre-fetched server-side; client islands for filters and row actions.
- `app/(app)/pipeline/page.tsx` — Kanban (dnd-kit + shadcn Card).
- `app/(app)/analytics/page.tsx` — Recharts on top of `/analytics/*` endpoints.
- `app/(app)/today/page.tsx` — "Today" list.
- `app/(app)/runs/page.tsx` — scrape history + "Run now" button.
- `app/api/auth/[...nextauth]/route.ts` — NextAuth.js handlers.
- `app/api/[...path]/route.ts` — catch-all proxy: forwards to FastAPI with internal secret + session check.
- `lib/api-client.ts` — typed client generated by `openapi-typescript` from FastAPI's `/openapi.json`. Regenerated on `pnpm dev` start and in CI.
- `lib/auth.ts` — NextAuth config (Google provider, email allowlist from env).

### `src/job_hunt/` — shared Python package
- `db.py`, `models.py`, `pipeline/`, `scrapers/`, `analyzer/` — preserved. Both `apps/api/` and `apps/worker/` import from here.
- Addition: `models.py` gains `PipelineRun(id, started_at, finished_at, source, status, counts_json)`.
- `dashboard/` (Streamlit) stays until parity-deprecated.

### `infra/`
- `docker-compose.yml` — services: web, api, worker, redis, (streamlit during transition).
- `Procfile` — same processes for honcho/foreman local-Mac mode (Docker-free fallback).
- `systemd/` — unit files for VPS deploy if Docker is not used there.
- `caddy/Caddyfile` — TLS + reverse proxy to `web:3000` on the VPS.

## 6. Data flow — three representative requests

### A. Page load: `/inbox`
1. Browser → `GET /inbox` to Next.js (cookie attached).
2. Next.js middleware checks NextAuth session. If missing → 307 to `/login`.
3. Inbox Server Component calls the FastAPI typed client server-side: `apiClient.GET("/jobs", { query: { status: "new", limit: 50 } })`. Request includes `X-Internal-Secret`.
4. FastAPI verifies the secret, opens a SQLAlchemy session, queries `jobs`, returns the validated Pydantic response.
5. Next.js renders the page with data already populated. Browser receives HTML with no client-side fetch waterfall.
6. Client-side filter changes hit Next.js Route Handler `/api/proxy/jobs?...` → forwarded to FastAPI; TanStack Query manages cache + optimistic updates.

### B. Mutation: shortlist a job
1. User clicks "Shortlist" → TanStack Query mutation → `PATCH /api/proxy/jobs/123` on Next.js.
2. Next.js Route Handler checks the session cookie, forwards body to FastAPI `PATCH /jobs/123` with the internal-secret header.
3. FastAPI updates `jobs.status='shortlisted'`, returns the updated row.
4. Next.js invalidates the `jobs` query; UI updates without full reload.

### C. Trigger a scrape
1. User clicks "Run now" → `POST /api/proxy/runs/scrape` → FastAPI `POST /runs/scrape`.
2. FastAPI inserts a `pipeline_runs` row (status `queued`), enqueues an Arq job with the row id, returns `{ run_id }`.
3. Worker picks up the job, updates the row to `running`, executes the scrape+pipeline, writes results, sets status to `succeeded`/`failed` with counts.
4. The Runs page polls `GET /runs/{id}` every 3s (or uses SSE in a future iteration) until status is terminal.

## 7. Auth & secrets

- **Frontend auth:** NextAuth.js Google provider. Server-side `signIn` callback rejects emails not in `AUTH_ALLOWED_EMAILS` (comma-separated). Session is a stateless JWT in an httpOnly, Secure, SameSite=Lax cookie scoped to the Next.js origin.
- **Backend auth:** FastAPI middleware requires `X-Internal-Secret: $INTERNAL_API_SECRET` on every request. Missing/wrong → 403. In dev, the value is read from `.env`; in prod, from the orchestrator env.
- **Google OAuth client:** the same one used for Gmail can be reused — add a second redirect URI for `/api/auth/callback/google`. Scopes are different (`openid email profile` for login vs `gmail.readonly` for scraping), and tokens are stored independently.
- **Secrets file:** `.env` (gitignored). `.env.example` documents every var. Required: `INTERNAL_API_SECRET`, `NEXTAUTH_SECRET`, `NEXTAUTH_URL`, `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `AUTH_ALLOWED_EMAILS`, `REDIS_URL`, `DATABASE_URL`, `GMAIL_CLIENT_SECRETS_PATH` (existing).

## 8. Data model changes

Preserve all tables from the 2026-05-26 spec. One addition:

### `pipeline_runs`
| Column | Type | Notes |
|---|---|---|
| `id` | INTEGER PK | |
| `kind` | TEXT NOT NULL | `scrape`, `weekly_report` |
| `status` | TEXT NOT NULL | `queued`, `running`, `succeeded`, `failed` |
| `started_at` | DATETIME | |
| `finished_at` | DATETIME | |
| `trigger` | TEXT NOT NULL | `cron`, `manual` |
| `counts_json` | JSON | `{"careers": 12, "wellfound": 30, ...}` for scrape; `{}` for report |
| `error` | TEXT | Stack trace excerpt on failure |

Migration: add via `db_migrate.py` (existing manual migration runner). No Alembic introduction in v1.

## 9. Error handling

- **FastAPI:** every router maps domain errors to HTTP via a single exception handler. `NotFound` → 404, `Conflict` → 409, validation → 422 (auto), unknown → 500 with a generated trace id. Trace id returned in the response body and logged.
- **Worker:** every Arq task wraps its body in try/except, writes the failure to `pipeline_runs.error`, and re-raises so Arq's retry-with-backoff fires (max 3 retries, then dead-letter logged). One scraper failing does not abort the whole scrape — per-source errors are recorded in `counts_json`.
- **Next.js BFF:** Route Handler proxy bubbles up FastAPI 4xx/5xx with the body intact. Server Components use error boundaries (`error.tsx`) per route segment so the rest of the shell renders even if one section fails.
- **Auth failures:** unauthenticated → 401; not in allowlist → 403 with explanation page; expired session → 307 to `/login` with `?from=` round-trip.

## 10. Testing

- **Backend unit:** `pytest` over routers using `TestClient` and an in-memory SQLite DB. Continue the existing `tests/` layout.
- **Pipeline unit:** unchanged from current — `normalize`, `dedupe`, `enrich`, `gap_finder` all still tested on fixtures.
- **Worker tasks:** invoked directly with a mocked Arq context; assert DB state + `pipeline_runs` row.
- **Frontend unit:** Vitest + React Testing Library for components and hooks.
- **Frontend integration:** Playwright for the four critical flows: login (mocked Google), inbox filter, shortlist a job, trigger a scrape and watch status update.
- **Contract test:** CI step regenerates `lib/api-client.ts` from a running FastAPI; fails the build if the generated client differs from the committed copy. This catches breaking API changes before they reach the frontend.
- No E2E that involves real Google OAuth — too brittle. Playwright mocks the NextAuth session.

## 11. Folder layout

```
job-hunt/
├── README.md
├── pyproject.toml                 # uv-managed (api + worker + shared pkg)
├── package.json                   # workspace root (pnpm)
├── pnpm-workspace.yaml
├── docker-compose.yml
├── Procfile                       # honcho fallback
├── .env.example
├── apps/
│   ├── api/                       # FastAPI service
│   │   ├── main.py
│   │   ├── deps.py
│   │   ├── routers/
│   │   └── schemas/
│   ├── worker/                    # Arq worker
│   │   ├── worker.py
│   │   └── tasks/
│   └── web/                       # Next.js 15
│       ├── package.json
│       ├── next.config.ts
│       ├── tailwind.config.ts
│       ├── app/
│       ├── components/            # shadcn-generated + custom
│       └── lib/
│           ├── api-client.ts      # generated
│           └── auth.ts
├── src/
│   └── job_hunt/                  # shared Python package (mostly unchanged)
│       ├── db.py
│       ├── models.py
│       ├── pipeline/
│       ├── scrapers/
│       ├── analyzer/
│       └── dashboard/             # Streamlit, transitional
├── config/                        # unchanged
├── data/                          # unchanged (jobs.db, reports/, resumes/)
├── scripts/
│   ├── codegen-api-client.sh      # runs openapi-typescript
│   ├── install_command.sh
│   └── setup_gmail.py
├── infra/
│   ├── caddy/Caddyfile
│   └── systemd/                   # optional, non-Docker prod
├── docs/superpowers/specs/
└── tests/
```

## 12. Phased rollout (Streamlit → Next.js)

The Streamlit dashboard stays alive on `:8501` through this rollout, sharing the same SQLite file as the API. Order of work:

1. **Phase 0 — Scaffolding (no UI change).** Stand up FastAPI, worker, Redis, monorepo layout. Streamlit unchanged. The Arq worker's built-in cron scheduler replaces the system crontab entry; `scripts/run_scrapers.sh` is retired at the end of this phase. Worker writes to the new `pipeline_runs` table. Acceptance: daily scrape still produces the same job rows, recorded as a `pipeline_runs` row.
2. **Phase 1 — Next.js shell + auth.** App skeleton, Google OAuth + allowlist, empty four-page navigation. Deployable to VPS. Acceptance: log in from phone, see empty pages.
3. **Phase 2 — Inbox parity.** Page 1 reaches feature parity with Streamlit Inbox (filters, row actions, bulk shortlist/skip). Streamlit Inbox marked DEPRECATED in its header. Acceptance: user actively uses Next.js Inbox for a week; no fallback to Streamlit Inbox.
4. **Phase 3 — Pipeline parity.** Page 2 reaches parity (Kanban via dnd-kit, side-panel editor, status changes). Streamlit Pipeline marked DEPRECATED.
5. **Phase 4 — Analytics + Today parity.** Pages 3 and 4. Recharts replaces Streamlit's altair charts.
6. **Phase 5 — Runs page + manual trigger.** New surface (no Streamlit equivalent): a list of `pipeline_runs` with status and counts, plus a "Run now" button.
7. **Phase 6 — Delete Streamlit.** Remove `src/job_hunt/dashboard/`, drop the streamlit dependency, drop the compose service.

Each phase is independently shippable. The user can pause at any phase if Streamlit is still preferred for some workflow.

## 13. Security

- FastAPI bound to `127.0.0.1`; the public TLS terminator (Caddy on VPS) only proxies to Next.js.
- `INTERNAL_API_SECRET` is a 32-byte random value, rotated only on suspected compromise.
- NextAuth uses signed JWT sessions with `NEXTAUTH_SECRET` (32+ bytes).
- Email allowlist enforced server-side in NextAuth `signIn` callback (not just middleware — defence in depth).
- All cookies are `httpOnly`, `Secure` (in prod), `SameSite=Lax`.
- Same-origin only: no CORS configured on FastAPI.
- Scraper rate limits and Gmail token handling unchanged from the 2026-05-26 spec.
- `.env`, `data/.gmail_token.json`, `data/jobs.db` all gitignored.

## 14. Out of scope

- Postgres migration.
- LLM-based JD enrichment or embedding-based matching (unchanged from prior spec).
- Multi-user / tenant support.
- Mobile-native app (the Next.js dashboard is responsive; that is sufficient).
- Drag-and-drop on Kanban using server-driven state sync (dnd-kit local state + a single PATCH on drop is fine).
- WebSockets / SSE for run status (polling is fine for v1; SSE is a future enhancement).
- Browser extension for one-click "save this JD".
- Alembic migrations (continue the manual `db_migrate.py` pattern until it hurts).

## 15. Open risks

| Risk | Mitigation |
|---|---|
| `openapi-typescript` codegen drifts from committed client | CI contract test regenerates and diffs; failing build forces a commit. |
| Streamlit and Next.js both writing to SQLite concurrently | Streamlit already uses WAL mode; Next.js writes go through FastAPI which also uses WAL. Single writer per request is fine. |
| Arq + SQLite worker file-locking | Worker holds the only long-lived writer; API writes are short. WAL keeps reads non-blocking. If contention shows up under load, revisit. |
| Internal secret leaks via misconfigured reverse proxy | FastAPI is bound to localhost; the only exposed surface is Caddy → Next.js. Add a startup self-check that refuses to bind 0.0.0.0. |
| VPS goes down on weekly-report day | Worker re-runs at next startup if last `weekly_report` row for the week is missing. |
| Two NextAuth Google clients vs reusing the Gmail one | Reuse the Gmail client; just add the new redirect URI. Document in README. |

## 16. Success criteria

- The user can run `docker compose up` (or `honcho start`) and have the whole system come up locally with one command.
- The user can deploy to a single VPS by copying the repo, setting `.env`, and running `docker compose up -d`.
- The user can open the dashboard from their phone, sign in with Google, and use all four pages.
- All existing tests still pass. Coverage on the new API routers ≥ 80%.
- "Run now" from the Runs page successfully enqueues a scrape and shows updated status within 30s.
- Once Phase 6 ships, the Streamlit dashboard and its dependencies are fully removed from the repo.
