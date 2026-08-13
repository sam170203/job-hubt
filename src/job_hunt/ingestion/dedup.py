from __future__ import annotations

import re
from datetime import UTC, datetime
from typing import Any

from job_hunt.ingestion.records import JobRecord

MERGE_WINDOW_DAYS = 30


def _normalize_title(title: str) -> str:
    title = title.lower()
    title = re.sub(r"[-–—/]", " ", title)
    title = re.sub(r"\bsr\.?\b", "senior", title)
    title = re.sub(r"\bjr\.?\b", "junior", title)
    title = re.sub(r"[^a-z0-9\s]", "", title)
    return re.sub(r"\s+", " ", title).strip()


def _jaccard_similarity(a: str, b: str) -> float:
    tokens_a = set(a.lower().split())
    tokens_b = set(b.lower().split())
    if not tokens_a or not tokens_b:
        return 0.0
    intersection = tokens_a & tokens_b
    union = tokens_a | tokens_b
    return len(intersection) / len(union)


def _fingerprint(record: JobRecord) -> str:
    return f"{record.company.lower().strip()}|{_normalize_title(record.title)}"


def dedup(records: list[JobRecord], existing: list[dict[str, Any]]) -> list[JobRecord]:
    merged: list[JobRecord] = []
    seen_fingerprints: set[str] = set()

    existing_lookup: dict[str, list[dict]] = {}
    for ex in existing:
        key = f"{ex.get('company', '').lower()}|{_normalize_title(ex.get('title', ''))}"
        existing_lookup.setdefault(key, []).append(ex)

    for record in records:
        fp = _fingerprint(record)

        # Rule 1: Exact URL match
        if record.apply_url:
            url_match = [e for e in existing if e.get("apply_url") == record.apply_url]
            if url_match:
                continue

        # Rule 2-3: Same company + same normalized title + same location/remote
        existing_for_company = existing_lookup.get(fp, [])
        if existing_for_company:
            is_dup = False
            for ex in existing_for_company:
                ex_loc = (ex.get("location") or "").lower().strip()
                rec_loc = (record.location or "").lower().strip()
                if ex_loc == rec_loc:
                    is_dup = True
                    break
                # Rule 3: remote + remote → merge
                if _is_remote(ex_loc) and _is_remote(rec_loc):
                    is_dup = True
                    break
            if is_dup:
                continue

        # Rule 4: Same company + fuzzy title (Jaccard > 0.8) + same location → flag
        for ex in existing:
            ex_company_lower = (ex.get("company") or "").lower().strip()
            rec_company_lower = record.company.lower().strip()
            if ex_company_lower != rec_company_lower:
                continue
            ex_title_normalized = _normalize_title(ex.get("title", ""))
            rec_title_normalized = _normalize_title(record.title)
            similarity = _jaccard_similarity(ex_title_normalized, rec_title_normalized)
            if similarity > 0.8:
                ex_loc = (ex.get("location") or "").lower().strip()
                rec_loc = (record.location or "").lower().strip()
                if ex_loc == rec_loc or (not ex_loc and not rec_loc):
                    continue  # treat as duplicate

        # Rule 5: Same company + same title + time window > 30 days → repost
        for ex in existing:
            ex_company_lower = (ex.get("company") or "").lower().strip()
            rec_company_lower = record.company.lower().strip()
            if ex_company_lower != rec_company_lower:
                continue
            ex_title_norm = _normalize_title(ex.get("title", ""))
            rec_title_norm = _normalize_title(record.title)
            if ex_title_norm == rec_title_norm:
                ex_posted = ex.get("posted_at")
                if ex_posted and record.posted_at:
                    delta = abs((record.posted_at - ex_posted).days)
                    if delta > MERGE_WINDOW_DAYS:
                        pass  # repost, keep the new one

        if fp not in seen_fingerprints:
            seen_fingerprints.add(fp)
            merged.append(record)

    return merged


def _is_remote(location: str) -> bool:
    if not location:
        return False
    remote_keywords = ["remote", "anywhere", "global", "home", "virtual"]
    return any(k in location for k in remote_keywords)


def merge_records(a: JobRecord, b: JobRecord) -> JobRecord:
    posted = a.posted_at if a.posted_at else b.posted_at
    if a.posted_at and b.posted_at:
        posted = min(a.posted_at, b.posted_at)
    description = a.description or b.description or ""
    if b.description and len(b.description) > len(description or ""):
        description = b.description
    a_urls = [u for u in [a.apply_url, b.apply_url] if u]
    return JobRecord(
        source=a.source,
        source_job_id=a.source_job_id,
        source_company=a.source_company,
        company=a.company,
        title=a.title,
        location=a.location or b.location,
        remote=a.remote if a.remote != -1 else b.remote,
        salary_min=a.salary_min or b.salary_min,
        salary_max=a.salary_max or b.salary_max,
        salary_currency=a.salary_currency or b.salary_currency,
        skills=list(set(a.skills + b.skills)),
        description=description,
        apply_url=a_urls[0] if a_urls else "",
        source_url=a.source_url or b.source_url,
        posted_at=posted,
        discovered_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
