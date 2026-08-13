from __future__ import annotations

import logging
import subprocess
import sys
from typing import Any

log = logging.getLogger(__name__)


def notify_new_top_jobs(new_top5: list[dict[str, Any]], old_top5: list[str]) -> None:
    new_ids = {j.get("id") for j in new_top5}
    old_ids = set(old_top5)

    entered = new_ids - old_ids
    if not entered:
        return

    for job in new_top5:
        jid = job.get("id")
        if jid not in entered:
            continue
        company = job.get("company", "Unknown")
        title = job.get("title", "")
        score = job.get("priority_score", 0)
        msg = f"New high-priority job: {company} - {title} (Score: {score})"
        _notify(msg)


def _notify(message: str) -> None:
    print(message, flush=True)
    sys.stdout.flush()

    try:
        escaped = message.replace('"', '\\"')
        subprocess.run(
            ["osascript", "-e", f'display notification "{escaped}" with title "Job Hunt"'],
            capture_output=True,
            timeout=5,
        )
    except Exception as e:
        log.debug("Notification error: %s", e)


def get_top5_ids(jobs: list[dict[str, Any]]) -> list[str]:
    sorted_jobs = sorted(jobs, key=lambda j: j.get("priority_score", 0) or 0, reverse=True)
    return [str(j.get("id", "")) for j in sorted_jobs[:5]]
