"""Engine + session factory + DB init. No business logic."""

from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from job_hunt.db_migrate import run_migrations
from job_hunt.models import Base
from job_hunt.settings import get_data_dir, get_db_path


def _make_engine() -> Engine:
    get_data_dir().mkdir(parents=True, exist_ok=True)
    db_url = f"sqlite:///{get_db_path()}"
    engine = create_engine(db_url, future=True)

    @event.listens_for(engine, "connect")
    def _pragma(dbapi_conn, _):
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA journal_mode=WAL")
        cur.execute("PRAGMA foreign_keys=ON")
        # The API and the scraper write to the same file; wait instead of failing.
        cur.execute("PRAGMA busy_timeout=5000")
        cur.close()

    return engine


_engine: Engine | None = None
_SessionLocal: sessionmaker[Session] | None = None


def get_engine() -> Engine:
    global _engine, _SessionLocal
    if _engine is None:
        _engine = _make_engine()
        _SessionLocal = sessionmaker(bind=_engine, future=True)
    return _engine


def init_db() -> None:
    """Create all tables and run additive migrations. Idempotent."""
    engine = get_engine()
    Base.metadata.create_all(engine)
    run_migrations(engine)


@contextmanager
def session_scope() -> Iterator[Session]:
    """Yield a session, commit on success, rollback on error, always close."""
    get_engine()
    assert _SessionLocal is not None
    session = _SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def engine() -> Engine:
    """Alias for get_engine(); convenience for use in tests and scripts."""
    return get_engine()


def reset_engine_for_testing() -> None:
    """Tests call this to force re-initialization after env changes."""
    global _engine, _SessionLocal
    if _engine is not None:
        _engine.dispose()
    _engine = None
    _SessionLocal = None
