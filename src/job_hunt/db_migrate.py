"""Tiny additive-only migrations runner.

Each migration is a (version, description, callable) tuple. The callable receives
an open SQLAlchemy Connection. Migrations are applied in version order; already-applied
ones are skipped (tracked in the schema_migrations table).

Constraints:
- Additive only — no DROP/RENAME without a follow-up migration.
- Idempotent at the runner level — re-running init_db is safe.
- No down-migrations in v1.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime

from sqlalchemy import inspect, text
from sqlalchemy.engine import Connection, Engine

Migration = tuple[int, str, Callable[[Connection], None]]


def _ensure_schema_migrations(conn: Connection) -> None:
    conn.execute(
        text(
            "CREATE TABLE IF NOT EXISTS schema_migrations ("
            "  version INTEGER PRIMARY KEY,"
            "  applied_at DATETIME NOT NULL"
            ")"
        )
    )


def _applied(conn: Connection) -> set[int]:
    return {row[0] for row in conn.execute(text("SELECT version FROM schema_migrations"))}


def _column_exists(conn: Connection, table: str, col: str) -> bool:
    rows = conn.execute(text(f"PRAGMA table_info({table})")).all()
    return any(r[1] == col for r in rows)


def _add_col_if_missing(conn: Connection, table: str, col: str, sql_type: str) -> None:
    if not _column_exists(conn, table, col):
        conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col} {sql_type}"))


def _table_exists(conn: Connection, table: str) -> bool:
    insp = inspect(conn)
    return table in insp.get_table_names()


# --- Migrations ---


def m1_add_jobs_columns(conn: Connection) -> None:
    _add_col_if_missing(conn, "jobs", "work_mode", "TEXT")
    _add_col_if_missing(conn, "jobs", "country", "TEXT")
    _add_col_if_missing(conn, "jobs", "india_state", "TEXT")
    _add_col_if_missing(conn, "jobs", "company_tier", "TEXT")
    _add_col_if_missing(conn, "jobs", "match_score", "REAL")
    _add_col_if_missing(conn, "jobs", "hidden", "BOOLEAN DEFAULT 0 NOT NULL")


def m2_create_aux_tables(conn: Connection) -> None:
    conn.execute(
        text(
            "CREATE TABLE IF NOT EXISTS company_blocklist ("
            "  id INTEGER PRIMARY KEY,"
            "  company_name TEXT UNIQUE NOT NULL,"
            "  reason TEXT,"
            "  created_at DATETIME NOT NULL"
            ")"
        )
    )
    conn.execute(
        text(
            "CREATE TABLE IF NOT EXISTS saved_views ("
            "  id INTEGER PRIMARY KEY,"
            "  name TEXT UNIQUE NOT NULL,"
            "  filters_json TEXT NOT NULL,"
            "  created_at DATETIME NOT NULL"
            ")"
        )
    )


def m3_add_applications_columns(conn: Connection) -> None:
    _add_col_if_missing(conn, "applications", "interview_rounds", "TEXT")
    _add_col_if_missing(conn, "applications", "offer_comp", "TEXT")
    _add_col_if_missing(conn, "applications", "outcome_reason", "TEXT")
    _add_col_if_missing(conn, "applications", "what_to_improve", "TEXT")
    _add_col_if_missing(conn, "applications", "tags", "TEXT")
    _add_col_if_missing(conn, "applications", "followup_sent_at", "DATETIME")
    _add_col_if_missing(conn, "applications", "days_to_reply", "INTEGER")


def m4_create_ingestion_tables(conn: Connection) -> None:
    conn.execute(
        text(
            "CREATE TABLE IF NOT EXISTS ingested_jobs ("
            "  id TEXT PRIMARY KEY,"
            "  source TEXT NOT NULL,"
            "  source_job_id TEXT NOT NULL,"
            "  source_company TEXT,"
            "  company TEXT NOT NULL,"
            "  title TEXT NOT NULL,"
            "  location TEXT,"
            "  remote INTEGER,"
            "  salary_min INTEGER,"
            "  salary_max INTEGER,"
            "  salary_currency TEXT DEFAULT 'USD',"
            "  priority_score INTEGER,"
            "  skills TEXT,"
            "  description TEXT,"
            "  apply_url TEXT,"
            "  source_url TEXT,"
            "  posted_at DATETIME,"
            "  discovered_at DATETIME NOT NULL,"
            "  updated_at DATETIME,"
            "  seniority TEXT,"
            "  category TEXT,"
            "  dedup_group_id TEXT,"
            "  is_active INTEGER DEFAULT 1,"
            "  UNIQUE(source, source_job_id)"
            ")"
        )
    )
    conn.execute(
        text(
            "CREATE TABLE IF NOT EXISTS ingestion_errors ("
            "  id INTEGER PRIMARY KEY AUTOINCREMENT,"
            "  source TEXT NOT NULL,"
            "  raw_payload TEXT NOT NULL,"
            "  error_msg TEXT NOT NULL,"
            "  created_at DATETIME NOT NULL"
            ")"
        )
    )
    conn.execute(
        text(
            "CREATE TABLE IF NOT EXISTS discovery_candidates ("
            "  id INTEGER PRIMARY KEY AUTOINCREMENT,"
            "  company_name TEXT NOT NULL,"
            "  source_hint TEXT,"
            "  greenhouse_token TEXT,"
            "  lever_slug TEXT,"
            "  discovered_from TEXT,"
            "  discovered_at DATETIME NOT NULL,"
            "  reviewed INTEGER DEFAULT 0,"
            "  added INTEGER DEFAULT 0"
            ")"
        )
    )



def m5_create_feedback_tables(conn: Connection) -> None:
    conn.execute(
        text(
            "CREATE TABLE IF NOT EXISTS rejection_details ("
            "  id INTEGER PRIMARY KEY AUTOINCREMENT,"
            "  application_id INTEGER NOT NULL REFERENCES applications(id),"
            "  stage VARCHAR(32) NOT NULL,"
            "  reason_category VARCHAR(32),"
            "  reason_raw TEXT,"
            "  feedback_text TEXT,"
            "  ghosted INTEGER DEFAULT 0,"
            "  created_at DATETIME NOT NULL"
            ")"
        )
    )
    conn.execute(
        text(
            "CREATE TABLE IF NOT EXISTS interview_rounds ("
            "  id INTEGER PRIMARY KEY AUTOINCREMENT,"
            "  application_id INTEGER NOT NULL REFERENCES applications(id),"
            "  round_number INTEGER NOT NULL,"
            "  round_type VARCHAR(32),"
            "  scheduled_at DATETIME,"
            "  duration_minutes INTEGER,"
            "  interviewers TEXT,"
            "  topics_covered TEXT,"
            "  prep_time_minutes INTEGER,"
            "  self_rating INTEGER,"
            "  outcome VARCHAR(16),"
            "  notes TEXT,"
            "  created_at DATETIME NOT NULL"
            ")"
        )
    )
    conn.execute(
        text(
            "CREATE TABLE IF NOT EXISTS offers ("
            "  id INTEGER PRIMARY KEY AUTOINCREMENT,"
            "  application_id INTEGER NOT NULL REFERENCES applications(id),"
            "  salary_base INTEGER,"
            "  salary_bonus INTEGER,"
            "  equity_value INTEGER,"
            "  equity_type VARCHAR(32),"
            "  signing_bonus INTEGER,"
            "  benefits_notes TEXT,"
            "  deadline DATETIME,"
            "  decision VARCHAR(16),"
            "  decision_reason VARCHAR(64),"
            "  counter_attempted INTEGER DEFAULT 0,"
            "  counter_result VARCHAR(32),"
            "  created_at DATETIME NOT NULL"
            ")"
        )
    )
    _add_col_if_missing(conn, "applications", "stage", "VARCHAR(32)")
    _add_col_if_missing(conn, "applications", "saved_at", "DATETIME")
    _add_col_if_missing(conn, "applications", "position", "INTEGER DEFAULT 1")


def m6_add_tracker_outcome_data(conn: Connection) -> None:
    _add_col_if_missing(conn, "tracker_states", "outcome_data", "TEXT")


def m7_add_tracker_feedback_links(conn: Connection) -> None:
    for table in ("rejection_details", "interview_rounds", "offers"):
        _add_col_if_missing(
            conn, table, "tracker_state_id", "INTEGER REFERENCES tracker_states(id)"
        )


def m8_daily_workflow(conn: Connection) -> None:
    """Snooze column, plus history for rows that predate ``tracker_events``.

    The new tables come from ``Base.metadata.create_all``. Only timestamps we
    really recorded are backfilled; later stages have no known date.
    """
    _add_col_if_missing(conn, "tracker_states", "snoozed_until", "DATETIME")
    if not _table_exists(conn, "tracker_events"):
        return
    for column, stage in (("saved_at", "Interested"), ("applied_at", "Applied")):
        conn.execute(
            text(
                "INSERT INTO tracker_events (job_id, kind, from_stage, to_stage, happened_at) "
                f"SELECT job_id, 'stage', NULL, :stage, {column} FROM tracker_states "
                f"WHERE {column} IS NOT NULL"
            ),
            {"stage": stage},
        )


MIGRATIONS: list[Migration] = [
    (
        1,
        "add jobs columns: work_mode, country, india_state, company_tier, match_score, hidden",
        m1_add_jobs_columns,
    ),
    (2, "create company_blocklist + saved_views tables", m2_create_aux_tables),
    (3, "add applications tracker columns", m3_add_applications_columns),
    (
        4,
        "create ingestion tables: ingested_jobs, ingestion_errors, discovery_candidates",
        m4_create_ingestion_tables,
    ),
    (
        5,
        "create feedback tables: rejection_details, interview_rounds, offers",
        m5_create_feedback_tables,
    ),
    (6, "add outcome_data JSON column to tracker_states", m6_add_tracker_outcome_data),
    (
        7,
        "link feedback records to tracker state via tracker_state_id",
        m7_add_tracker_feedback_links,
    ),
    (8, "daily workflow: snooze column and tracker history backfill", m8_daily_workflow),
]


def run_migrations(engine: Engine) -> None:
    with engine.begin() as conn:
        _ensure_schema_migrations(conn)
        applied = _applied(conn)
        for version, _desc, fn in MIGRATIONS:
            if version in applied:
                continue
            fn(conn)
            conn.execute(
                text("INSERT INTO schema_migrations (version, applied_at) VALUES (:v, :t)"),
                {"v": version, "t": datetime.utcnow()},
            )
