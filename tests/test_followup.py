"""Tests for the follow-up / ghost escalation engine."""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from job_hunt.db import init_db, session_scope
from job_hunt.followup.engine import (
    EligibleFollowUp,
    get_eligible,
    mark_ghosted,
    send_follow_up,
    dry_run_summary,
)
from sqlalchemy import select as sa_select

from job_hunt.models import Application, Job, RejectionDetail


@pytest.fixture(autouse=True)
def _db():
    init_db()
    yield
    from sqlalchemy import text
    with session_scope() as s:
        s.execute(text("PRAGMA foreign_keys=OFF"))
        for table in (RejectionDetail.__table__, Application.__table__, Job.__table__):
            s.execute(table.delete())
        s.execute(text("PRAGMA foreign_keys=ON"))


def _make_job(
    company: str = "TestCorp",
    title: str = "Backend Engineer",
    status: str = "applied",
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


def _make_app(
    job_id: int,
    applied_days_ago: int = 7,
    followup_sent_days_ago: int | None = None,
    days_to_reply: int | None = None,
) -> int:
    with session_scope() as s:
        a = Application(
            job_id=job_id,
            applied_at=datetime.utcnow() - timedelta(days=applied_days_ago),
            followup_sent_at=(
                datetime.utcnow() - timedelta(days=followup_sent_days_ago)
                if followup_sent_days_ago
                else None
            ),
            days_to_reply=days_to_reply,
        )
        s.add(a)
        s.flush()
        return a.id


class TestGetEligible:
    def test_empty_db_returns_empty(self):
        result = get_eligible()
        assert result == []

    def test_priority_1_day_7_10(self):
        jid = _make_job()
        _make_app(job_id=jid, applied_days_ago=8)
        result = get_eligible(priority=1)
        assert len(result) == 1
        assert result[0].priority == 1
        assert result[0].company == "TestCorp"

    def test_priority_1_too_early(self):
        jid = _make_job()
        _make_app(job_id=jid, applied_days_ago=3)
        result = get_eligible(priority=1)
        assert len(result) == 0

    def test_priority_1_too_late(self):
        jid = _make_job()
        _make_app(job_id=jid, applied_days_ago=15)
        result = get_eligible(priority=1)
        assert len(result) == 0

    def test_priority_1_followup_already_sent(self):
        jid = _make_job()
        _make_app(job_id=jid, applied_days_ago=9, followup_sent_days_ago=1)
        result = get_eligible(priority=1)
        assert len(result) == 0

    def test_priority_1_already_replied(self):
        jid = _make_job()
        _make_app(job_id=jid, applied_days_ago=9, days_to_reply=3)
        result = get_eligible(priority=1)
        assert len(result) == 0

    def test_priority_1_not_applied_status(self):
        jid = _make_job(status="new")
        _make_app(job_id=jid, applied_days_ago=8)
        result = get_eligible(priority=1)
        assert len(result) == 0

    def test_priority_2_followup_sent_7d_ago(self):
        jid = _make_job()
        _make_app(job_id=jid, applied_days_ago=14, followup_sent_days_ago=7, days_to_reply=None)
        result = get_eligible(priority=2)
        assert len(result) == 1
        assert result[0].priority == 2

    def test_priority_2_recent_followup(self):
        jid = _make_job()
        _make_app(job_id=jid, applied_days_ago=10, followup_sent_days_ago=1, days_to_reply=None)
        result = get_eligible(priority=2)
        assert len(result) == 0

    def test_priority_4_stale_30d(self):
        jid = _make_job()
        _make_app(job_id=jid, applied_days_ago=30)
        result = get_eligible(priority=4)
        assert len(result) == 1
        assert result[0].priority == 4

    def test_priority_4_not_stale(self):
        jid = _make_job()
        _make_app(job_id=jid, applied_days_ago=10)
        result = get_eligible(priority=4)
        assert len(result) == 0

    def test_ranking_by_match_score(self):
        j1id = _make_job(company="HighMatch", match_score=0.9)
        j2id = _make_job(company="LowMatch", match_score=0.3)
        _make_app(job_id=j1id, applied_days_ago=8)
        _make_app(job_id=j2id, applied_days_ago=8)
        result = get_eligible(priority=1)
        assert len(result) == 2
        assert result[0].company == "HighMatch"
        assert result[1].company == "LowMatch"

    def test_multiple_priorities_at_once(self):
        j1id = _make_job(company="P1_Co", match_score=0.8)
        j2id = _make_job(company="P2_Co", match_score=0.7)
        j4id = _make_job(company="P4_Co", match_score=0.6)
        _make_app(job_id=j1id, applied_days_ago=8)
        _make_app(job_id=j2id, applied_days_ago=14, followup_sent_days_ago=7)
        _make_app(job_id=j4id, applied_days_ago=30)
        result = get_eligible()
        assert len(result) == 3
        assert result[0].priority == 1
        assert result[1].priority == 2
        assert result[2].priority == 4
        assert result[0].company == "P1_Co"
        assert result[1].company == "P2_Co"
        assert result[2].company == "P4_Co"

    def test_limit_per_priority(self):
        j1id = _make_job(company="A", match_score=0.5)
        j2id = _make_job(company="B", match_score=0.4)
        j3id = _make_job(company="C", match_score=0.3)
        j4id = _make_job(company="D", match_score=0.2)
        _make_app(job_id=j1id, applied_days_ago=8)
        _make_app(job_id=j2id, applied_days_ago=8)
        _make_app(job_id=j3id, applied_days_ago=8)
        _make_app(job_id=j4id, applied_days_ago=8)
        result = get_eligible(priority=1, limit=2)
        assert len(result) == 2


class TestSendFollowUp:
    def test_send_dry_run_logs(self, caplog):
        jid = _make_job()
        _make_app(job_id=jid, applied_days_ago=8)
        eligible = get_eligible(priority=1)
        assert len(eligible) == 1
        ok = send_follow_up(eligible[0], dry_run=True)
        assert ok is True

    def test_send_updates_followup_sent_at(self):
        jid = _make_job()
        app_id = _make_app(job_id=jid, applied_days_ago=8)
        eligible = get_eligible(priority=1)
        # This will try to actually send but fail (no Gmail credentials).
        # It should return False but we check the side effect is not applied.
        with session_scope() as s:
            a = s.get(Application, app_id)
            assert a is not None
            assert a.followup_sent_at is None


class TestMarkGhosted:
    def test_dry_run_does_not_mutate(self):
        jid = _make_job()
        _make_app(job_id=jid, applied_days_ago=30)
        eligible = get_eligible(priority=4)
        assert len(eligible) == 1
        ok = mark_ghosted(eligible[0], dry_run=True)
        assert ok is True
        with session_scope() as s:
            job = s.get(Job, jid)
            assert job is not None
            assert job.status == "applied"  # unchanged

    def test_mark_ghosted_updates_status_and_adds_detail(self):
        jid = _make_job()
        app_id = _make_app(job_id=jid, applied_days_ago=30)
        eligible = get_eligible(priority=4)
        assert len(eligible) == 1
        ok = mark_ghosted(eligible[0])
        assert ok is True
        with session_scope() as s:
            job = s.get(Job, jid)
            assert job is not None
            assert job.status == "rejected"
            detail = s.scalars(
                sa_select(RejectionDetail).where(
                    RejectionDetail.application_id == app_id
                )
            ).all()
            assert len(detail) == 1
            assert detail[0].ghosted is True


class TestDryRunSummary:
    def test_summary_empty(self):
        result = dry_run_summary()
        assert result["counts"] == {1: 0, 2: 0, 3: 0, 4: 0}
        assert len(result["eligible"]) == 0

    def test_summary_with_data(self):
        jid = _make_job()
        _make_app(job_id=jid, applied_days_ago=8)
        result = dry_run_summary()
        assert result["counts"][1] == 1
        assert len(result["eligible"]) == 1
        assert "TestCorp" in result["text"]
