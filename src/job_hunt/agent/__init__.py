"""LangGraph agent — drafts and sends follow-up / outreach emails after approval."""

from job_hunt.agent.candidates import Candidate, Intent, collect_candidates, resolve_recruiter_email
from job_hunt.agent.drafts import DraftEmail, DraftSource, draft_email, make_ollama_client
from job_hunt.agent.graph import build_agent_graph, run_agent

__all__ = [
    "Candidate",
    "Intent",
    "DraftEmail",
    "DraftSource",
    "collect_candidates",
    "resolve_recruiter_email",
    "draft_email",
    "make_ollama_client",
    "build_agent_graph",
    "run_agent",
]
