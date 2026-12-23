"""The daily loop through the HTTP API: track, remind, draft, send, review."""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import pytest
from sqlalchemy import select

from job_hunt.api.routes import drafts as draft_routes
from job_hunt.clock import iso_z, utcnow
from job_hunt.db import session_scope
from job_hunt.followup import gmail_send
from job_hunt.models import Draft, Reminder, Resume, TrackerEvent


def ago(**kw):
    return iso_z(utcnow() - timedelta(**kw))


def ahead(**kw):
    return iso_z(utcnow() + timedelta(**kw))


def track(api, job, **fields):
    r = api.post("/api/applications", json={"jobId": job, **fields})
    assert r.status_code == 200, r.text
    return r.json()


def due(api):
    return api.get("/api/reminders").json()


def kinds(api, job, due_only=False):
    rows = api.get(f"/api/reminders?due={str(due_only).lower()}").json()
    return sorted(r["kind"] for r in rows if r["jobId"] == job)


# ── Tracker ───────────────────────────────────────────────────────────────


def test_skipping_does_not_put_a_job_on_the_board(api, make_job):
    """Regression: a skipped job came back as "Interested" after a reload."""
    job = make_job()
    assert track(api, job, stage=None, hidden=True)["stage"] is None
    [state] = api.get("/api/applications").json()
    assert (state["stage"], state["hidden"]) == (None, True)


@pytest.mark.parametrize(
    ("body", "status"),
    [
        ({"jobId": "db:999", "stage": "Applied"}, 404),
        ({"jobId": "openai-001", "stage": "Applied"}, 422),
        ({"jobId": "db:99999999999999999999", "stage": "Applied"}, 422),
        ({"jobId": "db:1", "stage": "Hired"}, 422),
        ({"jobId": "db:1", "stage": "Applied", "appliedAt": "yesterday"}, 422),
        ({"jobId": "db:1", "stage": "Applied", "resumeId": "missing"}, 422),
        ({"jobId": "db:1", "stage": "Applied", "outcomeData": "{oops"}, 422),
    ],
)
def test_bad_input_is_a_clear_error_not_a_crash(api, make_job, body, status):
    assert make_job() == "db:1"
    r = api.post("/api/applications", json=body)
    assert r.status_code == status
    assert r.json()["detail"]
    assert api.get("/api/applications").json() == [], "a rejected request must change nothing"


def test_offsets_are_stored_as_utc(api, make_job):
    job = make_job()
    state = track(api, job, stage="Applied", appliedAt="2026-12-01T05:30:00+05:30")
    assert state["appliedAt"] == "2026-12-01T00:00:00Z"


def test_patch_can_clear_a_field(api, make_job):
    job = make_job()
    track(api, job, stage="Applied", appliedAt=ago(days=1))
    r = api.patch(f"/api/applications/{job}", json={"stage": "Interested", "appliedAt": None})
    assert (r.json()["stage"], r.json()["appliedAt"]) == ("Interested", None)


def test_resume_counts_follow_the_board_and_do_not_inflate(api, make_job):
    with session_scope() as s:
        s.add(
            Resume(
                id="r1", filename_original="a", filename_stored="a", name="CV", uploaded_at=utcnow()
            )
        )
    job = make_job()
    for stage in ("Applied", "Interested", "Applied", "Interview", "Applied", "Offer"):
        track(api, job, stage=stage, resumeId="r1", appliedAt=ago(days=1))
    [resume] = api.get("/api/resumes").json()
    assert (resume["applicationsCount"], resume["interviewsCount"], resume["offersCount"]) == (
        1,
        1,
        1,
    )


def test_unknown_facts_are_null_not_invented(api, make_job):
    """Regression: unscored jobs were shown as a 70% match, onsite, in the US."""
    make_job()
    [job] = api.get("/api/jobs").json()
    assert [job[k] for k in ("matchScore", "workMode", "country", "tier")] == [None] * 4


@pytest.fixture
def good_match(make_job):
    with session_scope() as s:
        s.add(
            Resume(
                id="r1",
                filename_original="a",
                filename_stored="a",
                name="CV",
                role_profile="ML",
                extracted_skills=["Python", "PyTorch"],
                extracted_text="Python Python Python PyTorch PyTorch PyTorch",
                uploaded_at=utcnow(),
            )
        )
    return make_job(
        role_tag="ML",
        tech_tags=["Python", "PyTorch"],
        jd_text="Python Python Python PyTorch PyTorch PyTorch",
    )


