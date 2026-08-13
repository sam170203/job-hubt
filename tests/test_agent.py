"""Tests for the LangGraph agent (candidates, drafting, approval/send flow)."""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest
from sqlalchemy import text

from job_hunt.agent.candidates import collect_candidates, resolve_recruiter_email
from job_hunt.agent.drafts import DraftEmail, _parse_llm_output, draft_email
from job_hunt.agent.graph import _record_sent, build_agent_graph
from job_hunt.db import init_db, session_scope
from job_hunt.models import Application, Contact, GmailMessage, Job


@pytest.fixture(autouse=True)
def _db():
    init_db()
    yield
    with session_scope() as s:
        s.execute(text("PRAGMA foreign_keys=OFF"))
        for table in (
            Contact.__table__,
            GmailMessage.__table__,
            Application.__table__,
            Job.__table__,
        ):
            s.execute(table.delete())
        s.execute(text("PRAGMA foreign_keys=ON"))


def _make_job(
    company: str = "TestCorp",
    title: str = "Backend Engineer",
    status: str = "new",
    match_score: float = 0.75,
) -> int:
    with session_scope() as s:
        j = Job(
            source="test",
            external_id=None,
            company=company,
            title=title,
            url="https://example.com/job",
            jd_text=None,
            scraped_at=datetime.utcnow(),
            status=status,
            match_score=match_score,
        )
        s.add(j)
        s.flush()
        return j.id


def _make_app(job_id: int, applied_days_ago: int = 7) -> int:
    with session_scope() as s:
        a = Application(
            job_id=job_id,
            applied_at=datetime.utcnow() - timedelta(days=applied_days_ago),
            followup_sent_at=None,
            days_to_reply=None,
        )
        s.add(a)
        s.flush()
        return a.id


def _add_contact(company: str, email: str, name: str | None = None) -> None:
    with session_scope() as s:
        s.add(Contact(company=company, email=email, name=name))


def _add_gmail_msg(job_id: int, from_addr: str) -> None:
    with session_scope() as s:
        s.add(
            GmailMessage(
                msg_id=f"msg-{job_id}-{from_addr}",
                from_addr=from_addr,
                subject="Your application",
                received_at=datetime.utcnow(),
                job_id_match=job_id,
                parsed_signal="recruiter_outreach",
            )
        )


class TestResolveRecruiterEmail:
    def test_contact_by_company(self):
        _add_contact("Acme Inc", "hr@acme.com", "Pat Recruiter")
        with session_scope() as s:
            email, name = resolve_recruiter_email(s, job_id=1, company="acme inc")
        assert email == "hr@acme.com"
        assert name == "Pat Recruiter"

    def test_gmail_message_preferred_over_contact(self):
        job_id = _make_job(company="Acme Inc")
        _add_gmail_msg(job_id, "Talent <talent@acme.com>")
        _add_contact("Acme Inc", "hr@acme.com")
        with session_scope() as s:
            email, name = resolve_recruiter_email(s, job_id=job_id, company="Acme Inc")
        assert email == "talent@acme.com"
        assert name == "Talent"

    def test_no_email_returns_none(self):
        job_id = _make_job(company="NoContact Co")
        with session_scope() as s:
            email, name = resolve_recruiter_email(s, job_id=job_id, company="NoContact Co")
        assert email is None
        assert name is None


class TestCollectCandidates:
    def test_followup_candidates_resolve_email(self):
        job_id = _make_job(company="FollowCorp", status="applied")
        _make_app(job_id, applied_days_ago=7)
        _add_contact("FollowCorp", "hr@follow.com")
        candidates = collect_candidates(intent="followup", limit=5)
        assert len(candidates) == 1
        c = candidates[0]
        assert c.intent == "followup"
        assert c.company == "FollowCorp"
        assert c.email == "hr@follow.com"
        assert c.priority == 1

    def test_ghost_priority_excluded(self):
        job_id = _make_job(company="StaleCo", status="applied")
        _make_app(job_id, applied_days_ago=30)
        _add_contact("StaleCo", "hr@stale.com")
        candidates = collect_candidates(intent="followup", limit=5)
        assert all(c.priority != 4 for c in candidates)
        assert not candidates  # 30d stale is priority 4 (ghosting) — not an email

    def test_outreach_candidates_no_application(self):
        job_id = _make_job(company="NewCo", status="new", match_score=0.9)
        _add_contact("NewCo", "recruiter@newco.com", "Ada")
        candidates = collect_candidates(intent="outreach", limit=5)
        assert len(candidates) == 1
        c = candidates[0]
        assert c.intent == "outreach"
        assert c.job_id == job_id
        assert c.application_id is None
        assert c.email == "recruiter@newco.com"

    def test_outreach_excludes_applied_jobs(self):
        job_id = _make_job(company="AppliedCo", status="applied")
        _make_app(job_id)
        candidates = collect_candidates(intent="outreach", limit=5)
        assert candidates == []


class FakeMsg:
    def __init__(self, content: str):
        self.content = content


