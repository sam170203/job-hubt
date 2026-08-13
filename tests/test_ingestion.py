from __future__ import annotations

from datetime import UTC, datetime

from job_hunt import db
from job_hunt.ingestion.normalize import (
    classify_category,
    classify_remote,
    extract_seniority,
    extract_skills,
    humanize_company,
    strip_html,
)
from job_hunt.ingestion.records import JobRecord, derive_fields, validate_record
from job_hunt.ingestion.scorer import compute_priority_score


def test_strip_html(tmp_data_dir) -> None:
    assert strip_html("<p>Hello &amp; welcome</p>") == "Hello & welcome"
    assert strip_html(None) is None
    assert strip_html("plain text") == "plain text"


def test_classify_remote(tmp_data_dir) -> None:
    assert classify_remote("Remote, Global") == 2
    assert classify_remote("San Francisco, CA") == 0
    assert classify_remote(None) == -1
    assert classify_remote("Hybrid — 3 days in office") == 1
    assert classify_remote("Anywhere in the world") == 2


def test_classify_remote_with_workplace(tmp_data_dir) -> None:
    assert classify_remote("NYC", "remote") == 2
    assert classify_remote("NYC", "hybrid") == 1
    assert classify_remote("NYC", "onsite") == 0


def test_extract_seniority(tmp_data_dir) -> None:
    assert extract_seniority("Senior Software Engineer") == "senior"
    assert extract_seniority("Software Engineer") is None
    assert extract_seniority("Principal Architect") == "principal"
    assert extract_seniority("Staff Engineer") == "staff"
    assert extract_seniority("Founding Engineer") == "senior"
    assert extract_seniority("Junior Developer") == "junior"


def test_classify_category(tmp_data_dir) -> None:
    assert classify_category("Backend Engineer", ["Python", "Postgres"]) == "backend"
    assert classify_category("Frontend Engineer", ["React", "CSS"]) == "frontend"
    assert classify_category("ML Engineer", ["PyTorch"]) == "ml"
    assert classify_category("DevOps Engineer", ["Kubernetes"]) == "infra"
    assert classify_category("Generic Title", []) is None


def test_extract_skills(tmp_data_dir) -> None:
    skills = extract_skills("We use Python, Rust, and Kubernetes")
    assert "Python" in skills
    assert "Rust" in skills
    assert "Kubernetes" in skills
    assert extract_skills(None) == []


def test_humanize_company(tmp_data_dir) -> None:
    assert humanize_company("stripe") == "Stripe"
    assert humanize_company("api") == "API"
    assert humanize_company("linear") == "Linear"


def test_validate_record(tmp_data_dir) -> None:
    valid = JobRecord(
        source="greenhouse",
        source_job_id="1",
        source_company="stripe",
        company="Stripe",
        title="Engineer",
        apply_url="https://example.com",
    )
    ok, err = validate_record(valid)
    assert ok and err is None

    bad = JobRecord(
        source="greenhouse",
        source_job_id="1",
        source_company="x",
        company="",
        title="Engineer",
        apply_url="https://example.com",
    )
    ok, err = validate_record(bad)
    assert not ok and "company" in err

    bad2 = JobRecord(
        source="greenhouse",
        source_job_id="1",
        source_company="x",
        company="Co",
        title="",
        apply_url="https://example.com",
    )
    ok, err = validate_record(bad2)
    assert not ok and "title" in err

    bad3 = JobRecord(
        source="greenhouse",
        source_job_id="1",
        source_company="x",
        company="Co",
        title="Engineer",
        apply_url="",
    )
    ok, err = validate_record(bad3)
    assert not ok and "apply_url" in err


def test_derive_fields(tmp_data_dir) -> None:
    record = JobRecord(
        source="greenhouse",
        source_job_id="1",
        source_company="stripe",
        company="Stripe",
        title="Senior Software Engineer, Infrastructure",
        skills=["Python", "Kubernetes"],
        apply_url="https://example.com",
    )
    derived = derive_fields(record)
    assert derived.seniority == "senior"
    assert derived.category == "infra"


def test_priority_score(tmp_data_dir) -> None:
    record = JobRecord(
        source="greenhouse",
        source_job_id="1",
        source_company="stripe",
        company="Stripe",
        title="Backend Engineer",
        skills=["Python", "Postgres", "Kubernetes"],
        apply_url="https://example.com",
        posted_at=datetime.now(UTC),
        remote=2,
    )
    score = compute_priority_score(record, user_skills={"python", "postgres", "kubernetes"})
    assert 75 <= score <= 100, f"Expected high score for fresh matching job, got {score}"

    old_record = JobRecord(
        source="greenhouse",
        source_job_id="2",
        source_company="stripe",
        company="Stripe",
        title="Backend Engineer",
        skills=["Ruby", "MySQL"],
        apply_url="https://example.com",
        posted_at=datetime(2025, 1, 1, tzinfo=UTC),
        remote=0,
    )
    # Ensure old_record has an old date
    from datetime import timedelta
    old_record.posted_at = datetime.now(UTC) - timedelta(days=30)
    low_score = compute_priority_score(old_record, user_skills={"python", "postgres"})
    assert low_score < 50, f"Expected low score for old non-matching job, got {low_score}"