def queue(api):
    return [i["job"]["id"] for i in api.get("/api/today/queue").json()]


@pytest.mark.parametrize("stage", ["Applied", "OA", "Interview", "HR", "Offer", "Rejected"])
def test_queue_never_recommends_a_job_in_progress(api, good_match, stage):
    assert queue(api) == [good_match]
    track(api, good_match, stage=stage, appliedAt=ago(days=1))
    assert queue(api) == []


def test_snooze_hides_then_returns(api, good_match):
    r = api.post(f"/api/applications/{good_match}/snooze", json={"until": ahead(days=1)})
    assert r.status_code == 200 and r.json()["stage"] is None
    assert queue(api) == []
    from job_hunt.models import TrackerState

    with session_scope() as s:
        s.scalar(select(TrackerState)).snoozed_until = utcnow() - timedelta(seconds=1)
    assert queue(api) == [good_match]
    past = api.post(f"/api/applications/{good_match}/snooze", json={"until": ago(days=1)})
    assert past.status_code == 422


def test_editing_a_snoozed_job_keeps_the_snooze(api, make_job):
    job = make_job()
    api.post(f"/api/applications/{job}/snooze", json={"until": ahead(days=2)})
    assert track(api, job, stage="Interested", savedAt=ago(hours=1))["snoozedUntil"]


# ── Reminders ─────────────────────────────────────────────────────────────


def test_repeated_saves_create_one_set_of_reminders(api, make_job):
    job, applied = make_job(), ago(days=8)
    for _ in range(3):
        track(api, job, stage="Applied", appliedAt=applied)
    assert kinds(api, job) == ["follow_up_1", "no_reply"]
    assert kinds(api, job, due_only=True) == ["follow_up_1"]


def test_done_and_dismissed_reminders_stay_gone(api, make_job):
    job, applied = make_job(), ago(days=8)
    track(api, job, stage="Applied", appliedAt=applied)
    [r] = due(api)
    assert api.post(f"/api/reminders/{r['id']}/action", json={"action": "dismiss"}).is_success
    track(api, job, stage="Applied", appliedAt=applied, position=4)
    assert due(api) == []
    again = api.post(f"/api/reminders/{r['id']}/action", json={"action": "done"})
    assert again.status_code == 409


def test_finishing_follow_up_1_schedules_follow_up_2(api, make_job):
    job = make_job()
    track(api, job, stage="Applied", appliedAt=ago(days=8))
    [r] = due(api)
    api.post(f"/api/reminders/{r['id']}/action", json={"action": "done"})
    assert due(api) == []
    assert kinds(api, job) == ["follow_up_2", "no_reply"]


def test_a_reply_closes_follow_ups_and_moving_back_reopens(api, make_job):
    job, applied = make_job(), ago(days=8)
    track(api, job, stage="Applied", appliedAt=applied)
    track(api, job, stage="Interview", appliedAt=applied)
    assert kinds(api, job) == []
    track(api, job, stage="Applied", appliedAt=applied)
    assert kinds(api, job) == ["follow_up_1", "no_reply"]


def test_very_old_application_asks_to_close_not_to_follow_up(api, make_job):
    job = make_job()
    track(api, job, stage="Applied", appliedAt=ago(days=60))
    assert kinds(api, job, due_only=True) == ["no_reply"]


def test_reminder_snooze(api, make_job):
    job = make_job()
    track(api, job, stage="Interested", savedAt=ago(days=6))
    [r] = due(api)
    assert r["kind"] == "stale_save"
    url = f"/api/reminders/{r['id']}/action"
    assert api.post(url, json={"action": "snooze"}).status_code == 422
    assert api.post(url, json={"action": "snooze", "until": ahead(days=1)}).is_success
    assert due(api) == []
    track(api, job, stage="Interested", savedAt=r["dueAt"])  # any later edit
    assert api.post("/api/reminders/999/action", json={"action": "done"}).status_code == 404


