from __future__ import annotations

import logging
import os
import time
from collections.abc import Generator
from datetime import UTC, datetime

import httpx

from job_hunt.ingestion.normalize import extract_skills
from job_hunt.ingestion.records import JobRecord

log = logging.getLogger(__name__)

PARSEBOT_SCRAPER_ID = "210f9c61-c5df-4099-a373-a36fdf60c465"
PARSEBOT_BASE = "https://api.parse.bot/scraper"

ROLE_SLUGS = [
    "software-engineer", "backend-engineer", "frontend-engineer", "fullstack-engineer",
    "infrastructure-engineer", "data-engineer", "machine-learning-engineer",
    "devops-engineer", "security-engineer", "mobile-engineer", "engineering-manager",
]

LOCATION_SLUGS = [
    "remote", "san-francisco", "new-york", "seattle", "austin", "boston",
    "los-angeles", "chicago", "denver", "portland", "toronto", "london", "berlin",
]

RETRY_DELAYS = [1, 2, 4, 8, 16]


class WellfoundAdapter:
    source = "wellfound"

    def __init__(self, api_key: str | None = None, client: httpx.Client | None = None):
        self.api_key = api_key or os.getenv("WELLFOUND_API_KEY", "")
        self._client = client or httpx.Client(timeout=30.0)

    def discover(
        self,
        since: datetime | None = None,
    ) -> Generator[dict, None, None]:
        if not self.api_key:
            log.warning("WELLFOUND_API_KEY not set, skipping Wellfound")
            return

        headers = {"X-API-Key": self.api_key}
        for role in ROLE_SLUGS:
            for loc in LOCATION_SLUGS:
                page = 1
                while True:
                    url = (
                        f"{PARSEBOT_BASE}/{PARSEBOT_SCRAPER_ID}/search_jobs"
                        f"?role={role}&location={loc}&page={page}"
                    )
                    data = self._fetch(url, headers, f"{role}/{loc}")
                    if data is None:
                        break
                    jobs = data.get("jobs", [])
                    if not jobs:
                        break
                    yield from jobs
                    page += 1

    def _fetch(self, url: str, headers: dict, label: str) -> dict | None:
        for _attempt, delay in enumerate(RETRY_DELAYS):
            try:
                resp = self._client.get(url, headers=headers)
                if resp.status_code == 429:
                    log.warning("Rate limited on Wellfound %s, retrying in %ds", label, delay)
                    time.sleep(delay)
                    continue
                if resp.status_code == 404:
                    return None
                resp.raise_for_status()
                return resp.json()
            except httpx.HTTPStatusError as e:
                if e.response.status_code == 429:
                    time.sleep(delay)
                    continue
                log.warning("HTTP error for Wellfound %s: %s", label, e)
                return None
            except httpx.RequestError as e:
                log.warning("Request error for Wellfound %s: %s", label, e)
                time.sleep(delay)
                continue
        log.error("Failed Wellfound %s after retries", label)
        return None

    def normalize(self, raw: dict) -> JobRecord | None:
        if not raw or not raw.get("id"):
            return None

        startup = raw.get("startup") or {}
        salary = raw.get("salary") or {}

        remote_raw = raw.get("remote", False)
        remote_val = 2 if remote_raw else 0

        description = raw.get("description") or ""
        skills = extract_skills(description)

        posted_at: datetime | None = None
        posted_raw = raw.get("posted_at")
        if posted_raw:
            from contextlib import suppress
            with suppress(ValueError, TypeError):
                posted_at = datetime.fromisoformat(posted_raw.replace("Z", "+00:00"))

        apply_url = raw.get("apply_url") or ""

        return JobRecord(
            source=self.source,
            source_job_id=str(raw["id"]),
            source_company=startup.get("name", ""),
            company=startup.get("name", ""),
            title=(raw.get("title") or "").strip(),
            location=raw.get("location"),
            remote=remote_val,
            salary_min=salary.get("min"),
            salary_max=salary.get("max"),
            salary_currency=salary.get("currency", "USD"),
            skills=skills,
            description=description,
            apply_url=apply_url,
            source_url=apply_url,
            posted_at=posted_at,
            discovered_at=datetime.now(UTC),
        )

    def health(self) -> bool:
        if not self.api_key:
            return False
        try:
            headers = {"X-API-Key": self.api_key}
            role_loc = "software-engineer&location=remote"
            url = f"{PARSEBOT_BASE}/{PARSEBOT_SCRAPER_ID}/search_jobs?role={role_loc}&page=1"
            resp = self._client.get(url, headers=headers, timeout=10)
            return resp.status_code == 200
        except httpx.RequestError:
            return False

    def close(self) -> None:
        self._client.close()
