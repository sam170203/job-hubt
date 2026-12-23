from __future__ import annotations

import argparse
import contextlib
import getpass
import logging
import signal
import sqlite3
import sys
import threading
from pathlib import Path

from sqlalchemy import text

from job_hunt.db import init_db, session_scope
from job_hunt.observability import configure_logging
from job_hunt.settings import get_data_dir

log = logging.getLogger(__name__)


def main() -> None:
    parser = argparse.ArgumentParser(prog="jobos", description="Job hunt ingestion CLI")
    sub = parser.add_subparsers(dest="command")

    ingest_parser = sub.add_parser("ingest", help="Run ingestion pipeline")
    ingest_parser.add_argument("--source", nargs="*", help="Sources to run (default: all)")
    ingest_parser.add_argument("--once", action="store_true", help="Run once and exit")

    discover_parser = sub.add_parser("discover", help="Run discovery scan")
    discover_parser.add_argument("--review", action="store_true", help="Show unreviewed candidates")
    discover_parser.add_argument("--add", type=str, help="Add a candidate to tracked companies")

    sub.add_parser("status", help="Show scheduler state")

    sub.add_parser("top20", help="Show top 20 jobs")

    cleanup_parser = sub.add_parser("cleanup", help="Deactivate stale jobs")
    cleanup_parser.add_argument("--dry-run", action="store_true",
                                help="Show what would be deactivated")

    fu_parser = sub.add_parser("follow-up", help="Follow-up / ghost escalation engine")
    fu_parser.add_argument("--dry-run", action="store_true",
                           help="Show what would be sent without sending")
    fu_parser.add_argument("--priority", type=int, choices=[1, 2, 3, 4],
                           help="Only show/send this priority tier")
    fu_parser.add_argument("--limit", type=int, default=10,
                           help="Max results per priority")
    fu_parser.add_argument("--send", action="store_true",
                           help="Actually send follow-ups (requires --dry-run to be absent)")
    fu_parser.add_argument("--all", action="store_true",
                           help="Send to ALL eligible (use sparingly)")

    ghost_parser = sub.add_parser("ghost", help="Mark stale applications as ghosted")
    ghost_parser.add_argument("--dry-run", action="store_true",
                              help="Show what would be marked without changing")
    ghost_parser.add_argument("--limit", type=int, default=20,
                              help="Max applications to process")

    agent_parser = sub.add_parser(
        "agent",
        help="LangGraph agent — draft follow-ups/outreach, ask before sending",
    )
    agent_parser.add_argument("--intent", choices=["followup", "outreach", "both"],
                              default="both", help="Which emails to draft")
    agent_parser.add_argument("--priority", type=int, choices=[1, 2, 3],
                              help="Only follow-ups from this priority tier")
    agent_parser.add_argument("--limit", type=int, default=5,
                              help="Max candidates per intent")
    agent_parser.add_argument("--model", type=str, default=None,
                              help="Ollama model (default: OLLAMA_MODEL env or llama3.2)")
    agent_parser.add_argument("--dry-run", action="store_true",
                              help="Draft and preview without sending")

    scrape_parser = sub.add_parser(
        "scrape", help="Find new jobs and add them to the website's inbox"
    )
    scrape_parser.add_argument("--source", nargs="*", help="Sources to run (default: all)")
    scrape_parser.add_argument(
        "--every-hours", type=float, help="Keep running and repeat on this interval"
    )

    sub.add_parser("set-password", help="Set the website password (signs everyone out)")

    backup_parser = sub.add_parser("backup", help="Copy the database safely while it is in use")
    backup_parser.add_argument("file", type=Path, help="New file to write")

    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        sys.exit(0)

    configure_logging()
    init_db()

    if args.command == "scrape":
        sys.exit(_cmd_scrape(args))
    elif args.command == "backup":
        sys.exit(_cmd_backup(args.file))
    elif args.command == "set-password":
        sys.exit(_cmd_set_password())
    elif args.command == "ingest":
        _cmd_ingest(args)
    elif args.command == "discover":
        _cmd_discover(args)
    elif args.command == "status":
        _cmd_status()
    elif args.command == "top20":
        _cmd_top20()
    elif args.command == "cleanup":
        _cmd_cleanup(args)
    elif args.command == "follow-up":
        _cmd_follow_up(args)
    elif args.command == "ghost":
        _cmd_ghost(args)
    elif args.command == "agent":
        _cmd_agent(args)


