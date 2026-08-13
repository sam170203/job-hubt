from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

KNOWN_SOURCES = frozenset({"greenhouse", "lever", "wellfound"})


@dataclass
class JobRecord:
    source: str
    source_job_id: str
    source_company: str

    company: str
    title: str
    location: str | None = None
    remote: int = -1
    salary_min: int | None = None
    salary_max: int | None = None
    salary_currency: str = "USD"

    skills: list[str] = field(default_factory=list)
    description: str | None = None

    apply_url: str = ""
    source_url: str = ""

    posted_at: datetime | None = None
    discovered_at: datetime | None = None
    updated_at: datetime | None = None

    seniority: str | None = None
    category: str | None = None

    def to_dict(self) -> dict[str, Any]:
        d = {f.name: getattr(self, f.name) for f in self.__dataclass_fields__.values()}
        for key in ("discovered_at", "posted_at", "updated_at"):
            v = d.get(key)
            if isinstance(v, datetime):
                d[key] = v.isoformat()
        return d


URL_REGEX = re.compile(r"^https?://", re.IGNORECASE)


def validate_record(record: JobRecord) -> tuple[bool, str | None]:
    if not record.title or not record.title.strip():
        return False, "title is empty"
    if not record.company or not record.company.strip():
        return False, "company is empty"
    if not record.apply_url or not URL_REGEX.match(record.apply_url):
        return False, "apply_url is missing or not an HTTP(S) URL"
    if record.source not in KNOWN_SOURCES:
        return False, f"unknown source: {record.source}"
    return True, None


def derive_fields(record: JobRecord) -> JobRecord:
    from job_hunt.ingestion.normalize import classify_category, extract_seniority

    record.seniority = extract_seniority(record.title)
    record.category = classify_category(record.title, record.skills)
    return record