def test_interview_and_offer_dates_from_the_website_form(api, make_job):
    job = make_job()
    rounds = {
        "rounds": [
            {"outcome": "pending", "scheduledAt": ahead(hours=10)},
            {"outcome": "pending", "scheduledAt": ago(days=3)},
            {"outcome": "passed", "scheduledAt": ahead(days=5)},
            {"outcome": "pending", "scheduledAt": "garbage"},
        ]
    }
    track(api, job, stage="Interview", outcomeData=json.dumps(rounds))
    assert kinds(api, job) == ["interview_prep"], "past, finished and invalid rounds are ignored"
    assert len(due(api)) == 1

    offer = {"offerDeadline": ahead(days=1), "offerDecision": None}
    track(api, job, stage="Offer", outcomeData=json.dumps(offer))
    assert kinds(api, job) == ["offer_deadline"]
    offer["offerDecision"] = "accepted"
    track(api, job, stage="Offer", outcomeData=json.dumps(offer))
    assert kinds(api, job) == []


def test_interview_round_endpoint_creates_a_reminder(api, make_job):
    job = make_job()
    track(api, job, stage="Interview")
    r = api.post(
        f"/api/applications/{job}/interview-rounds",
        json={"roundNumber": 1, "scheduledAt": ahead(hours=5)},
    )
    assert r.status_code == 200
    assert kinds(api, job) == ["interview_prep"]


def test_custom_reminder_survives_stage_changes(api, make_job):
    job = make_job()
    body = {"jobId": job, "dueAt": ago(minutes=1), "note": "Ask Ana for a referral"}
    assert api.post("/api/reminders", json=body).status_code == 201
    track(api, job, stage="Applied", appliedAt=ago(days=1))
    assert [r["note"] for r in due(api)] == ["Ask Ana for a referral"]


# ── Drafts ────────────────────────────────────────────────────────────────


@pytest.fixture
def draft(api, make_job):
    job = make_job()
    track(api, job, stage="Applied", appliedAt=ago(days=8))
    d = api.post("/api/drafts", json={"jobId": job, "kind": "follow_up_1"}).json()
    r = api.patch(f"/api/drafts/{d['id']}", json={"recipient": "ana@acme.io"})
    assert r.status_code == 200
    return r.json()


@pytest.fixture
def outbox(monkeypatch):
    """Replace only the network call; everything before it is real."""
    sent: list[tuple[str, str, str]] = []

    def deliver(to, subject, body):
        sent.append((to, subject, body))
        return f"gm-{len(sent)}"

    monkeypatch.setattr(draft_routes.gmail_send, "deliver", deliver)
    return sent


def test_draft_is_reused_and_editable(api, draft, outbox):
    again = api.post("/api/drafts", json={"jobId": draft["jobId"], "kind": "follow_up_1"})
    assert (again.status_code, again.json()["id"]) == (200, draft["id"])
    assert "Acme" in draft["subject"]
    bad = api.patch(f"/api/drafts/{draft['id']}", json={"recipient": "a@b.co\nBcc: c@d.co"})
    assert bad.status_code == 422
    assert outbox == [], "creating and editing must never send"


def test_send_records_history_and_completes_the_reminder(api, draft, outbox):
    api.patch(f"/api/drafts/{draft['id']}", json={"body": "My own words"})
    r = api.post(f"/api/drafts/{draft['id']}/send")
    assert (r.status_code, r.json()["status"]) == (200, "sent")
    assert outbox == [("ana@acme.io", draft["subject"], "My own words")]
    assert due(api) == []
    assert "follow_up_2" in kinds(api, draft["jobId"])
    assert api.post(f"/api/drafts/{draft['id']}/send").status_code == 409
    assert api.patch(f"/api/drafts/{draft['id']}", json={"body": "x"}).status_code == 409
    assert api.delete(f"/api/drafts/{draft['id']}").status_code == 409
    assert len(outbox) == 1


def test_double_click_sends_once(api, draft, monkeypatch):
    import time

    calls = []

    def slow(to, subject, body):
        calls.append(to)
        time.sleep(0.3)
        return "gm"

    monkeypatch.setattr(draft_routes.gmail_send, "deliver", slow)
    with ThreadPoolExecutor(4) as pool:
        codes = sorted(
            r.status_code
            for r in pool.map(lambda _: api.post(f"/api/drafts/{draft['id']}/send"), range(4))
        )
    assert codes == [200, 409, 409, 409]
    assert len(calls) == 1


def _raise(exc):
    def deliver(*_):
        raise exc

    return deliver


