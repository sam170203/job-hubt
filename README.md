# JobOS

A private job-hunt app for one person. It collects job posts, scores them against
your resumes, and helps you act on them every day: apply, save, skip or snooze,
get reminders, write follow-up emails, and review each week.

Your data stays in one folder on your computer. **An email goes out only when you
press send.**

## Start it (Docker)

```bash
cp .env.example .env
docker compose up --build --detach --wait api web
docker compose run --rm api jobos set-password      # choose your password
docker compose up --detach                          # also starts the daily job search
```

Open <http://localhost:3000>. More in [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

## Start it (development)

Needs [uv](https://docs.astral.sh/uv/), Node 22 and pnpm 12.

```bash
uv sync
uv run jobos set-password
uv run uvicorn job_hunt.api.app:app --reload        # terminal 1, port 8000
cd web && pnpm install && pnpm dev                  # terminal 2, port 3000
```

## Commands

| Command | What it does |
| --- | --- |
| `jobos scrape` | Find new jobs and add them to your inbox |
| `jobos scrape --source hn careers` | Search only some sources |
| `jobos set-password` | Set or change the password; signs everyone out |
| `jobos backup FILE` | Copy the database safely while it is in use |

Run them with `uv run` in front, or `docker compose run --rm api` in Docker.
What to search for is set in `config/*.yaml`.

## Gmail (optional)

1. In [Google Cloud](https://console.cloud.google.com), create a project, enable the
   Gmail API, and create an OAuth client of type **Desktop App**. Download its JSON file.
2. Put the path in `.env` as `GMAIL_CLIENT_SECRETS_PATH`.
3. `uv run python scripts/setup_gmail.py` lets JobOS **read** job emails.
4. `uv run python scripts/setup_gmail.py --send` also lets it **send** emails you approve.

A browser opens, so run these on your own computer. The two permissions are saved
separately in `data/`; without them you can still write drafts and copy them.

## Tests

```bash
uv run ruff check . && uv run mypy && uv run pytest
cd web && pnpm lint && pnpm typecheck && pnpm e2e:build && pnpm e2e
```

`pnpm e2e` drives a real browser against the real API with a throwaway database.
Run `pnpm exec playwright install chromium` once before it.

## More

- [How it is built](docs/ARCHITECTURE.md)
- [Running it for real: HTTPS, backups, updates](docs/DEPLOYMENT.md)
- [A 5-minute demo](docs/DEMO.md)
- [Known limitations](docs/LIMITATIONS.md)
