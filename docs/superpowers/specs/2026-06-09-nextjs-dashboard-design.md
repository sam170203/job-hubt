# Next.js Dashboard Redesign

**Date:** 2026-06-09
**Owner:** aryan.pareek@quarq.io
**Status:** Design — pending approval

## Relationship to prior specs

There is an unimplemented spec at `docs/superpowers/specs/2026-05-29-fullstack-architecture-design.md` proposing a larger architecture (Next.js BFF + FastAPI + Arq/Redis worker + Google OAuth + VPS deploy, structured as `apps/web/`, `apps/api/`, `apps/worker/`). That spec was approved as a *target* architecture but never built.

This spec is **deliberately a smaller, UI-first subset** of that target, scoped to deliver the dashboard rewrite the user asked for today: terminal-aesthetic Next.js UI, thin FastAPI wrapper, local-only, no Arq, no auth, no monorepo restructure. It can be treated either as:

- **Option α (recommended):** Phase 0 of the May-29 architecture. The directory layout (`src/job_hunt/api/`, `web/`) is intentionally compatible with the future `apps/` move — when Arq, OAuth, and VPS deploy land, this code lifts into `apps/api/` and `apps/web/` with the import paths shifting one level.
- **Option β:** A replacement for the May-29 spec. The May-29 spec is then deprecated.

User confirms which option during the spec-review step below.

## Goal

Replace the existing Streamlit dashboard with a Next.js frontend backed by a thin FastAPI service that wraps the existing Python query layer (`job_hunt.dashboard.queries`). Maintain feature parity for Inbox and Applied flows, fold in a richer table-style Applied tracker, add Excel/CSV exports, and add a new Recruiters page sourced from `gmail_messages`.

Two design goals drive every decision:

- **Smooth** — no page flashes on filter changes, mutations resolve without a manual reload, dark-only terminal aesthetic.
- **Absolutely valid data** — single source of truth for response shape (Pydantic → OpenAPI → generated TS types); zero ported SQL.

## Non-goals

- Authentication, multi-user, hosted deployment. Binds to `127.0.0.1` only.
- Streamlit removal in this iteration. The old dashboard remains in place as a fallback; deletion is a follow-up PR after one week of dogfooding.
- New scrapers or pipeline changes beyond a small additive update to `gmail_inbox.py`.
- Optimistic UI for mutations (kept explicit so rows never lie about state).
- List virtualization (current dataset is small; add only when rows exceed ~500).
- Keyboard shortcuts, command palette, search box, charts — deferred.

## Architecture

Two processes, one launcher, one repo.

```
job-hunt/
├── src/job_hunt/
│   ├── api/                  # NEW — FastAPI app
│   │   ├── app.py            # FastAPI() + middleware (request ID, CORS-localhost)
│   │   ├── routes.py         # 11 endpoints (see "API surface")
│   │   └── schemas.py        # Pydantic models for responses
│   ├── dashboard/            # EXISTING — Streamlit; kept as fallback
│   ├── scrapers/gmail_inbox.py  # MODIFIED — backfills derived recruiter fields
│   ├── db_migrate.py         # MODIFIED — adds two migration entries
│   ├── models.py             # MODIFIED — new nullable columns on applications + gmail_messages
│   └── queries.py            # MINOR additions: list_recruiter_messages, update_application, update_recruiter_message
├── web/                      # NEW — Next.js 16 app
│   ├── app/
│   ├── components/
│   ├── lib/
│   └── package.json
└── scripts/
    └── run_dashboard.sh      # NEW — boots uvicorn + next dev together
```

The FastAPI process owns all data access. The Next.js process never touches SQLite. Both processes bind to `127.0.0.1`. Next.js calls FastAPI server-side (via `lib/api.ts`) for initial page loads and client-side (via TanStack Query) for mutations.

The Pydantic models are the single source of truth for response shape. FastAPI emits an OpenAPI schema at `/openapi.json`; `openapi-typescript` consumes that at `pnpm dev` start to generate `web/app/api-types.ts`. TS compilation fails if the API contract drifts.

## Stack

