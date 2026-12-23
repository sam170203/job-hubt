"""Send mail and create drafts through the Gmail API.

Uses its own token file. The inbox scraper's token is read-only, and one token
cannot serve both: refreshing it for one scope set breaks the other.

Nothing here opens a browser. Consent happens once, in a terminal, through
``scripts/setup_gmail.py --send``; a web request must never block on it.
"""

from __future__ import annotations

import base64
import logging
import os
import re
from email.mime.text import MIMEText
from pathlib import Path
from typing import Any

from google.auth.exceptions import GoogleAuthError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from job_hunt.settings import get_data_dir

log = logging.getLogger(__name__)

#: ``gmail.send`` alone cannot create drafts; ``gmail.compose`` covers both.
SEND_SCOPES = ["https://www.googleapis.com/auth/gmail.compose"]

_EMAIL_RE = re.compile(r"[^@\s<>,;:\"()\[\]\\]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+")


class GmailError(Exception):
    """Base class. ``str(exc)`` is safe to show to the user."""


class GmailNotConfigured(GmailError):
    """No usable permission to send. Nothing was sent."""


class GmailRejected(GmailError):
    """Gmail answered with an error. Nothing was sent."""


class GmailUncertain(GmailError):
    """The connection failed mid-request. The mail may or may not be out."""


def send_token_path() -> Path:
    return get_data_dir() / ".gmail_send_token.json"


def is_valid_email(address: str) -> bool:
    return len(address) <= 320 and _EMAIL_RE.fullmatch(address) is not None


def load_send_credentials() -> Credentials:
    """Return valid credentials, refreshing if needed. Never interactive."""
    path = send_token_path()
    if not path.exists():
        raise GmailNotConfigured(
            "Gmail sending is not set up. Run: uv run python scripts/setup_gmail.py --send"
        )
    try:
        creds = Credentials.from_authorized_user_file(str(path), SEND_SCOPES)
        if not creds.valid:
            creds.refresh(Request())
            path.write_text(creds.to_json())
            os.chmod(path, 0o600)
    except (GoogleAuthError, ValueError, OSError) as exc:
        log.warning("Gmail send credentials unusable: %s", exc)
        raise GmailNotConfigured(
            "Gmail permission has expired or could not be refreshed. "
            "Run: uv run python scripts/setup_gmail.py --send"
        ) from exc
    return creds


def can_send() -> tuple[bool, str | None]:
    """Cheap local check for the UI: is a send token present?"""
    if send_token_path().exists():
        return True, None
    return False, "Connect Gmail on the server with: python scripts/setup_gmail.py --send."


def _encode(to: str | None, subject: str, body: str, cc: str | None) -> str:
    msg = MIMEText(body)
    if to:
        msg["To"] = to
    msg["Subject"] = " ".join(subject.split())  # header values are single-line
    if cc:
        msg["Cc"] = cc
    return base64.urlsafe_b64encode(msg.as_bytes()).decode()


def _execute(request: Any) -> dict[str, Any]:
    """Run a Gmail request once and classify failure by whether it could have landed."""
    try:
        # num_retries=0: a silent retry after a lost reply would send twice.
        return request.execute(num_retries=0)
    except HttpError as exc:
        status = int(exc.resp.status)
        if status >= 500:
            raise GmailUncertain(f"Gmail had a server error ({status}).") from exc
        raise GmailRejected(f"Gmail refused the message ({status}): {exc.reason}") from exc
    except GoogleAuthError as exc:
        raise GmailNotConfigured("Gmail rejected the saved permission.") from exc
    except OSError as exc:  # includes timeouts and dropped connections
        raise GmailUncertain("The connection to Gmail dropped before it confirmed.") from exc


def _service(creds: Credentials) -> Any:
    return build("gmail", "v1", credentials=creds, cache_discovery=False)


def deliver(to: str, subject: str, body: str, cc: str | None = None) -> str:
    """Send one email and return Gmail's message id. Raises GmailError."""
    if not is_valid_email(to):
        raise GmailRejected(f"Not a valid email address: {to!r}")
    raw = _encode(to, subject, body, cc)
    service = _service(load_send_credentials())
    resp = _execute(service.users().messages().send(userId="me", body={"raw": raw}))
    log.info("Email sent: gmail_message_id=%s", resp.get("id"))
    return str(resp["id"])


def send_email(to: str, subject: str, body: str, cc: str | None = None) -> bool:
    """CLI-friendly wrapper: log failures and return whether the mail went out."""
    try:
        deliver(to, subject, body, cc)
        return True
    except GmailError as exc:
        log.error("Email not sent: %s", exc)
        return False


def create_draft(to: str | None, subject: str, body: str, cc: str | None = None) -> str | None:
    """Create a Gmail draft and return its id. Leave ``to`` empty if unknown."""
    try:
        raw = _encode(to, subject, body, cc)
        service = _service(load_send_credentials())
        draft = _execute(
            service.users().drafts().create(userId="me", body={"message": {"raw": raw}})
        )
        log.info("Gmail draft created: draft_id=%s", draft.get("id"))
        return str(draft["id"])
    except GmailError as exc:
        log.error("Gmail draft not created: %s", exc)
        return None
