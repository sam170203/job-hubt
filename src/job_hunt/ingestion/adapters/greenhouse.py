from __future__ import annotations

import logging
import time
from collections.abc import Generator
from datetime import UTC, datetime

import httpx

from job_hunt.ingestion.normalize import (
    classify_remote,
    extract_skills,
    humanize_company,
    strip_html,
)
from job_hunt.ingestion.records import JobRecord

log = logging.getLogger(__name__)

BASE_URL = "https://boards-api.greenhouse.io/v1/boards"

GREENHOUSE_TOKENS: list[str] = [
    "stripe", "vercel", "linear", "figma", "supabase", "modal", "perplexity",
    "scale", "neon", "render", "fly", "groq", "warp", "vapi", "anthropic",
    "openai", "ramp", "mercury", "notion", "datadog", "cloudflare", "atlassian",
    "huggingface", "loom", "cursor", "discord", "coinbase", "palantir", "airbnb",
    "pinterest", "slack", "sentry", "hashicorp", "gitlab", "netlify", "deno",
    "databricks", "mongodb", "confluent", "redpanda", "cockroach",
    "pinia", "railway", "trigger", "clerk",
]

RETRY_DELAYS = [1, 2, 4, 8, 16]


class GreenhouseAdapter:
    source = "greenhouse"

    def __init__(self, tokens: list[str] | None = None, client: httpx.Client | None = None):
        self.tokens = tokens or GREENHOUSE_TOKENS
        self._client = client or httpx.Client(timeout=30.0)

    def discover(
        self,
        since: datetime | None = None,
    ) -> Generator[dict, None, None]:
        for token in self.tokens:
            page = 1
            while True:
                url = f"{BASE_URL}/{token}/jobs?content=true&page={page}"
                data = self._fetch(url, token)
                if data is None:
                    break
                jobs = data.get("jobs", [])
                if not jobs:
                    break
                for job in jobs:
                    yield {"token": token, "job": job}
                page += 1

    def _fetch(self, url: str, token: str) -> dict | None:
        for _attempt, delay in enumerate(RETRY_DELAYS):
            try:
                resp = self._client.get(url)
                if resp.status_code == 429:
                    log.warning("Rate limited on %s, retrying in %ds", token, delay)
                    time.sleep(delay)
                    continue
                if resp.status_code == 404:
                    log.debug("Board not found: %s", token)
                    return None
                resp.raise_for_status()
                return resp.json()
            except httpx.HTTPStatusError as e:
                if e.response.status_code == 429:
                    time.sleep(delay)
                    continue
                log.warning("HTTP error for %s: %s", token, e)
                return None
            except httpx.RequestError as e:
                log.warning("Request error for %s: %s", token, e)
                time.sleep(delay)
                continue
        log.error("Failed to fetch %s after %d retries", token, len(RETRY_DELAYS))
        return None

    def normalize(self, raw: dict) -> JobRecord | None:
        token: str = raw.get("token", "")
        job: dict = raw.get("job", {})
        if not job or not token:
            return None

        job_id = job.get("id")
        if job_id is None:
            return None

        offices = job.get("offices", [])
        first_office = offices[0] if offices else {}
        location_name = first_office.get("location") or ""
        loc_obj = job.get("location") or {}
        location = location_name or loc_obj.get("name") or None

        content_html = job.get("content") or ""
        description = strip_html(content_html)
        skills = extract_skills(description) if description else []

        updated_at: datetime | None = None
        updated_raw = job.get("updated_at")
        if updated_raw:
            from contextlib import suppress
            with suppress(ValueError, TypeError):
                updated_at = datetime.fromisoformat(updated_raw.replace("Z", "+00:00"))

        apply_url = job.get("absolute_url") or ""

        return JobRecord(
            source=self.source,
            source_job_id=str(job_id),
            source_company=token,
            company=humanize_company(token),
            title=(job.get("title") or "").strip(),
            location=location,
            remote=classify_remote(location),
            skills=skills,
            description=description,
            apply_url=apply_url,
            source_url=apply_url,
            discovered_at=datetime.now(UTC),
            updated_at=updated_at,
        )

    def health(self) -> bool:
        try:
            resp = self._client.get(f"{BASE_URL}/stripe/jobs?content=true", timeout=10)
            return resp.status_code == 200
        except httpx.RequestError:
            return False

    def close(self) -> None:
        self._client.close()