| Layer | Choice | Reason |
|---|---|---|
| Backend | FastAPI 0.115+, Uvicorn | Thin wrapper; no business logic added |
| Backend deps | Existing (SQLAlchemy, Pydantic v2) | Reuse what works |
| Frontend | Next.js 16, App Router, TS | Server components for fast initial paint |
| Styling | Tailwind v4 | Default in Next.js 16 |
| Components | shadcn/ui | Owned source, fits dark terminal aesthetic |
| Data | TanStack Query v5 | Cache invalidation on mutation |
| Excel export | SheetJS Community Edition | In-browser; no server round-trip |
| Type gen | openapi-typescript | Matches FastAPI's OpenAPI emit |
| Package mgr | pnpm | Smaller node_modules |

## API surface

All endpoints under `/api/v1`. Local-only, no auth. Every response: `Cache-Control: no-store`.

| Method | Path | Body | Wraps |
|---|---|---|---|
| GET | `/inbox` | (query params for filters) | `get_inbox_jobs(...)` |
| GET | `/applied` | — | `list_applied_jobs()` |
| GET | `/filters` | — | `distinct_filter_values()` |
| GET | `/views` | — | `list_saved_views()` |
| POST | `/views` | `{name, filters}` | `save_view(...)` |
| POST | `/jobs/{id}/apply` | `{resume_variant, channel, note?}` | `apply_to_job(...)` |
| POST | `/jobs/{id}/status` | `{status}` | `set_job_status(...)` |
| POST | `/companies/{name}/blocklist` | `{reason?}` | `blocklist_company(...)` |
| POST | `/applications/{id}` | `{interview_rounds?, offer_comp?, outcome_reason?, what_to_improve?, tags?, followup_sent_at?}` | NEW: `update_application(...)` |
| GET | `/recruiters` | — | NEW: `list_recruiter_messages()` |
| POST | `/recruiters/{id}` | `{recruiter_name?, company?, role?, status?, notes?, next_action_date?, linkedin_url?, salary_band?, location?}` | NEW: `update_recruiter_message(...)` |
| GET | `/config/resume_variants` | — | Reads `config/resume_variants.yaml` |
| GET | `/config/my_skills` | — | Reads `config/my_skills.yaml` |

Filter validation: Pydantic `Field(...)` constraints on the inbox query model (e.g., `min_match_score: float = Field(ge=0, le=1)`). Invalid input returns 422 with a structured `detail` before any SQL runs.

Errors: FastAPI default `{"detail": "..."}` + appropriate status codes. A request-ID middleware adds `X-Request-ID` to every response for log correlation. Logs land in `data/api.log`.

## Frontend structure

```
web/
├── app/
│   ├── layout.tsx               # Root: dark theme hard-on, Geist Sans + JetBrains Mono
│   ├── globals.css              # Tailwind + theme tokens
│   ├── providers.tsx            # QueryClientProvider, Sonner toaster
│   ├── (dashboard)/
│   │   ├── layout.tsx           # Top nav: Inbox | Applied | Recruiters (with mono count badges)
│   │   ├── inbox/
│   │   │   ├── page.tsx         # Server component; reads searchParams, fetches /inbox
│   │   │   ├── filter-sidebar.tsx   # Client; filter state synced to URL
│   │   │   ├── job-row.tsx      # Dense row, inline Apply/Shortlist/Skip
│   │   │   └── apply-dialog.tsx # shadcn Dialog (resume variant, channel, note)
│   │   ├── applied/
│   │   │   ├── page.tsx         # Server component; fetches /applied
│   │   │   ├── applied-table.tsx    # Client; sortable, inline-editable cells
│   │   │   └── export-buttons.tsx   # CSV (native) + XLSX (SheetJS)
│   │   └── recruiters/
│   │       ├── page.tsx         # Server component; fetches /recruiters
│   │       ├── recruiter-table.tsx  # Same table primitive as Applied
│   │       └── export-buttons.tsx   # Same CSV/XLSX exporter (shared)
│   └── api-types.ts             # Generated from /openapi.json
├── components/
│   ├── ui/                      # shadcn primitives
│   ├── score-badge.tsx          # Mono score pill, color steps 0.5/0.75
│   ├── tag-pill.tsx             # Mono chip for tech/role/source
│   ├── editable-cell.tsx        # Click to edit; Enter saves, Esc cancels
│   ├── data-table.tsx           # Sortable dense table primitive (used by Applied + Recruiters)
│   └── export-buttons.tsx       # Shared CSV + XLSX exporter
├── lib/
│   ├── api.ts                   # Typed fetch wrapper around /api/v1
│   └── filters.ts               # Filter ↔ searchParams serialization
└── package.json
```

