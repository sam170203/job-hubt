"""Follow-up / Ghost Escalation Engine."""

from job_hunt.followup.engine import (
    EligibleFollowUp,
    FollowUpPriority,
    dry_run_summary,
    get_eligible,
    mark_ghosted,
    send_follow_up,
)

__all__ = [
    "EligibleFollowUp",
    "FollowUpPriority",
    "get_eligible",
    "send_follow_up",
    "mark_ghosted",
    "dry_run_summary",
]
