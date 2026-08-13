from __future__ import annotations

import logging
import re
from datetime import UTC, datetime
from typing import Any

import httpx

from job_hunt.ingestion.models import DiscoveryCandidate

log = logging.getLogger(__name__)

HN_HIRING_URL = "https://hacker-news.firebaseio.com/v0/item/42498345.json"

VC_PORTFOLIO_URLS: dict[str, str] = {
    "ycombinator": "https://www.ycombinator.com/companies/",
    "a16z": "https://a16z.com/portfolio/",
    "sequoia": "https://www.sequoia.com/our-companies/",
}

GREENHOUSE_TEST_URL = "https://boards-api.greenhouse.io/v1/boards/{token}/jobs?limit=1"
LEVER_TEST_URL = "https://api.lever.co/v0/postings/{slug}?mode=json&limit=1"


def run_discovery() -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []

    hn_companies = _discover_from_hn_hiring()
    candidates.extend(hn_companies)
    log.info("HN Hiring: found %d companies", len(hn_companies))


    return candidates


def _discover_from_hn_hiring() -> list[dict[str, Any]]:
    try:
        resp = httpx.get(HN_HIRING_URL, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        text = data.get("text", "")
    except Exception as e:
        log.warning("Failed to fetch HN Hiring thread: %s", e)
        return []

    candidates = []
    lines = text.split("\n")
    for line in lines:
        line = line.strip()
        if not line or line.startswith(">"):
            continue
        match = re.match(r"^\s*\*?\s*\|?\s*([A-Za-z][A-Za-z0-9\s&.-]+?)\s*\|", line)
        if match:
            name = match.group(1).strip()
            name = re.sub(r"\s+", " ", name)
            if 2 <= len(name) <= 60:
                candidates.append({
                    "company_name": name,
                    "discovered_from": "hn_hiring",
                    "discovered_at": datetime.now(UTC),
                })

    seen = set()
    unique = []
    for c in candidates:
        key = c["company_name"].lower()
        if key not in seen:
            seen.add(key)
            unique.append(c)
    return unique


def test_greenhouse_board(token: str) -> bool:
    try:
        resp = httpx.get(GREENHOUSE_TEST_URL.format(token=token), timeout=10)
        return resp.status_code == 200
    except httpx.RequestError:
        return False


def test_lever_board(slug: str) -> bool:
    try:
        resp = httpx.get(LEVER_TEST_URL.format(slug=slug), timeout=10)
        return resp.status_code == 200
    except httpx.RequestError:
        return False


def store_candidates(candidates: list[dict[str, Any]]) -> int:
    from job_hunt.db import session_scope
    from job_hunt.ingestion.models import DiscoveryCandidate

    stored = 0
    with session_scope() as s:
        for c in candidates:
            existing = s.query(DiscoveryCandidate).filter(
                DiscoveryCandidate.company_name == c["company_name"]
            ).first()
            if existing:
                continue
            s.add(DiscoveryCandidate(
                company_name=c["company_name"],
                discovered_from=c.get("discovered_from"),
                discovered_at=c.get("discovered_at", datetime.now(UTC)),
            ))
            stored += 1
    return stored


def run_full_discovery() -> dict[str, Any]:
    from job_hunt.db import session_scope

    candidates = run_discovery()
    stored = store_candidates(candidates)

    with session_scope() as s:
        unreviewed = s.query(DiscoveryCandidate).filter(
            DiscoveryCandidate.reviewed == 0
        ).count()
        total = s.query(DiscoveryCandidate).count()

    return {
        "candidates_found": len(candidates),
        "candidates_stored": stored,
        "unreviewed": unreviewed,
        "total": total,
    }