URL is the source of truth for filter state. Refresh-safe, shareable, back-button works. Saved views are named bundles of `searchParams`.

Server components do the initial fetch (faster paint). TanStack Query hydrates with `initialData` and owns subsequent mutations + refetches. Every mutation calls `queryClient.invalidateQueries([page])`; the page re-fetches without a flash.

The shared `data-table.tsx` primitive renders the Applied and Recruiters tables. Differences are column definitions only.

## Visual system

Dark-only, terminal-flavored. Tokens defined in `globals.css`.

| Token | Value | Use |
|---|---|---|
| `--bg` | `#0a0a0a` (zinc-950) | Page background |
| `--bg-elevated` | `#111114` | Sidebar, headers, dialogs |
| `--bg-row-hover` | `#16161a` | Row hover |
| `--bg-cell-edit` | `#052e1610` | Editable cell tint |
| `--border` | `#1f1f23` (zinc-800) | Row dividers, card edges |
| `--text` | `#fafafa` (zinc-50) | Titles |
| `--text-dim` | `#a1a1aa` (zinc-400) | Metadata |
| `--text-mute` | `#52525b` (zinc-600) | Separators, idx numbers |
| `--accent-co` | `#a5f3fc` (cyan-200) | Company name |
| `--accent-score-hi` | `#86efac` on `#052e16` | Score ≥ 0.75 |
| `--accent-score-mid` | `#fde68a` on `#451a03` | Score 0.5–0.75 |
| `--accent-score-lo` | `#fca5a5` on `#450a0a` | Score < 0.5 |
| `--danger` | `#f87171` | Follow-up flag, blocklist |

Type: Geist Sans for UI chrome (sidebar labels, dialogs). JetBrains Mono for every job row, score, tag, metadata, recruiter table — rows feel like log lines.

Density: row height ~28px, `py-1.5`, `text-xs` meta, `text-sm` title. Hover: row bg shifts to `--bg-row-hover`. Inline actions visible always (not hover-only).

Motion: 120ms ease on hover, 180ms on dialog open. Nothing animates on data refresh — instant updates are the "smooth" feel.

## Data model changes

### `applications` table — new nullable columns

```sql
ALTER TABLE applications ADD COLUMN interview_rounds   TEXT;
ALTER TABLE applications ADD COLUMN offer_comp         TEXT;
ALTER TABLE applications ADD COLUMN outcome_reason     TEXT;
ALTER TABLE applications ADD COLUMN what_to_improve    TEXT;
ALTER TABLE applications ADD COLUMN tags               TEXT;  -- comma-separated
ALTER TABLE applications ADD COLUMN followup_sent_at   DATETIME;
```

### `gmail_messages` table — new nullable columns

```sql
ALTER TABLE gmail_messages ADD COLUMN recruiter_name     TEXT;
ALTER TABLE gmail_messages ADD COLUMN company            TEXT;
ALTER TABLE gmail_messages ADD COLUMN role               TEXT;
ALTER TABLE gmail_messages ADD COLUMN snippet            TEXT;
ALTER TABLE gmail_messages ADD COLUMN user_status        TEXT DEFAULT 'new';  -- new | replied | ignored | scheduled
ALTER TABLE gmail_messages ADD COLUMN notes              TEXT;
ALTER TABLE gmail_messages ADD COLUMN next_action_date   DATE;
ALTER TABLE gmail_messages ADD COLUMN linkedin_url       TEXT;
ALTER TABLE gmail_messages ADD COLUMN salary_band        TEXT;
ALTER TABLE gmail_messages ADD COLUMN location           TEXT;
```

Both migrations land in `db_migrate.py` following the existing pattern. Forward-only: rollback is not part of the launch plan. SQLite supports `ALTER TABLE ADD COLUMN` natively, so no table rebuild is needed.

## Scraper update — `gmail_inbox.py`

When persisting a `recruiter_outreach` row, additionally derive and write (only if currently NULL — never overwrite user edits):

