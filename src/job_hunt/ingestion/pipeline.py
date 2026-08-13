from __future__ import annotations

import json
import logging
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select

from job_hunt.db import session_scope
from job_hunt.ingestion.adapters.greenhouse import GreenhouseAdapter
from job_hunt.ingestion.adapters.lever import LeverAdapter
from job_hunt.ingestion.adapters.wellfound import WellfoundAdapter
from job_hunt.ingestion.dedup import dedup
from job_hunt.ingestion.models import IngestedJob, IngestionError
from job_hunt.ingestion.records import JobRecord, derive_fields, validate_record
from job_hunt.ingestion.scorer import compute_priority_score

log = logging.getLogger(__name__)

ADAPTER_REGISTRY: dict[str, type] = {
    "greenhouse": GreenhouseAdapter,
    "lever": LeverAdapter,
    "wellfound": WellfoundAdapter,
}


def run_ingestion(source_names: list[str] | None = None) -> dict[str, Any]:
    if source_names is None:
        source_names = list(ADAPTER_REGISTRY.keys())

    metrics: dict[str, Any] = {
        "sources_run": [],
        "total_found": 0,
        "total_new": 0,
        "total_duplicates": 0,
        "total_errors": 0,
    }

    for source_name in source_names:
        source_result = _ingest_source(source_name)
        metrics["sources_run"].append(source_result)
        metrics["total_found"] += source_result.get("found", 0)
        metrics["total_new"] += source_result.get("new", 0)
        metrics["total_duplicates"] += source_result.get("duplicates", 0)
        metrics["total_errors"] += source_result.get("errors", 0)

    return metrics


def _ingest_source(source_name: str) -> dict[str, Any]:
    adapter_cls = ADAPTER_REGISTRY.get(source_name)
    if adapter_cls is None:
        return {"source": source_name, "error": f"Unknown source: {source_name}",
                "found": 0, "new": 0, "duplicates": 0, "errors": 0}

    adapter = adapter_cls()
    result: dict[str, Any] = {"source": source_name, "found": 0, "new": 0,
                               "duplicates": 0, "errors": 0}

    try:
        raw_records = []
        for raw in adapter.discover():
            result["found"] += 1
            record = adapter.normalize(raw)
            if record is None:
                continue
            valid, err_msg = validate_record(record)
            if not valid:
                _log_error(source_name, raw, err_msg or "validation failed")
                result["errors"] += 1
                continue
            raw_records.append(record)

        log.info("Source %s: %d raw records fetched, %d valid after normalize+validate",
                 source_name, result["found"], len(raw_records))

        existing = _load_existing(source_name)
        deduped = dedup(raw_records, existing)
        result["duplicates"] = len(raw_records) - len(deduped)
        log.info("Source %s: %d after dedup (%d duplicates removed)",
                 source_name, len(deduped), result["duplicates"])

        new_count = _persist_records(deduped, existing)
        result["new"] = new_count

    except Exception as e:
        log.error("Source %s failed with exception: %s", source_name, e)
        result["error"] = str(e)
    finally:
        adapter.close()

    return result


def _load_existing(source: str) -> list[dict[str, Any]]:
    with session_scope() as s:
        rows = s.execute(
            select(
                IngestedJob.company,
                IngestedJob.title,
                IngestedJob.location,
                IngestedJob.apply_url,
                IngestedJob.posted_at,
            ).where(IngestedJob.source == source)
        ).all()
        return [
            {
                "company": r.company,
                "title": r.title,
                "location": r.location,
                "apply_url": r.apply_url,
                "posted_at": r.posted_at,
            }
            for r in rows
        ]


def _persist_records(records: list[JobRecord], existing: list[dict]) -> int:
    new_count = 0
    with session_scope() as s:
        for record in records:
            record = derive_fields(record)
            priority_score = compute_priority_score(record)
            job_id = _make_job_id(record)

            existing_row = s.execute(
                select(IngestedJob).where(IngestedJob.id == job_id)
            ).scalar_one_or_none()

            if existing_row:
                existing_row.title = record.title
                existing_row.location = record.location
                existing_row.remote = record.remote
                existing_row.salary_min = record.salary_min
                existing_row.salary_max = record.salary_max
                existing_row.skills = json.dumps(record.skills) if record.skills else None
                existing_row.description = record.description
                existing_row.updated_at = datetime.now(UTC)
                existing_row.priority_score = priority_score
                existing_row.seniority = record.seniority
                existing_row.category = record.category
            else:
                new = IngestedJob(
                    id=job_id,
                    source=record.source,
                    source_job_id=record.source_job_id,
                    source_company=record.source_company,
                    company=record.company,
                    title=record.title,
                    location=record.location,
                    remote=record.remote,
                    salary_min=record.salary_min,
                    salary_max=record.salary_max,
                    salary_currency=record.salary_currency,
                    priority_score=priority_score,
                    skills=json.dumps(record.skills) if record.skills else None,
                    description=record.description,
                    apply_url=record.apply_url,
                    source_url=record.source_url,
                    posted_at=record.posted_at,
                    discovered_at=record.discovered_at or datetime.now(UTC),
                    updated_at=datetime.now(UTC),
                    seniority=record.seniority,
                    category=record.category,
                    is_active=1,
                )
                s.add(new)
                new_count += 1
    return new_count


def _log_error(source: str, raw_payload: Any, error_msg: str) -> None:
    with session_scope() as s:
        s.add(IngestionError(
            source=source,
            raw_payload=json.dumps(raw_payload, default=str),
            error_msg=error_msg,
            created_at=datetime.now(UTC),
        ))


def _make_job_id(record: JobRecord) -> str:
    return f"{record.source}_{record.company.lower().replace(' ', '_')}_{record.source_job_id}"
