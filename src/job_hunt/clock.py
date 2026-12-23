"""One time convention: naive UTC in the database, ISO-8601 with ``Z`` on the wire."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated

from pydantic import AfterValidator


def utcnow() -> datetime:
    """Current time as naive UTC, matching how every DateTime column is stored."""
    return datetime.now(UTC).replace(tzinfo=None)


def to_naive_utc(value: datetime) -> datetime:
    """Convert an aware datetime to naive UTC; treat naive input as already UTC."""
    if value.tzinfo is None:
        return value
    return value.astimezone(UTC).replace(tzinfo=None)


def parse_utc(value: str) -> datetime:
    """Parse an ISO-8601 string to naive UTC. Raises ValueError if malformed."""
    return to_naive_utc(datetime.fromisoformat(value))


def iso_z(value: datetime | None) -> str | None:
    return None if value is None else value.isoformat() + "Z"


UtcDatetime = Annotated[datetime, AfterValidator(to_naive_utc)]
"""Pydantic field type: accepts any ISO-8601 offset, yields naive UTC."""
