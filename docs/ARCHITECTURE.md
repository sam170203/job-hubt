# Architecture

```
browser ──> web (Next.js) ──/backend/*──> api (FastAPI) ──> data/jobs.db (SQLite)
                                             │                    ▲
                                             └──> Gmail           │
                              scraper (jobos scrape) ─────────────┘
```

The browser only talks to the web server, which passes `/backend/*` to the API. So
the login cookie stays on one site and the API needs no public address.

## Where things are

| Path | Job |
| --- | --- |
| `src/job_hunt/api/` | HTTP: routes, request and response models, error answers |
| `src/job_hunt/tracker/` | The rules: stages, reminders, drafts, weekly review |
| `src/job_hunt/auth/` | Password, sessions, login throttle |
| `src/job_hunt/scrapers/`, `pipeline/` | Find, clean, de-duplicate and score jobs |
| `src/job_hunt/followup/` | Gmail sending, and the older command-line follow-up engine |
| `src/job_hunt/db_migrate.py` | Database changes, applied at start |
| `web/lib/jobs-context.tsx` | All job state in the browser |
| `web/components/` | Screens |

Routes stay thin: they check the request, call `tracker/`, and return a model.

## Main decisions

**One record per job.** `TrackerState` holds what you did with a job: stage, skipped,
snoozed, interview and offer details. `TrackerEvent` keeps the history, which feeds
the activity list and the weekly review.

**The server is the only truth.** The browser shows a change at once, saves it, and
puts it back with a message if saving fails. It never invents jobs or scores: a job
without a score shows "—".

**Reminders follow the job.** They are worked out from its state, so moving a job on
closes the ones that no longer apply.

| When | Reminder |
| --- | --- |
| Saved for 5 days | Apply or let it go |
| Applied for 7 days | First follow-up |
| 6 days after that | Second follow-up |
| 21 days without a reply | Decide whether to close it |
| 1 day before an interview | Prepare |
| 2 days before an offer deadline | Decide |

**An email is never sent twice.** A draft is claimed in the database before Gmail is
called, and the call is not retried. If the answer is lost, the draft becomes
"uncertain" and you say whether it arrived.

**Login.** One password, stored as a salted hash. The session cookie is hidden from
scripts and only its hash is stored. Repeated wrong passwords are slowed down. Every
route needs login except health checks and login itself.

**Time.** Stored in UTC and sent with a `Z`. The browser shows local time, and the
weekly review uses your time zone.

**Errors and logs.** Every error has the same JSON shape and a request id, which is
also in the logs and the `X-Request-ID` header. Email text is not logged.

## Tests

- `tests/`: rules, API, migrations, command line. Each run uses a temporary database.
- `web/e2e/`: the daily loop in a real browser against the real API.
- `.github/workflows/ci.yml` runs both, and starts the Docker setup.