class FakeClient:
    def __init__(self, content: str):
        self._content = content

    def invoke(self, prompt: str):
        return FakeMsg(self._content)


def _candidate(intent="followup", **kw) -> object:
    from job_hunt.agent.candidates import Candidate

    base = dict(
        intent=intent,
        job_id=1,
        application_id=1 if intent == "followup" else None,
        company="Acme Inc",
        title="Backend Engineer",
        applied_at=datetime.utcnow() - timedelta(days=7),
        priority=1,
        reason="Day 7-10 — follow-up #1 due",
        contact_name="Pat",
        email="hr@acme.com",
    )
    base.update(kw)
    return Candidate(**base)


class TestDraftEmail:
    def test_template_fallback_without_llm(self, monkeypatch):
        monkeypatch.setattr("job_hunt.agent.drafts.llm_available", lambda: False)
        d = draft_email(_candidate(), client=None, force_template=True)
        assert isinstance(d, DraftEmail)
        assert d.source == "template"
        assert d.recipient == "hr@acme.com"
        assert "Following up on Acme Inc" in d.subject
        assert "Hi Pat," in d.body

    def test_llm_draft_parsed(self, monkeypatch):
        monkeypatch.setattr("job_hunt.agent.drafts.llm_available", lambda: True)
        client = FakeClient('{"subject": "Custom subj", "body": "Custom body"}')
        d = draft_email(_candidate(), client=client)
        assert d.source == "llm"
        assert d.subject == "Custom subj"
        assert d.body == "Custom body"

    def test_garbage_llm_falls_back_to_template(self, monkeypatch):
        monkeypatch.setattr("job_hunt.agent.drafts.llm_available", lambda: True)
        d = draft_email(_candidate(), client=FakeClient("not json at all"))
        assert d.source == "template"

    def test_outreach_uses_outreach_template(self):
        d = draft_email(_candidate(intent="outreach"), force_template=True)
        assert d.source == "template"
        assert "Reaching out — Backend Engineer at Acme Inc" in d.subject
        assert "Is now a good time" in d.body

    def test_no_email_skips_llm(self, monkeypatch):
        monkeypatch.setattr("job_hunt.agent.drafts.llm_available", lambda: True)
        d = draft_email(_candidate(email=None), client=FakeClient('{"subject":"S","body":"B"}'))
        assert d.source == "template"
        assert d.recipient is None


class TestParseLlmOutput:
    def test_json(self):
        assert _parse_llm_output('{"subject": "S1", "body": "B1"}') == ("S1", "B1")

    def test_json_in_prose(self):
        raw = 'Here you go: {"subject": "Hi", "body": "Hello there"} thanks'
        assert _parse_llm_output(raw) == ("Hi", "Hello there")

    def test_subject_body_lines(self):
        raw = "Subject: Hello\nBody: World\nsignature"
        assert _parse_llm_output(raw) == ("Hello", "World\nsignature")

    def test_garbage(self):
        assert _parse_llm_output("no json here") == (None, None)


class TestGraph:
    def test_dry_run_flow(self, monkeypatch):
        monkeypatch.setattr("job_hunt.agent.drafts.llm_available", lambda: False)
        job_id = _make_job(company="GraphCo", status="applied")
        _make_app(job_id, applied_days_ago=7)
        _add_contact("GraphCo", "hr@graph.com")

        graph = build_agent_graph()
        state = graph.invoke(
            {"intent": "followup", "limit": 5, "model": None, "dry_run": True}
        )
        assert len(state["candidates"]) == 1
        assert len(state["drafts"]) == 1
        assert len(state["approved"]) == 1
        assert state["sent_count"] == 1

    def test_dry_run_skips_no_email(self, monkeypatch):
        monkeypatch.setattr("job_hunt.agent.drafts.llm_available", lambda: False)
        _make_job(company="NoMailCo", status="applied")
        _make_app(job_id=1, applied_days_ago=7)

        graph = build_agent_graph()
        state = graph.invoke({"intent": "followup", "limit": 5, "dry_run": True})
        assert state["candidates"][0].email is None
        assert state["approved"] == []
        assert state["sent_count"] == 0


class TestRecordSent:
    def test_updates_followup_timestamp_and_contact(self):
        job_id = _make_job(company="RecCo", status="applied")
        app_id = _make_app(job_id, applied_days_ago=7)
        _add_contact("RecCo", "hr@rec.com", "Pat")
        from job_hunt.agent.candidates import Candidate

        c = Candidate(
            intent="followup",
            job_id=job_id,
            application_id=app_id,
            company="RecCo",
            title="Backend Engineer",
            applied_at=None,
            priority=1,
            reason="reason",
            contact_name="Pat",
            email="hr@rec.com",
        )
        _record_sent(c)
        with session_scope() as s:
            app = s.get(Application, app_id)
            assert app.followup_sent_at is not None
            contact = s.query(Contact).filter(Contact.email == "hr@rec.com").one()
            assert contact.last_touched_at is not None
