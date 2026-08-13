"""Gmail send utility — send and draft emails via the Gmail API.

Upgrades from read-only scope to read-write when sending.
Uses the same token file as the Gmail scraper (data/.gmail_token.json).
"""

from __future__ import annotations

import base64
import logging
import os
from email.mime.text import MIMEText
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from job_hunt.settings import get_data_dir

log = logging.getLogger(__name__)

SEND_SCOPES = ["https://www.googleapis.com/auth/gmail.send"]
TOKEN_PATH = get_data_dir() / ".gmail_token.json"


def _ensure_send_credentials() -> Credentials | None:
    """Load or refresh credentials with send scope.

    If the existing token has only read-only scope, this will trigger
    a new OAuth flow to get send scope. The token is saved with the
    expanded scope afterwards.
    """
    if not TOKEN_PATH.exists():
        log.warning("Gmail token not found at %s — run scripts/setup_gmail.py first.", TOKEN_PATH)
        return None

    creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SEND_SCOPES)

    if not creds.valid:
        if creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            client_secrets = os.environ.get("GMAIL_CLIENT_SECRETS_PATH", "").strip()
            if not client_secrets or not Path(client_secrets).exists():
                log.error("GMAIL_CLIENT_SECRETS_PATH not set or invalid — can't re-auth.")
                return None
            flow = InstalledAppFlow.from_client_secrets_file(client_secrets, SEND_SCOPES)
            creds = flow.run_local_server(port=0)
        TOKEN_PATH.write_text(creds.to_json())
        os.chmod(TOKEN_PATH, 0o600)

    return creds


def send_email(
    to: str,
    subject: str,
    body: str,
    cc: str | None = None,
) -> bool:
    """Send a plain-text email via Gmail API. Returns True on success."""
    creds = _ensure_send_credentials()
    if creds is None:
        return False

    msg = MIMEText(body)
    msg["To"] = to
    msg["Subject"] = subject
    if cc:
        msg["Cc"] = cc

    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()

    try:
        service = build("gmail", "v1", credentials=creds, cache_discovery=False)
        resp = service.users().messages().send(userId="me", body={"raw": raw}).execute()
        log.info("Email sent to %s — msg_id=%s", to, resp.get("id"))
        return True
    except Exception as e:
        log.error("Failed to send email to %s: %s", to, e)
        return False


def create_draft(
    to: str,
    subject: str,
    body: str,
    cc: str | None = None,
) -> str | None:
    """Create a draft in Gmail (for review before sending). Returns draft id."""
    creds = _ensure_send_credentials()
    if creds is None:
        return None

    msg = MIMEText(body)
    msg["To"] = to
    msg["Subject"] = subject
    if cc:
        msg["Cc"] = cc

    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()

    try:
        service = build("gmail", "v1", credentials=creds, cache_discovery=False)
        draft = (
            service.users()
            .drafts()
            .create(userId="me", body={"message": {"raw": raw}})
            .execute()
        )
        draft_id = draft.get("id")
        log.info("Draft created for %s — draft_id=%s", to, draft_id)
        return draft_id
    except Exception as e:
        log.error("Failed to create draft for %s: %s", to, e)
        return None
