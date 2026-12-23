"""Regression: the test suite must never open the real ./data database."""

from job_hunt import db, settings


def test_database_lives_in_a_temp_dir():
    db.init_db()
    real = (settings.PROJECT_ROOT / "data").resolve()
    used = settings.get_db_path().resolve()
    assert real not in used.parents
    assert str(used) == db.get_engine().url.database or used.samefile(db.get_engine().url.database)
