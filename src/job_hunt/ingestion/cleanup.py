from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta

from sqlalchemy import text

from job_hunt.db import session_scope

log = logging.getLogger(__name__)


def run_cleanup() -> dict[str, int]:
    deactivated_age = 0
    deactivated_absent = 0

    with session_scope() as s:
        cutoff = datetime.now(UTC) - timedelta(days=90)

        rows = s.execute(
            text("""
                SELECT id FROM ingested_jobs
                WHERE is_active = 1
                  AND posted_at IS NOT NULL
                  AND posted_at < :cutoff
                  AND id NOT IN (
                    SELECT job_id FROM applications WHERE job_id IS NOT NULL
                  )
            """),
            {"cutoff": cutoff},
        ).all()

        ids_age = [r[0] for r in rows]
        if ids_age:
            s.execute(
                text("UPDATE ingested_jobs SET is_active = 0 WHERE id IN :ids"),
                {"ids": tuple(ids_age)},
            )
            deactivated_age = len(ids_age)

    return {
        "deactivated_by_age": deactivated_age,
        "deactivated_by_absence": deactivated_absent,
    }