def _cmd_scrape(args: argparse.Namespace) -> int:
    from job_hunt.scrapers import runner

    unknown = set(args.source or []) - set(runner.SCRAPERS)
    if unknown:
        known = ", ".join(runner.SCRAPERS)
        print(f"Unknown source: {', '.join(sorted(unknown))}. Known: {known}", file=sys.stderr)
        return 2
    if args.every_hours is not None:
        if args.every_hours < 1:
            print("--every-hours must be at least 1, to be polite to the sites.", file=sys.stderr)
            return 2
        stop = threading.Event()
        for sig in (signal.SIGTERM, signal.SIGINT):
            signal.signal(sig, lambda *_: stop.set())
        runner.run_forever(args.every_hours, stop)
        return 0

    report = runner.run_all(args.source)
    for name, count in report.scraped.items():
        print(f"[{name}] found={count}")
    for name, error in report.failed.items():
        print(f"[{name}] FAILED {error}")
    print(f"New jobs: {report.pipeline.promoted}, duplicates: {report.pipeline.duplicates}")
    return 0 if report.ok else 1


def _cmd_backup(target: Path) -> int:
    if target.exists():
        print(f"{target} already exists; choose a new name.", file=sys.stderr)
        return 1
    with (
        contextlib.closing(sqlite3.connect(get_data_dir() / "jobs.db")) as source,
        contextlib.closing(sqlite3.connect(target)) as copy,
    ):
        source.backup(copy)
    target.chmod(0o600)
    print(f"Saved {target}. Resume PDFs are separate: {get_data_dir() / 'resumes'}")
    return 0


def _cmd_set_password() -> int:
    from job_hunt.auth.service import set_password

    first = getpass.getpass("New password: ")
    if first != getpass.getpass("Repeat it: "):
        print("The passwords do not match.", file=sys.stderr)
        return 1
    try:
        with session_scope() as s:
            set_password(s, first)
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 1
    print("Password set. Everyone has been signed out.")
    return 0


def _cmd_ingest(args: argparse.Namespace) -> None:
    from job_hunt.ingestion.pipeline import run_ingestion
    from job_hunt.ingestion.scheduler import DEFAULT_INTERVALS, run_scheduler_loop

    sources = args.source
    if args.once or sources:
        metrics = run_ingestion(sources)
        _print_metrics(metrics)
    else:
        source_fns = {name: lambda n=name: run_ingestion([n]) for name in DEFAULT_INTERVALS}
        run_scheduler_loop(source_fns, intervals=DEFAULT_INTERVALS, once=False)


def _cmd_discover(args: argparse.Namespace) -> None:
    from job_hunt.ingestion.discovery import run_full_discovery
    from job_hunt.ingestion.models import DiscoveryCandidate

    with session_scope() as s:
        if args.review:
            candidates = s.query(DiscoveryCandidate).filter(
                DiscoveryCandidate.reviewed == 0
            ).all()
            if not candidates:
                print("No unreviewed candidates.")
                return
            print(f"{'ID':<5} {'Company':<25} {'Source':<15} {'Discovered':<20}")
            print("-" * 65)
            for c in candidates:
                discovered = c.discovered_at.strftime("%Y-%m-%d") if c.discovered_at else "N/A"
                dfrom = c.discovered_from or "N/A"
                print(f"{c.id:<5} {c.company_name:<25} {dfrom:<15} {discovered:<20}")
            return

        if args.add:
            candidate = s.query(DiscoveryCandidate).filter(
                DiscoveryCandidate.company_name.ilike(args.add)
            ).first()
            if candidate:
                candidate.added = 1
                candidate.reviewed = 1
                print(f"Added {candidate.company_name} to tracked companies.")
                print("  Run `jobos ingest --once` to sync.")
            else:
                print(f"No candidate found matching '{args.add}'")
            return

    result = run_full_discovery()
    found = result["candidates_found"]
    stored = result["candidates_stored"]
    print(f"Discovery complete: {found} found, {stored} stored")
    print(f"  {result['unreviewed']} unreviewed candidates")
    print("  Run `jobos discover --review` to see them")


def _cmd_cleanup(args: argparse.Namespace) -> None:
    from job_hunt.ingestion.cleanup import run_cleanup

    result = run_cleanup()
    print(f"Deactivated by age: {result['deactivated_by_age']}")
    print(f"Deactivated by absence: {result['deactivated_by_absence']}")


def _cmd_status() -> None:
    from job_hunt.ingestion.scheduler import load_state
    state = load_state()
    if not state.sources:
        print("No scheduler state found. Run `jobos ingest --once` first.")
        return
    print(f"{'Source':<15} {'Last Run':<25} {'Next Run':<25} {'Failures':<10}")
    print("-" * 75)
    for name, src_state in state.sources.items():
        import time
        fmt = "%Y-%m-%d %H:%M:%S"
        last_run = src_state.last_run
        next_run = src_state.next_run
        last = time.strftime(fmt, time.localtime(last_run)) if last_run else "never"
        nxt = time.strftime(fmt, time.localtime(next_run)) if next_run else "now"
        print(f"{name:<15} {last:<25} {nxt:<25} {src_state.consecutive_failures:<10}")


