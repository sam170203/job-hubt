"""Follow-ups must never claim a send that did not happen."""

from datetime import datetime, timedelta

import pytest
from googleapiclient.errors import HttpError
from httplib2 import Response

from job_hunt.db import init_db, session_scope
from job_hunt.followup import gmail_send
from job_hunt.followup.engine import get_eligible, send_follow_up
from job_hunt.models import Application, GmailMessage, Job
from job_hunt.tracker.recipients import resolve_recruiter_email


class FakeRequest:
    def __init__(self, outcome):
        self.outcome = outcome

    def execute(self, num_retries=None):
        assert num_retries == 0, "a retry could send the same mail twice"
        if isinstance(self.outcome, Exception):
            raise self.outcome
        return self.outcome


@pytest.fixture
def due_application():
    init_db()
    now = datetime.utcnow()
    with session_scope() as s:
        job = Job(
            source="t", company="Acme", title="SWE", url="u", scraped_at=now, status="applied"
        )
        s.add(job)
        s.flush()
        app = Application(job_id=job.id, applied_at=now - timedelta(days=8))
        s.add(app)
        s.flush()
        return app.id


def _followup_sent_at(app_id):
    with session_scope() as s:
        return s.get(Application, app_id).followup_sent_at


def test_unknown_address_makes_an_unaddressed_draft_and_stays_due(due_application, monkeypatch):
    seen = {}

    def fake_draft(to, subject, body, cc=None):
        seen["to"] = to
        return "d1"

    monkeypatch.setattr(gmail_send, "create_draft", fake_draft)
    assert send_follow_up(get_eligible(priority=1)[0]) == "drafted"
    assert seen["to"] is None
    assert _followup_sent_at(due_application) is None
    assert get_eligible(priority=1), "a draft is not a send; it must remain due"


def test_real_send_is_recorded(due_application, monkeypatch):
    monkeypatch.setattr(gmail_send, "send_email", lambda **kw: True)
    assert send_follow_up(get_eligible(priority=1)[0], contact_email="r@acme.io") == "sent"
    assert _followup_sent_at(due_application) is not None


def test_failed_send_is_not_recorded(due_application):
    # No token in the temp data dir, so this exercises the real failure path.
    assert send_follow_up(get_eligible(priority=1)[0], contact_email="r@acme.io") == "failed"
    assert _followup_sent_at(due_application) is None


@pytest.mark.parametrize(
    ("outcome", "expected"),
    [
        (HttpError(Response({"status": 400}), b"{}"), gmail_send.GmailRejected),
        (HttpError(Response({"status": 503}), b"{}"), gmail_send.GmailUncertain),
        (TimeoutError(), gmail_send.GmailUncertain),
    ],
)
def test_failures_are_classified(outcome, expected):
    with pytest.raises(expected):
        gmail_send._execute(FakeRequest(outcome))


@pytest.mark.parametrize(
    "bad", ["", "nope", "a@b", "a@b.co\nBcc: x@y.co", "a@b.co, c@d.co", "A <a@b.co>"]
)
def test_bad_addresses_are_refused(bad):
    assert not gmail_send.is_valid_email(bad)


def test_robot_senders_are_never_suggested():
    init_db()
    now = datetime.utcnow()
    with session_scope() as s:
        job = Job(source="t", company="Acme", title="SWE", url="u", scraped_at=now)
        s.add(job)
        s.flush()
        s.add(
            GmailMessage(msg_id="1", from_addr="Jobs <jobs-noreply@board.com>", job_id_match=job.id)
        )
        s.flush()
        assert resolve_recruiter_email(s, job.id, "Acme") == (None, None)
        s.add(GmailMessage(msg_id="2", from_addr="Ana <ana@acme.io>", job_id_match=job.id))
        s.flush()
        assert resolve_recruiter_email(s, job.id, "Acme") == ("ana@acme.io", "Ana")