- `recruiter_name`: parse from `From:` header display name (e.g., `"Jane Doe <jane@acme.com>"` → `"Jane Doe"`).
- `company`: derive from `from_addr` domain, stripping common ATS subdomains (`@careers.acme.com` → `acme`).
- `role`: extract from `subject` using existing regex hints from the classifier — fall back to NULL when no match.
- `snippet`: first 200 chars of the existing `extract_plain_text` output, whitespace-collapsed.

Idempotency is preserved via the existing `msg_id` unique key. New fields are written via `INSERT … ON CONFLICT(msg_id) DO UPDATE SET … WHERE excluded.<col> IS NOT NULL AND <col> IS NULL` so re-scrapes never clobber edits.

## Page specs

### Inbox (`/inbox`)

- Layout: left sidebar (filters, saved views) + main column (dense rows).
- Filters reproduce the Streamlit set exactly: work mode, geography (Either / India / International), India state (only when India selected), company tier, required skills (multi-select from `my_skills.yaml`), min match score (slider), source, role tag, seniority, within-days (slider).
- Saved views: dropdown at top of sidebar; "Save current filters as…" input + button at bottom.
- Each row: `company`, `title`, optional score pill, meta line (`location · role_tag · seniority · work_mode · tier · source`), optional tech tags row, "JD excerpt" disclosure (expander), URL link, and inline action buttons: `Apply`, `Shortlist`, `Skip`, `🚫 Hide company`.
- Apply opens a shadcn Dialog (not popover) with resume variant select, channel select, note input, Confirm button. On success: toast + invalidate `['inbox']`.

### Applied (`/applied`)

