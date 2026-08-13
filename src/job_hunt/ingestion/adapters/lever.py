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

BASE_URL = "https://api.lever.co/v0/postings"

LEVER_SLUGS: list[str] = [
    "figma", "ramp", "netflix", "brex", "palantir", "reddit", "notion", "supabase",
    "mercury", "scale", "perplexity", "cursor", "fly", "neon", "render",
    "groq", "warp", "vapi", "loom", "modal", "linear", "huggingface", "discord",
]

RETRY_DELAYS = [1, 2, 4, 8, 16]


class LeverAdapter:
    source = "lever"

    def __init__(self, slugs: list[str] | None = None, client: httpx.Client | None = None):
        self.slugs = slugs or LEVER_SLUGS
        self._client = client or httpx.Client(timeout=30.0)

    def discover(
        self,
        since: datetime | None = None,
    ) -> Generator[dict, None, None]:
        for slug in self.slugs:
            offset = 0
            limit = 100
            while True:
                url = f"{BASE_URL}/{slug}?mode=json&limit={limit}&offset={offset}"
                data = self._fetch(url, slug)
                if data is None:
                    break
                if not isinstance(data, list) or len(data) == 0:
                    break
                for posting in data:
                    yield {"slug": slug, "posting": posting}
                if len(data) < limit:
                    break
                offset += limit

    def _fetch(self, url: str, slug: str) -> list | None:
        for _attempt, delay in enumerate(RETRY_DELAYS):
            try:
                resp = self._client.get(url)
                if resp.status_code == 429:
                    log.warning("Rate limited on %s, retrying in %ds", slug, delay)
                    time.sleep(delay)
                    continue
                if resp.status_code == 404:
                    log.debug("Lever board not found: %s", slug)
                    return None
                resp.raise_for_status()
                return resp.json()
            except httpx.HTTPStatusError as e:
                if e.response.status_code == 429:
                    time.sleep(delay)
                    continue
                log.warning("HTTP error for %s: %s", slug, e)
                return None
            except httpx.RequestError as e:
                log.warning("Request error for %s: %s", slug, e)
                time.sleep(delay)
                continue
        log.error("Failed to fetch %s after %d retries", slug, len(RETRY_DELAYS))
        return None

    def normalize(self, raw: dict) -> JobRecord | None:
        slug: str = raw.get("slug", "")
        posting: dict = raw.get("posting", {})
        if not posting or not slug:
            return None

        posting_id = posting.get("id")
        if not posting_id:
            return None

        categories = posting.get("categories") or {}
        all_locations = categories.get("allLocations") or []
        location = all_locations[0] if all_locations else categories.get("location")

        workplace_type = posting.get("workplaceType")

        salary_range = posting.get("salaryRange") or {}
        salary_min = salary_range.get("min")
        salary_max = salary_range.get("max")
        salary_currency = salary_range.get("currency", "USD")

        description_parts = []
        desc_html = posting.get("description") or ""
        if desc_html:
            description_parts.append(strip_html(desc_html) or "")
        for lst in posting.get("lists", []):
            content = lst.get("content", "")
            if content:
                description_parts.append(strip_html(content) or "")
        description = "\n\n".join(p for p in description_parts if p) or None
        skills = extract_skills(description) if description else []

        posted_at: datetime | None = None
        created_at_ms = posting.get("createdAt")
        if created_at_ms:
            from contextlib import suppress
            with suppress(ValueError, TypeError, OSError):
                posted_at = datetime.fromtimestamp(created_at_ms / 1000, tz=UTC)

        apply_url = posting.get("applyUrl") or ""
        hosted_url = posting.get("hostedUrl") or ""

        return JobRecord(
            source=self.source,
            source_job_id=str(posting_id),
            source_company=slug,
            company=humanize_company(slug),
            title=(posting.get("text") or "").strip(),
            location=location,
            remote=classify_remote(location, workplace_type),
            salary_min=salary_min,
            salary_max=salary_max,
            salary_currency=salary_currency,
            skills=skills,
            description=description,
            apply_url=apply_url,
            source_url=hosted_url or apply_url,
            posted_at=posted_at,
            discovered_at=datetime.now(UTC),
        )

    def health(self) -> bool:
        try:
            resp = self._client.get(f"{BASE_URL}/figma?mode=json&limit=1", timeout=10)
            return resp.status_code == 200
        except httpx.RequestError:
            return False

    def close(self) -> None:
        self._client.close()