def test_refused_send_can_be_retried(api, draft, monkeypatch):
    error = gmail_send.GmailRejected("Gmail refused the message (400): bad")
    monkeypatch.setattr(draft_routes.gmail_send, "deliver", _raise(error))
    assert api.post(f"/api/drafts/{draft['id']}/send").status_code == 502
    [d] = api.get("/api/drafts").json()
    assert (d["status"], d["sentAt"]) == ("failed", None)
    monkeypatch.setattr(draft_routes.gmail_send, "deliver", lambda *_: "ok")
    assert api.post(f"/api/drafts/{draft['id']}/send").status_code == 200


@pytest.mark.parametrize("went_out", [True, False])
def test_uncertain_send_asks_the_user_and_never_resends(api, draft, monkeypatch, went_out):
    monkeypatch.setattr(
        draft_routes.gmail_send, "deliver", _raise(gmail_send.GmailUncertain("Dropped."))
    )
    r = api.post(f"/api/drafts/{draft['id']}/send")
    assert r.status_code == 502 and "Sent folder" in r.json()["detail"]
    assert api.post(f"/api/drafts/{draft['id']}/send").status_code == 409
    r = api.post(f"/api/drafts/{draft['id']}/resolve", json={"sent": went_out})
    assert r.json()["status"] == ("sent" if went_out else "draft")


def test_crash_while_sending_is_treated_as_uncertain(api, draft, monkeypatch):
    monkeypatch.setattr(draft_routes.gmail_send, "deliver", _raise(RuntimeError("boom")))
    r = api.post(f"/api/drafts/{draft['id']}/send")
    assert r.status_code == 500
    assert "boom" not in r.text and r.json()["requestId"] == r.headers["x-request-id"]
    assert api.get("/api/drafts").json()[0]["status"] == "unknown"


def test_interrupted_send_can_be_settled_only_after_a_pause(api, draft):
    with session_scope() as s:
        d = s.get(Draft, draft["id"])
        d.status, d.updated_at = "sending", utcnow()
    url = f"/api/drafts/{draft['id']}/resolve"
    assert api.post(url, json={"sent": False}).status_code == 409
    with session_scope() as s:
        s.get(Draft, draft["id"]).updated_at = utcnow() - timedelta(minutes=5)
    assert api.post(url, json={"sent": False}).json()["status"] == "draft"


def test_without_gmail_setup_the_message_says_what_to_do(api, draft):
    assert api.get("/api/gmail/status").json()["canSend"] is False
    r = api.post(f"/api/drafts/{draft['id']}/send")
    assert r.status_code == 503 and "setup_gmail.py --send" in r.json()["detail"]


def test_send_needs_a_recipient_and_follow_up_needs_an_application(api, make_job, outbox):
    job = make_job()
    r = api.post("/api/drafts", json={"jobId": job, "kind": "follow_up_1"})
    assert r.status_code == 409
    d = api.post("/api/drafts", json={"jobId": job, "kind": "outreach"}).json()
    assert d["recipient"] is None, "never guess an address"
    assert api.post(f"/api/drafts/{d['id']}/send").status_code == 422
    assert outbox == []


# ── Weekly review ─────────────────────────────────────────────────────────


def test_weekly_review_counts(api, make_job, outbox):
    a, b, c, old = (make_job(company=x) for x in "ABCD")
    week = "2026-12-14"  # a Monday
    track(api, a, stage="Applied", savedAt="2026-12-14T09:00:00Z", appliedAt="2026-12-15T09:00:00Z")
    track(api, b, stage="Applied", appliedAt="2026-12-20T23:59:59Z")
    track(api, c, stage="Interested", savedAt="2026-12-16T09:00:00Z")
    track(api, old, stage="Applied", appliedAt="2026-12-13T23:59:59Z")
    r = api.get(f"/api/review/weekly?weekOf={week}").json()
    assert (r["weekStart"], r["weekEnd"]) == ("2026-12-14", "2026-12-20")
    assert (r["saved"], r["applied"], r["appliedTotal"]) == (2, 2, 3)
    assert r["appliedByDay"] == [0, 1, 0, 0, 0, 0, 1]