- Header: `N applications` count + `Download CSV` + `Download XLSX` buttons (right-aligned).
- Dense scrollable table. Sortable by every column. Sticky header.
- Auto-filled columns (read-only): `applied_at`, `company`, `title`, `location`, `work_mode`, `tier`, `source`, `channel`, `resume_variant`, `tech_tags`, `match_score`, `jd_url`.
- Editable columns (click to edit, Enter saves, Esc cancels): `status`, `days_to_reply`, `followup_sent_at`, `interview_rounds`, `offer_comp`, `outcome_reason`, `what_to_improve`, `tags`.
- `status` is a select (`applied | replied | interviewing | rejected | ghosted | offer`). Pill color follows status.
- `days_to_reply` is a user-entered integer (no auto-derivation — status-change timestamps aren't tracked in the current schema and adding an event log is out of scope).
- `followup_sent_at` renders as a date cell — empty when NULL, formatted `YYYY-MM-DD` when set.
- Auto-computed read-only badge `days_since_apply` displayed in the `applied_at` cell as a small mono suffix (e.g., `2026-05-29 · 11d`), derived from `applied_at`.
- Follow-up flag: red ⚠ on `days_since_apply ≥ 14` when status is still `applied` and `followup_sent_at IS NULL`.

### Recruiters (`/recruiters`)

- Header: `N messages` count + `Download CSV` + `Download XLSX` buttons.
- Same table primitive as Applied.
- Columns: `received_at`, `recruiter_email` (= `from_addr` after display-name strip), `recruiter_name` (editable), `company` (editable), `role` (editable), `subject`, `snippet`, `matched_job` (link to inbox row if `job_id_match` is set, otherwise dash), `status` (editable select: `new | replied | ignored | scheduled`), `notes` (editable), `next_action_date` (editable date), `linkedin_url` (editable), `salary_band` (editable), `location` (editable).
- Default sort: `received_at` DESC.

## Export behavior

A shared `export-buttons.tsx` component takes the visible rows and column definitions and produces:

- **CSV**: native `Blob` + `URL.createObjectURL`. Headers from column ids, values escaped per RFC 4180.
- **XLSX**: SheetJS `XLSX.utils.json_to_sheet` + `XLSX.writeFile`. One sheet per page (`Applied` or `Recruiters`). Date columns formatted as ISO strings; numbers preserved as numbers.

Filenames: `applications_YYYY-MM-DD.csv` / `.xlsx`, `recruiters_YYYY-MM-DD.csv` / `.xlsx`.

Both exports respect the current sort order and any client-side filters applied above the table.

## Data flow (Inbox example)

1. User opens `/inbox?work_modes=remote&min_match_score=0.5`.
2. Server component reads `searchParams`, calls `lib/api.ts` → `GET /api/v1/inbox?...`.
3. FastAPI handler delegates to `get_inbox_jobs(**parsed)`. Zero new business logic.
4. Pydantic serializes SQLAlchemy rows → JSON.
5. Server component renders `<JobRow>` list and hands data to TanStack Query as `initialData`.
6. Sidebar filter change → `router.replace(newSearchParams, { scroll: false })` → server component re-runs → cache hydrates from new fetch. No flash.
7. Apply / shortlist / skip → mutation → on success → `queryClient.invalidateQueries(['inbox'])` → row vanishes / moves.

## Error handling

| Failure | UX |
|---|---|
| API unreachable | Sonner toast (persistent): `API offline — is uvicorn running?` + Retry button |
| 422 (bad filter) | Toast with `detail`; offending sidebar field gets red border |
| 5xx | Toast with `X-Request-ID`; full error logged to browser console for grepping `data/api.log` |
| Empty result | Page-level empty state: `No jobs match these filters` + `Clear filters` button |
| Optimistic write conflict | N/A — mutations are not optimistic |

## Launcher

`scripts/run_dashboard.sh` does, in order:

1. `cd /Users/saksham/creative-task/job-hunt`
2. Start FastAPI: `uv run uvicorn job_hunt.api.app:app --host 127.0.0.1 --port 8765 --log-config config/uvicorn-log.json &`
3. Save PID to `data/.api.pid`.
4. Start Next.js: `pnpm --dir web dev --port 3000 &`
5. Save PID to `data/.web.pid`.
6. `open http://localhost:3000`
7. Trap `EXIT` to kill both PIDs.

The existing `job-hunt` shell alias is rewritten to point here. The current Streamlit launcher remains available as `job-hunt-legacy` for one week.

## Testing

- **API**: pytest. One test per endpoint hits a real SQLite (fixture from existing `tests/conftest.py`). Asserts status, shape against the Pydantic model, and a representative row. No DB mocks anywhere.
- **Frontend unit (Vitest + React Testing Library)**:
  - `lib/filters.ts` — every filter round-trips losslessly URL ↔ object.
  - `apply-dialog.tsx` — form requires resume variant and channel; submits with correct payload.
  - `editable-cell.tsx` — Enter saves, Esc cancels, blur saves, validation rejects bad date.
  - `export-buttons.tsx` — CSV escapes commas/quotes; XLSX has correct sheet name + headers.
- **Frontend integration (Playwright, against live FastAPI + seeded SQLite)**:
  - Inbox: load, change a filter, verify row count changes; click Apply → fill dialog → confirm → row disappears from Inbox; navigate to Applied → row appears.
  - Applied: edit `what_to_improve` cell → reload page → value persists; click `Download XLSX` → file downloads; sort by `match_score` → first row is highest.
  - Recruiters: load, edit `company` → reload → persists.
- No mocked DB anywhere.

## Out of scope (explicit)

- Authentication / multi-user / hosted deployment.
- Streamlit removal in this iteration (follow-up PR).
- Search box, command palette, keyboard shortcuts.
- Charts / weekly trend dashboards.
- List virtualization.
- Optimistic mutations.
- Mobile layout.
- A backwards-compatible API version. `/api/v1` is the only version; future breaking changes will become `/api/v2`.

## Risks

- **OpenAPI / TS-types drift.** Mitigation: `pnpm dev` regenerates types before `next dev` starts; CI step also runs the generator and fails if `api-types.ts` would change.
- **Gmail scraper backfill of derived fields.** Heuristic `company` and `role` extraction will be wrong sometimes. Mitigation: never overwrite non-NULL values, so a one-time user edit sticks forever.
- **SheetJS bundle size (~400 KB).** Mitigation: dynamic import — only loaded when user clicks `Download XLSX`. CSV is native and always available.
- **Two processes confuses local users.** Mitigation: `run_dashboard.sh` hides this; both processes log to `data/api.log` and `data/web.log` with consistent prefixes.

## Phased delivery

- **Phase 1** — FastAPI service + Inbox page + Apply dialog. Streamlit still default.
- **Phase 2** — Applied table + editable cells + CSV/XLSX export + schema migration #1.
- **Phase 3** — Recruiters page + scraper update + schema migration #2.
- **Phase 4** — Switch the `job-hunt` alias to `run_dashboard.sh`. Keep Streamlit as `job-hunt-legacy`.
- **Phase 5** (follow-up PR, post-design) — delete Streamlit dashboard.
