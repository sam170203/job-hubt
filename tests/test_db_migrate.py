from sqlalchemy import inspect, text

from job_hunt import db
from job_hunt.db_migrate import MIGRATIONS


def test_migrations_create_new_columns(tmp_data_dir):
    db.reset_engine_for_testing()
    db.init_db()
    eng = db.get_engine()
    insp = inspect(eng)
    cols = {c["name"] for c in insp.get_columns("jobs")}
    assert {"work_mode", "country", "india_state", "company_tier", "match_score", "hidden"} <= cols


def test_migrations_create_new_tables(tmp_data_dir):
    db.reset_engine_for_testing()
    db.init_db()
    eng = db.get_engine()
    insp = inspect(eng)
    tables = set(insp.get_table_names())
    assert {"company_blocklist", "saved_views", "schema_migrations"} <= tables


def test_migrations_idempotent(tmp_data_dir):
    db.reset_engine_for_testing()
    db.init_db()
    # Second init_db should be a no-op
    db.init_db()
    eng = db.get_engine()
    with eng.connect() as c:
        applied = c.execute(text("SELECT COUNT(*) FROM schema_migrations")).scalar()
    assert applied == len(MIGRATIONS)


def test_migration_3_adds_application_columns(tmp_data_dir):
    db.reset_engine_for_testing()
    db.init_db()
    with db.engine().connect() as conn:
        cols = {r[1] for r in conn.execute(text("PRAGMA table_info(applications)")).all()}
    assert {
        "interview_rounds",
        "offer_comp",
        "outcome_reason",
        "what_to_improve",
        "tags",
        "followup_sent_at",
        "days_to_reply",
    }.issubset(cols)


def test_upgrade_from_version_7_keeps_data_and_backfills(tmp_data_dir):
    """An existing user's database gains the workflow without losing anything."""
    from fastapi.testclient import TestClient

    db.init_db()
    with db.get_engine().begin() as c:
        for table in ("tracker_events", "reminders", "drafts", "auth_sessions", "auth_credentials"):
            c.execute(text(f"DROP TABLE {table}"))
        c.execute(text("ALTER TABLE tracker_states DROP COLUMN snoozed_until"))
        c.execute(text("DELETE FROM schema_migrations WHERE version = 8"))
        c.execute(text(
            "INSERT INTO jobs (id, source, company, title, url, scraped_at, status, hidden) "
            "VALUES (1, 't', 'Acme', 'SWE', 'u', '2026-01-01', 'new', 0)"
        ))
        c.execute(text(
            "INSERT INTO tracker_states (job_id, stage, saved_at, applied_at, hidden, position, "
            "updated_at) VALUES (1, 'Applied', '2026-01-01 00:00:00.000000', "
            "'2026-01-02 00:00:00.000000', 0, 1, '2026-01-02 00:00:00.000000')"
        ))
    db.reset_engine_for_testing()

    from job_hunt.api.app import app

    for _ in range(2):  # a second start must not duplicate anything
        with TestClient(app) as client:
            assert client.get("/api/applications").json()[0]["stage"] == "Applied"
            assert [r["kind"] for r in client.get("/api/reminders").json()] == ["no_reply"]
    with db.get_engine().connect() as c:
        assert c.execute(text("SELECT COUNT(*) FROM tracker_events")).scalar() == 2
