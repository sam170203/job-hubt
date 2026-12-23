from collections.abc import Generator

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session, sessionmaker

from job_hunt.auth.service import is_configured, session_is_valid
from job_hunt.db import get_engine
from job_hunt.settings import auth_disabled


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


SESSION_COOKIE = "jobos_session"


def require_auth(request: Request, db: Session = Depends(get_db)) -> None:
    """Reject requests without a valid session. Fails closed if no password is set."""
    if auth_disabled():
        return
    if session_is_valid(db, request.cookies.get(SESSION_COOKIE)):
        return
    if not is_configured(db):
        raise HTTPException(
            status_code=503, detail="No password is set. On the server, run: jobos set-password"
        )
    raise HTTPException(status_code=401, detail="Please sign in.")
