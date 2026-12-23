"""Scrape runner and account commands."""

import sys
import threading

import pytest

from job_hunt.auth.service import is_configured
from job_hunt.db import init_db, session_scope
from job_hunt.ingestion import cli
from job_hunt.scrapers import runner
from job_hunt.scrapers.base import RawJob


class Broken:
    source = "x"

    def run(self):
        raise RuntimeError("site changed")


class Working:
    source = "lever"

    def run(self):
        return [
            RawJob(
                "lever",
                "1",
                {
                    "text": "Backend Engineer",
                    "hostedUrl": "https://jobs.lever.co/acme/1",
                    "company": "Acme",
                    "_company_name": "Acme",
                    "descriptionPlain": "Python",
                    "categories": {"location": "Remote"},
                },
            )
        ]


def run_cli(monkeypatch, *argv):
    monkeypatch.setattr(sys, "argv", ["jobos", *argv])
    with pytest.raises(SystemExit) as exc:
        cli.main()
    return exc.value.code


def test_one_broken_source_does_not_stop_the_rest(monkeypatch, capsys):
    monkeypatch.setattr(runner, "SCRAPERS", {"x": Broken, "lever": Working})
    assert run_cli(monkeypatch, "scrape") == 0
    out = capsys.readouterr().out
    assert "[x] FAILED RuntimeError: site changed" in out
    assert "New jobs: 1" in out


def test_exit_code_tells_cron_when_everything_failed(monkeypatch):
    monkeypatch.setattr(runner, "SCRAPERS", {"x": Broken})
    assert run_cli(monkeypatch, "scrape") == 1
    assert run_cli(monkeypatch, "scrape", "--source", "nope") == 2


def test_loop_survives_a_crash_and_stops(monkeypatch):
    stop, runs = threading.Event(), []

    def crash():
        runs.append(1)
        stop.set()
        raise RuntimeError

    monkeypatch.setattr(runner, "run_all", crash)
    runner.run_forever(1, stop)
    assert runs == [1]


@pytest.mark.parametrize(
    ("answers", "code"),
    [(["long enough pw", "long enough pw"], 0), (["long enough pw", "typo"], 1), (["x", "x"], 1)],
)
def test_set_password(monkeypatch, answers, code):
    init_db()
    replies = iter(answers)
    monkeypatch.setattr(cli.getpass, "getpass", lambda _: next(replies))
    assert run_cli(monkeypatch, "set-password") == code
    with session_scope() as s:
        assert is_configured(s) is (code == 0)


def test_backup_is_a_working_copy_and_never_overwrites(monkeypatch, tmp_path):
    import sqlite3

    init_db()
    with session_scope() as s:
        from job_hunt.auth.service import set_password

        set_password(s, "long enough pw")
    target = tmp_path / "copy.db"
    assert run_cli(monkeypatch, "backup", str(target)) == 0
    with sqlite3.connect(target) as copy:
        assert copy.execute("SELECT COUNT(*) FROM auth_credentials").fetchone() == (1,)
    assert run_cli(monkeypatch, "backup", str(target)) == 1
