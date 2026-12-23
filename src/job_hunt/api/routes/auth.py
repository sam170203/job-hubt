"""Sign in, sign out, and who am I."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from job_hunt.api.deps import SESSION_COOKIE, get_db
from job_hunt.auth import service
from job_hunt.models import AuthCredential
from job_hunt.settings import auth_disabled, cookie_secure

router = APIRouter(prefix="/api/auth", tags=["auth"])


class LoginRequest(BaseModel):
    password: str = Field(min_length=1, max_length=1024)


class AuthStatus(BaseModel):
    configured: bool
    authenticated: bool


@router.get("/status")
def status(request: Request, db: Session = Depends(get_db)) -> AuthStatus:
    if auth_disabled():
        return AuthStatus(configured=True, authenticated=True)
    return AuthStatus(
        configured=service.is_configured(db),
        authenticated=service.session_is_valid(db, request.cookies.get(SESSION_COOKIE)),
    )


@router.post("/login")
def login(body: LoginRequest, response: Response, db: Session = Depends(get_db)) -> AuthStatus:
    wait = service.login_throttle.retry_after()
    if wait:
        raise HTTPException(
            status_code=429,
            detail=f"Too many attempts. Try again in {wait} seconds.",
            headers={"Retry-After": str(wait)},
        )
    credential = db.get(AuthCredential, 1)
    if credential is None:
        raise HTTPException(
            status_code=503, detail="No password is set. On the server, run: jobos set-password"
        )
    if not service.verify_password(body.password, credential.password_hash):
        service.login_throttle.record_failure()
        raise HTTPException(status_code=401, detail="Wrong password.")

    service.login_throttle.reset()
    response.set_cookie(
        SESSION_COOKIE,
        service.create_session(db),
        max_age=int(service.SESSION_LIFETIME.total_seconds()),
        httponly=True,
        secure=cookie_secure(),
        samesite="strict",
        path="/",
    )
    return AuthStatus(configured=True, authenticated=True)


@router.post("/logout", status_code=204)
def logout(request: Request, response: Response, db: Session = Depends(get_db)) -> None:
    service.end_session(db, request.cookies.get(SESSION_COOKIE))
    response.delete_cookie(SESSION_COOKIE, path="/")
