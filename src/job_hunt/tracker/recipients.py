"""Find a likely human contact for a job from saved mail and contacts."""

from __future__ import annotations

import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from job_hunt.models import Contact, GmailMessage

_ROBOT = re.compile(r"(no|do[-_.]?not)[-_.]?reply|alerts?@|notifications?@", re.IGNORECASE)


def _parse_address(raw: str) -> tuple[str | None, str | None]:
    """Split 'Name <email@example.com>' into (name, email)."""
    m = re.match(r"^(?P<name>[^<]*?)\s*<(?P<email>[^>]+)>", raw.strip())
    if m:
        return (m.group("name").strip() or None, m.group("email").strip())
    return None, raw.strip()


def _reachable(email: str) -> bool:
    """Job-alert mail is linked to jobs too; never suggest writing to a robot."""
    return "@" in email and not _ROBOT.search(email)


def resolve_recruiter_email(
    session: Session, job_id: int, company: str
) -> tuple[str | None, str | None]:
    """Return (email, name) for the recruiter on a job.

    Prefers Gmail messages linked to the job, then curated contacts.
    """
    stmt = (
        select(GmailMessage.from_addr)
        .where(
            GmailMessage.job_id_match == job_id,
            GmailMessage.from_addr.isnot(None),
        )
        .limit(5)
    )
    for (raw_addr,) in session.execute(stmt).all():
        name, email = _parse_address(raw_addr)
        if email and _reachable(email):
            return email, name

    contacts = (
        select(Contact.name, Contact.email)
        .where(Contact.company.ilike(f"%{company}%"), Contact.email.isnot(None))
        .limit(5)
    )
    for name, email in session.execute(contacts).all():
        if email and _reachable(email):
            return email, name

    return None, None