def _cmd_top20() -> None:
    with session_scope() as s:
        rows = s.execute(
            text("""
                SELECT company, title, priority_score, apply_url, source
                FROM ingested_jobs
                WHERE is_active = 1
                ORDER BY priority_score DESC NULLS LAST
                LIMIT 20
            """)
        ).all()

    if not rows:
        print("No jobs found. Run `jobos ingest --once` first.")
        return

    print(f"{'Rank':<5} {'Company':<20} {'Title':<45} {'Score':<8} {'Source':<12}")
    print("-" * 90)
    for i, row in enumerate(rows, 1):
        score = row.priority_score or 0
        print(f"{i:<5} {row.company:<20} {row.title[:44]:<45} {score:<8} {row.source:<12}")


def _cmd_follow_up(args: argparse.Namespace) -> None:
    from job_hunt.followup import dry_run_summary, get_eligible, send_follow_up
    from job_hunt.tracker.recipients import resolve_recruiter_email

    if args.dry_run or not args.send:
        result = dry_run_summary(priority=args.priority, limit=args.limit)
        print(result["text"])
        return

    # Send mode
    eligible = get_eligible(priority=args.priority, limit=None if args.all else args.limit)
    if not eligible:
        print("No eligible follow-ups.")
        return

    counts = {"sent": 0, "drafted": 0, "failed": 0}
    for e in eligible:
        with session_scope() as s:
            email, _name = resolve_recruiter_email(s, e.job_id, e.company)
        if email and input(f"  Send to {email} ({e.company} — {e.title})? [y/N] ").lower() != "y":
            email = None
        outcome = send_follow_up(e, contact_email=email)
        counts[outcome] = counts.get(outcome, 0) + 1
        print(f"  [{outcome}] P{e.priority} {e.company} — {e.title}")

    print(
        f"\nSent {counts['sent']}, saved {counts['drafted']} as Gmail drafts, "
        f"failed {counts['failed']}."
    )
    if counts["drafted"]:
        print("Drafts are not counted as sent: open Gmail, add the address and send them.")


def _cmd_ghost(args: argparse.Namespace) -> None:
    from job_hunt.followup import get_eligible, mark_ghosted

    eligible = get_eligible(priority=4, limit=args.limit)
    if not eligible:
        print("No stale applications to ghost.")
        return

    if args.dry_run:
        print(f"\nWould mark {len(eligible)} applications as ghosted:\n")
        for e in eligible:
            print(f"  {e.company:25s} {e.title:35s} applied={e.days_since_apply}d")
        return

    marked = 0
    for e in eligible:
        ok = mark_ghosted(e)
        if ok:
            marked += 1
        print(f"  {'✓' if ok else '✗'} {e.company} — {e.title}")

    print(f"\nMarked {marked}/{len(eligible)} as ghosted.")


def _cmd_agent(args: argparse.Namespace) -> None:
    from job_hunt.agent import run_agent

    if not args.dry_run:
        print("Agent mode: Ollama drafts each email, you approve one-by-one before sending.")
        print("(use --dry-run to preview without sending, Ctrl-C to abort at any time)")

    result = run_agent(
        intent=args.intent,
        priority=args.priority,
        limit=args.limit,
        model=args.model,
        dry_run=args.dry_run,
    )

    total = len(result.get("candidates", []))
    sent = result.get("sent_count", 0)
    mode = "would send" if args.dry_run else "sent"
    print(f"\nCandidates: {total} | {mode}: {sent}")


def _print_metrics(metrics: dict) -> None:
    total = metrics.get("total_found", 0)
    new = metrics.get("total_new", 0)
    dupes = metrics.get("total_duplicates", 0)
    errors = metrics.get("total_errors", 0)
    print(f"Found: {total} | New: {new} | Duplicates: {dupes} | Errors: {errors}")
    for src in metrics.get("sources_run", []):
        err = src.get("error")
        if err:
            print(f"  [{src['source']}] ERROR: {err}")
        else:
            found = src.get("found", 0)
            new = src.get("new", 0)
            dupes = src.get("duplicates", 0)
            print(f"  [{src['source']}] found={found} new={new} dupes={dupes}")
    if total == 0 and new == 0 and dupes == 0 and errors == 0:
        print("  (no results — sources may be down or empty)")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    main()
