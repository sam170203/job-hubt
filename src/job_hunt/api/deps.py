from collections.abc import Generator

from sqlalchemy.orm import Session, sessionmaker

from job_hunt.db import get_engine


def get_db() -> Generator[Session, None, None]:
    engine = get_engine()
    SL = sessionmaker(bind=engine, future=True)
    db = SL()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