def test_ingested_jobs_table_created(tmp_data_dir) -> None:
    db.reset_engine_for_testing()
    db.init_db()
    eng = db.get_engine()
    insp = __import__("sqlalchemy").inspect(eng)
    assert "ingested_jobs" in set(insp.get_table_names())
    assert "ingestion_errors" in set(insp.get_table_names())
    assert "discovery_candidates" in set(insp.get_table_names())


def test_scheduler_state_persistence(tmp_data_dir) -> None:
    from job_hunt.ingestion.scheduler import SchedulerState, SourceState, load_state, save_state

    state = SchedulerState()
    state.sources["test"] = SourceState(last_run=100.0, next_run=200.0)
    save_state(state)

    loaded = load_state()
    assert "test" in loaded.sources
    assert loaded.sources["test"].last_run == 100.0
    assert loaded.sources["test"].next_run == 200.0


def test_dedup_exact_url(tmp_data_dir) -> None:
    from job_hunt.ingestion.dedup import dedup

    a = JobRecord(source="greenhouse", source_job_id="1", source_company="s",
                  company="Stripe", title="Engineer", apply_url="https://example.com/1")
    b = JobRecord(source="lever", source_job_id="2", source_company="s",
                  company="Stripe", title="Engineer", apply_url="https://example.com/1")

    result = dedup([a, b], [])
    assert len(result) == 1, "Exact URL match should dedup"


def test_dedup_same_company_title_location(tmp_data_dir) -> None:
    from job_hunt.ingestion.dedup import dedup

    a = JobRecord(source="greenhouse", source_job_id="1", source_company="s",
                  company="Stripe", title="Senior Software Engineer", location="SF",
                  apply_url="https://a.com")
    b = JobRecord(source="lever", source_job_id="2", source_company="s",
                  company="Stripe", title="Sr. Software Engineer", location="SF",
                  apply_url="https://b.com")

    result = dedup([a, b], [])
    assert len(result) == 1, "Same company+norm title+location should dedup"


def test_dedup_different_jobs_not_merged(tmp_data_dir) -> None:
    from job_hunt.ingestion.dedup import dedup

    a = JobRecord(source="greenhouse", source_job_id="1", source_company="s",
                  company="Stripe", title="Backend Engineer", location="SF",
                  apply_url="https://a.com")
    b = JobRecord(source="greenhouse", source_job_id="2", source_company="s",
                  company="Stripe", title="Frontend Engineer", location="SF",
                  apply_url="https://b.com")

    result = dedup([a, b], [])
    assert len(result) == 2, "Different jobs at same company should not dedup"


def test_dedup_against_existing(tmp_data_dir) -> None:
    from job_hunt.ingestion.dedup import dedup

    existing = [{"company": "Stripe", "title": "Engineer", "location": "SF",
                 "apply_url": "https://old.com", "posted_at": None}]
    a = JobRecord(source="greenhouse", source_job_id="1", source_company="s",
                  company="Stripe", title="Engineer", location="SF",
                  apply_url="https://new.com")

    result = dedup([a], existing)
    assert len(result) == 0, "Should dedup against existing records"


def test_pipeline_persist_and_idempotent(tmp_data_dir) -> None:
    db.reset_engine_for_testing()
    db.init_db()

    from sqlalchemy import select

    from job_hunt.db import session_scope
    from job_hunt.ingestion.models import IngestedJob
    from job_hunt.ingestion.pipeline import _load_existing, _persist_records

    records = [
        JobRecord(source="greenhouse", source_job_id="1", source_company="s",
                  company="Stripe", title="Backend Engineer",
                  skills=["Python", "Postgres"],
                  apply_url="https://stripe.com/jobs/1",
                  discovered_at=datetime.now(UTC)),
        JobRecord(source="greenhouse", source_job_id="2", source_company="s",
                  company="Vercel", title="Frontend Engineer",
                  skills=["React", "TypeScript"],
                  apply_url="https://vercel.com/jobs/2",
                  discovered_at=datetime.now(UTC)),
    ]

    existing = _load_existing("greenhouse")
    new_count = _persist_records(records, existing)
    assert new_count == 2, f"Expected 2 new, got {new_count}"

    with session_scope() as s:
        count = s.execute(select(IngestedJob)).scalars().all()
        assert len(count) == 2

    # Idempotent: second run should insert 0
    existing2 = _load_existing("greenhouse")
    new_count2 = _persist_records(records, existing2)
    assert new_count2 == 0, f"Expected 0 on re-run, got {new_count2}"


def test_scorer_monotonic_freshness(tmp_data_dir) -> None:
    from job_hunt.ingestion.scorer import _freshness_score

    scores = [_freshness_score(d) for d in range(0, 35)]
    for i in range(1, len(scores)):
        assert scores[i] <= scores[i - 1] + 0.001, (
            f"Freshness increased at day {i}: {scores[i-1]} -> {scores[i]}"
        )
