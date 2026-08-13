"""LangGraph agent — collect → draft → approve → send.

Human-in-the-loop: the approve node prints each draft and asks y/N
before anything is sent. With --dry-run the approve node passes drafts
through and the send node only logs what it would do.
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from sqlalchemy import select

from job_hunt.agent.candidates import Candidate, Intent, collect_candidates
from job_hunt.agent.drafts import DraftEmail, draft_email, make_ollama_client
from job_hunt.db import session_scope
from job_hunt.models import Application, Contact

log = logging.getLogger(__name__)


class AgentState(TypedDict, total=False):
    intent: Intent
    priority: int | None
    limit: int
    model: str | None
    dry_run: bool
    candidates: list[Candidate]
    drafts: list[DraftEmail]
    approved: list[DraftEmail]
    sent_count: int


def _collect(state: AgentState) -> dict:
    candidates = collect_candidates(
        intent=state.get("intent", "both"),
        priority=state.get("priority"),
        limit=state.get("limit", 5),
    )
    return {"candidates": candidates}


def _draft(state: AgentState) -> dict:
    client = make_ollama_client(state.get("model"))
    drafts = [draft_email(c, client) for c in state.get("candidates", [])]
    return {"drafts": drafts}


def _approve(state: AgentState) -> dict:
    approved: list[DraftEmail] = []
    for d in state.get("drafts", []):
        if d.recipient is None:
            log.info("SKIP  %-26s no HR email on file", d.candidate.company)
            continue
        if state.get("dry_run"):
            log.info("PREVIEW %-24s %s", d.candidate.company, d.subject)
            approved.append(d)
            continue
        print(f"\n{'=' * 68}")
        print(f"TO    {d.recipient}  ({d.candidate.company} — {d.candidate.title})")
        print(f"SUBJ  {d.subject}")
        print(f"SOURCE {d.source}   {d.candidate.reason}")
        print("-" * 68)
        print(d.body)
        print("-" * 68)
        answer = input("  Send this email? [y/N] ").strip().lower()
        if answer in ("y", "yes"):
            approved.append(d)
        else:
            log.info("SKIP  %-26s declined", d.candidate.company)
    return {"approved": approved}


def _send(state: AgentState) -> dict:
    sent = 0
    for d in state.get("approved", []):
        if d.recipient is None:
            continue
        if state.get("dry_run"):
            log.info("DRY-RUN would send to %s — %s", d.recipient, d.subject)
            sent += 1
            continue
        from job_hunt.followup.gmail_send import send_email

        ok = send_email(to=d.recipient, subject=d.subject, body=d.body)
        if ok:
            _record_sent(d.candidate)
            sent += 1
        else:
            log.error("Send failed for %s", d.recipient)
    return {"sent_count": sent}


def _record_sent(candidate: Candidate) -> None:
    with session_scope() as s:
        if candidate.application_id is not None:
            app = s.get(Application, candidate.application_id)
            if app is not None:
                app.followup_sent_at = datetime.utcnow()
        if candidate.email:
            contact = (
                s.execute(select(Contact).where(Contact.email == candidate.email))
                .scalar_one_or_none()
            )
            if contact is not None:
                contact.last_touched_at = datetime.utcnow()


def build_agent_graph():
    """Compile the LangGraph state machine."""
    g = StateGraph(AgentState)
    g.add_node("collect", _collect)
    g.add_node("draft", _draft)
    g.add_node("approve", _approve)
    g.add_node("send", _send)
    g.add_edge(START, "collect")
    g.add_edge("collect", "draft")
    g.add_edge("draft", "approve")
    g.add_edge("approve", "send")
    g.add_edge("send", END)
    return g.compile()


def run_agent(
    intent: Intent = "both",
    priority: int | None = None,
    limit: int = 5,
    model: str | None = None,
    dry_run: bool = False,
) -> dict:
    """Run the full agent flow and return the final graph state."""
    graph = build_agent_graph()
    return graph.invoke(
        {
            "intent": intent,
            "priority": priority,
            "limit": limit,
            "model": model,
            "dry_run": dry_run,
        }
    )
