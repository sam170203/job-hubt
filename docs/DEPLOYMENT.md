# Deployment

## Settings (`.env`)

| Name | Default | Use |
| --- | --- | --- |
| `JOBOS_PORT` | `3000` | Port of the website (Docker) |
| `JOBOS_SENDER_NAME` | the author's name | Your name at the end of emails. Set this. |
| `JOBOS_COOKIE_SECURE` | off | Set to `1` when you use HTTPS |
| `JOBOS_LOG_FORMAT` | `text` | `json` for log tools (on in Docker) |
| `JOB_HUNT_DATA_DIR` | `./data` | Where everything is stored (fixed in Docker) |
| `GMAIL_CLIENT_SECRETS_PATH` | — | See the README |

`JOBOS_AUTH_DISABLED=1` turns login off. Use it only for local development.

## First start

Follow "Start it (Docker)" in the README. On Linux the containers run as user 1000,
so that user must be able to write to `data/`: `sudo chown -R 1000 data`.

If you already have a `data/` folder, copy it first. The database is updated when
the API starts.

## Using it from other devices

By default only this computer can open the site. To reach it from elsewhere, put an
HTTPS proxy such as Caddy in front:

```
jobs.example.com {
    reverse_proxy 127.0.0.1:3000
}
```

Then set `JOBOS_COOKIE_SECURE=1` and run `docker compose up --detach`. Do not open
port 3000 to the internet without HTTPS: your password would travel in the clear.

## Backup and restore

```bash
docker compose exec api jobos backup /data/backup-$(date +%F).db
```

Copy that file and `data/resumes/` somewhere else. Do not copy `jobs.db` directly
while the app is running; recent changes may be in a second file.

To restore:

```bash
docker compose down
rm -f data/jobs.db-wal data/jobs.db-shm
cp backup.db data/jobs.db
docker compose up --detach
```

## Update

Make a backup, then:

```bash
git pull
docker compose up --build --detach
```

To go back, check out the old version, restore the backup, and start again.

## Checking on it

```bash
docker compose ps
docker compose logs --follow api scraper
curl http://localhost:3000/backend/readyz
```

`/healthz` says the API is running. `/readyz` also checks the database.

## Without Docker

```bash
uv sync --no-dev
uv run uvicorn job_hunt.api.app:app --port 8000

cd web && pnpm install && JOBOS_API_URL=http://localhost:8000 pnpm build
cp -r .next/static .next/standalone/.next/ && cp -r public .next/standalone/
PORT=3000 HOSTNAME=127.0.0.1 node .next/standalone/server.js
```

`JOBOS_API_URL` is fixed at build time. Run the API as one process. For the daily
search, use cron with `scripts/run_scrapers.sh`.
