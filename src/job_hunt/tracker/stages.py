"""The stages a tracked job moves through. Mirrors ``STAGES`` in web/lib/types.ts."""

from __future__ import annotations

from typing import Literal

Stage = Literal["Interested", "Applied", "OA", "Interview", "HR", "Offer", "Rejected"]

#: Stored when a job has tracker data (hidden, snoozed) but is not on the board.
#: The column is NOT NULL, so the API maps this to ``null``.
UNTRACKED = "New"

#: The user has applied; the job must not be recommended again.
APPLIED_OR_LATER = frozenset({"Applied", "OA", "Interview", "HR", "Offer", "Rejected"})
#: The company answered.
RESPONDED = frozenset({"OA", "Interview", "HR", "Offer", "Rejected"})
IN_PROCESS = frozenset({"OA", "Interview", "HR"})
INTERVIEWING = frozenset({"Interview", "HR"})
