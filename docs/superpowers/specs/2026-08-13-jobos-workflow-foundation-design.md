# JobOS Workflow Foundation Design

**Date:** 2026-08-13
**Status:** Approved architecture; awaiting written-spec review

## Goal

Turn JobOS into a reliable, no-LLM daily job-search workflow before adding the
LangGraph Application Copilot. The system must recommend genuinely worthwhile
jobs, organize the work needed to apply, retain application history, prepare
outreach without sending it, surface useful reminders, and make results visible
in the existing Next.js UI.

## Scope

This implementation delivers:

1. Frontend lint and React-effect remediation.
2. A unified persisted tracker/application model and compatible API routes.
3. Deterministic job-fit, eligibility, priority, and explanation services.
4. An Apply Today queue with apply, save, skip, and snooze actions.
5. Persisted reminders for applications, follow-ups, stale saves, and resume
   preparation.
6. Resume-to-job gap analysis and actionable resume suggestions.
7. Persisted editable outreach/application templates and drafts; no automatic
   email sending.
8. Inbox-to-job linking and deterministic next-step suggestions.
9. A weekly review API and dashboard summary.
10. Settings for recommendation and future outreach safety policies.

Out of scope: model-provider calls, LangGraph execution, web-search agents,
automated first outreach, automatic email sending, and use of any credentials
provided in conversation. Those are a later, separate feature after a fresh
secret is configured locally.

## Architecture

### Canonical application workspace

`TrackerState` becomes the source of truth for a user's relationship to a job.
It stores the job identity, current stage, timestamps, notes, selected resume,
disposition (active/skipped/snoozed), next-action date, and persisted metadata.
The existing legacy `Application` records remain readable where required, but
feedback and tracker APIs must target the canonical tracker record or translate
at the route boundary. No screen may maintain an incompatible lifecycle.

Related new records (reminders, drafts, templates, inbox links, and action log)
reference the canonical tracker record. Job and resume records remain their
own existing entities.

### Deterministic decision services

Pure Python services build on the existing resume-match engine. They produce:

- `fit_score`: resume/job overlap and role/seniority alignment.
- `eligibility`: apply, consider, or skip; based on configurable thresholds,
  missing critical skills, job freshness, and application state.
- `priority_score`: fit plus freshness, company preference, and user intent.
- `reasons`: structured positive signals, concerns, and a plain-language
  explanation for the UI.
- `gap_analysis`: missing requirements, safe keyword additions, and advice on
  whether the gap is small enough to apply.

These results are transparent and reproducible. The later LangGraph agent will
call them as tools rather than replacing them with opaque model judgement.

### UI workflow

The existing Today screen gains the Apply Today queue, ordered by deterministic
priority. Each item explains why it is recommended and supports Apply, Save,
Skip, and Snooze. These actions persist through FastAPI, then update the
optimistic UI only after a successful response or a reversible retry state.

Tracker is the detailed workspace. It shows current stage, timeline, reminders,
linked messages, resume/gap analysis, and outreach drafts. Inbox identifies or
links a thread to a tracker record and shows the next deterministic action.
The weekly review aggregates tracker transitions, reminders, replies, and
resume performance.

### Reminder and draft safety

The backend owns due-date calculation and reminder status. It must be safe to
run repeatedly: reminder generation is idempotent, never duplicates unfinished
reminders, and records completion/dismissal/snooze actions.

Templates and drafts are local persisted content. There is no send endpoint in
this phase. The data model nonetheless reserves an outreach policy for a later
agent: high-confidence eligibility, daily cap, contact deduplication, quiet
hours, a kill switch, and a complete audit log.

### Future LangGraph boundary

Once a model provider and fresh server-side credential are configured, an
Application Copilot graph will read canonical application state and invoke
existing services as tools. It may search/recommend/draft, then must pause at
approval nodes unless a future enabled outreach policy permits an action. Graph
state and audit events will be stored independently from model messages.

## API and data changes

- Add explicit tracker actions and normalize legacy feedback endpoints to the
  canonical tracker state.
- Add routes for recommendations, reminder lifecycle, gap analysis, templates,
  drafts, inbox links, weekly review, and settings.
- Add SQLAlchemy models and Alembic migrations for new persisted entities.
- Return typed Pydantic schemas with UTC timestamps and stable identifiers.
- Preserve seed-data fallback when the API is unavailable; live data always
  wins when available.

## Error handling

Route validation errors are actionable and never partially mutate state.
Optimistic UI changes roll back on failed requests and display a retry affordance.
Missing job/resume/tracker records return 404. Recommendation and reminder
generation degrade to explicit empty states, never invented data. Draft content
is escaped/rendered as text, not executable HTML.

## Testing and verification

- Unit tests for all scoring, eligibility, explanation, reminder, and gap rules.
- API tests for canonical tracker persistence, route compatibility, idempotency,
  and error cases.
- Migration tests from the existing SQLite schema.
- Frontend lint must pass with no errors; production build must run when font
  fetching is made environment-independent or is otherwise documented.
- UI smoke tests cover Apply Today actions, tracker persistence, reminder
  handling, draft storage, inbox linking, and weekly review states.

## Delivery order

1. Establish baseline and repair frontend quality failures.
2. Align canonical tracker/application persistence and migrate data.
3. Implement deterministic recommendations and resume gap analysis.
4. Implement the Apply Today queue and tracker actions.
5. Implement reminder engine and UI.
6. Add templates/drafts and inbox linking.
7. Add weekly review and settings.
8. Verify the complete workflow and document the deferred LangGraph handoff.

## Acceptance criteria

- A selected job has one persistent tracker workspace across Today, Tracker,
  Inbox, and Review.
- The user can see why a job is recommended or deprioritized using evidence
  from their resume, skills, role fit, and freshness.
- Every user action survives reload and API/UI failures do not create duplicate
  reminders or tracker states.
- The frontend lint gate is clean and backend tests remain green.
- No email or external side effect is sent by this phase.
