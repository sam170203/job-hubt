"""Email drafting — Ollama via LangChain, with deterministic template fallback.

The agent degrades gracefully: if Ollama isn't reachable the draft node
falls back to the follow-up / outreach templates so the flow still works.
"""

from __future__ import annotations

import json
import logging
import os
import re
from dataclasses import dataclass
from typing import Literal

from job_hunt.agent.candidates import Candidate
from job_hunt.followup.templates import followup_one, followup_two, scheduling_nudge

log = logging.getLogger(__name__)

DraftSource = Literal["llm", "template"]

_PROMPT_TEMPLATE = """\
You draft short, professional, friendly recruiter emails. Return ONLY JSON:
{{"subject": "...", "body": "..."}}

Context:
- Intent: {intent}
- Sender name: Saksham
- Company: {company}
- Role: {title}
- Contact: {contact}
- Applied on: {applied}
- Reason: {reason}

Start from this template but make the tone natural and personal:
Subject: {subject}
Body:
{body}

Keep the email under 120 words, warm but concise. Greet the recipient by name when known.
"""


@dataclass
class DraftEmail:
    recipient: str | None
    subject: str
    body: str
    source: DraftSource
    candidate: Candidate


def ollama_base_url() -> str:
    return os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")


def ollama_model() -> str:
    return os.getenv("OLLAMA_MODEL", "llama3.2")


def make_ollama_client(model: str | None = None):
    """Build a ChatOllama client, or None if the package isn't available."""
    try:
        from langchain_ollama import ChatOllama

        return ChatOllama(
            model=model or ollama_model(), base_url=ollama_base_url(), temperature=0.4
        )
    except Exception as e:  # pragma: no cover - import guard
        log.warning("Ollama client unavailable: %s", e)
        return None


def llm_available() -> bool:
    """Cheap reachability check for the Ollama server."""
    try:
        import httpx

        return httpx.get(f"{ollama_base_url()}/api/tags", timeout=2.0).status_code == 200
    except Exception:
        return False


def draft_email(candidate: Candidate, client=None, force_template: bool = False) -> DraftEmail:
    """Draft an email for a candidate — LLM-first, template fallback."""
    t_subject, t_body = _template(candidate)
    fallback = DraftEmail(candidate.email, t_subject, t_body, "template", candidate)

    if force_template or candidate.email is None:
        return fallback

    if client is None:
        client = make_ollama_client()
    if client is None or not llm_available():
        return fallback

    try:
        raw = client.invoke(_build_prompt(candidate, t_subject, t_body)).content
        subject, body = _parse_llm_output(raw)
        if not subject or not body:
            return fallback
        return DraftEmail(candidate.email, subject.strip(), body.strip(), "llm", candidate)
    except Exception as e:
        log.warning("LLM draft failed (%s); using template.", e)
        return fallback


def _build_prompt(c: Candidate, subject: str, body: str) -> str:
    intent = "follow-up on an application" if c.intent == "followup" else "cold outreach"
    applied = c.applied_at.strftime("%B %d, %Y") if c.applied_at else "n/a"
    contact = c.contact_name or "unknown"
    return _PROMPT_TEMPLATE.format(
        intent=intent,
        company=c.company,
        title=c.title,
        contact=contact,
        applied=applied,
        reason=c.reason,
        subject=subject,
        body=body,
    )


def _template(c: Candidate) -> tuple[str, str]:
    applied_str = c.applied_at.strftime("%B %d") if c.applied_at else "recently"
    if c.intent == "followup":
        if c.priority == 1:
            return followup_one(c.company, c.title, applied_str, c.contact_name)
        if c.priority == 2:
            return followup_two(c.company, c.title, c.contact_name)
        if c.priority == 3:
            return scheduling_nudge(c.company, c.title, c.contact_name)
        return followup_one(c.company, c.title, applied_str, c.contact_name)
    return _outreach_template(c)


def _outreach_template(c: Candidate) -> tuple[str, str]:
    greeting = f"Hi {c.contact_name}," if c.contact_name else "Hello,"
    subject = f"Reaching out — {c.title} at {c.company}"
    body = f"""\
{greeting}

I'm a software engineer with hands-on experience building production
systems, and I've been following {c.company}'s work in this space.
I noticed the {c.title} role and would love to introduce myself.

Is now a good time for a brief chat?

Best,
Saksham
"""
    return subject, body


def _parse_llm_output(raw: str) -> tuple[str | None, str | None]:
    """Extract subject/body from LLM output — JSON first, then loose parsing."""
    raw = (raw or "").strip()
    if not raw:
        return None, None

    for candidate in (raw, _first_json_block(raw)):
        if not candidate:
            continue
        try:
            data = json.loads(candidate)
        except Exception:
            continue
        if isinstance(data, dict):
            subject = str(data.get("subject") or "").strip()
            body = str(data.get("body") or "").strip()
            if subject and body:
                return subject, body

    subj = re.search(r"(?im)^subject[:\s]+(.+)$", raw)
    body = re.search(r"(?im)^body[:\s]+([\s\S]+)$", raw)
    if subj and body:
        return subj.group(1).strip(), body.group(1).strip()

    return None, None


def _first_json_block(raw: str) -> str | None:
    m = re.search(r"\{[^{}]*\}", raw, re.DOTALL)
    return m.group(0) if m else None