def test_weekly_review_uses_the_users_time_zone(api, make_job):
    job = make_job()
    # 20:00 UTC on Sunday is already Monday in India.
    track(api, job, stage="Applied", appliedAt="2026-12-13T20:00:00Z")
    utc = api.get("/api/review/weekly?weekOf=2026-12-14").json()
    india = api.get("/api/review/weekly?weekOf=2026-12-14&tz=Asia/Kolkata").json()
    assert utc["applied"] == 0
    assert (india["applied"], india["appliedByDay"][0]) == (1, 1)


def test_weekly_review_counts_a_job_once(api, make_job):
    job = make_job()
    for stage in ("Applied", "Interview", "Applied", "Interview", "Offer"):
        track(api, job, stage=stage, appliedAt=ago(days=1))
    r = api.get("/api/review/weekly").json()
    assert (r["responses"], r["interviews"], r["offers"], r["respondedTotal"]) == (1, 1, 1, 1)


@pytest.mark.parametrize("query", ["tz=Mars/Base", "tz=../etc/passwd", "weekOf=9999-12-31"])
def test_weekly_review_rejects_bad_input(api, query):
    assert api.get(f"/api/review/weekly?{query}").status_code == 422


def test_dst_week_has_the_right_length():
    from datetime import date
    from zoneinfo import ZoneInfo

    from job_hunt.tracker.weekly import week_bounds

    _, start, end = week_bounds(date(2026, 3, 25), ZoneInfo("Europe/Berlin"))
    assert end - start == timedelta(days=7) - timedelta(hours=1)


# ── Other fixed bugs ──────────────────────────────────────────────────────


def test_resume_match_finds_the_job_by_its_public_id(api, good_match):
    """Regression: "db:1" was compared with the number 1, so the job was never used."""
    r = api.post("/api/resumes/match", json={"resumeId": "r1", "jobId": good_match})
    assert r.status_code == 200
    assert set(r.json()["matchedSkills"]) == {"Python", "PyTorch"}
    explicit = {"resumeId": "r1", "jobId": good_match, "jdSkills": [{"name": "Go"}]}
    assert api.post("/api/resumes/match", json=explicit).json()["missingSkills"] == ["Go"]


def test_non_pdf_upload_is_refused(api):
    files = {"file": ("cv.pdf", b"MZ not a pdf", "application/pdf")}
    assert api.post("/api/resumes", files=files).status_code == 422


def test_skill_type_errors_are_422(api):
    skill = api.post("/api/skills", json={"skillName": " Go "}).json()
    assert skill["skillName"] == "Go"
    assert api.patch(f"/api/skills/{skill['id']}", json={"stars": "many"}).status_code == 422


def test_legacy_followup_send_needs_an_address(api):
    assert api.post("/api/followups/1/send").status_code == 422
    r = api.post("/api/followups/1/send?contact_email=a@b.co")
    assert r.status_code == 409


def test_events_are_written_once_per_change(api, make_job):
    job, applied = make_job(), ago(days=1)
    for _ in range(2):
        track(api, job, stage="Applied", appliedAt=applied)
    with session_scope() as s:
        assert len(s.scalars(select(TrackerEvent)).all()) == 1
        assert len(s.scalars(select(Reminder)).all()) == 2


def test_legacy_feedback_fields_are_saved(api, make_job):
    """Regression: these were set on the object but had no mapped column."""
    from job_hunt.models import Application

    make_job()
    with session_scope() as s:
        s.add(Application(id=1, job_id=1, applied_at=utcnow()))
    body = {"stage": "Interview", "position": 3}
    assert api.post("/legacy/api/applications/1/outcome", json=body).status_code == 200
    with session_scope() as s:
        row = s.get(Application, 1)
        assert (row.stage, row.position) == ("Interview", 3)


def test_tracked_filter_finds_jobs_older_than_the_page(api, make_job):
    old, _new = make_job(company="Old"), make_job(company="New")
    track(api, old, stage="Applied", appliedAt=ago(days=1))
    assert [j["company"] for j in api.get("/api/jobs?tracked=true").json()] == ["Old"]


def test_activity_is_real_history(api, make_job):
    assert api.get("/api/activity").json() == []
    job = make_job()
    track(api, job, stage="Interested", savedAt=ago(days=1))
    track(api, job, stage="Interested", savedAt=ago(days=1), hidden=True)
    rows = api.get("/api/activity").json()
    assert [(r["kind"], r["fromStage"], r["toStage"]) for r in rows] == [
        ("skipped", None, None),
        ("stage", None, "Interested"),
    ]
