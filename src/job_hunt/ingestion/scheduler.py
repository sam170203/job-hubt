from __future__ import annotations

import json
import logging
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass
from pathlib import Path

log = logging.getLogger(__name__)

STATE_FILE = "scheduler_state.json"

BACKOFF_DELAYS = [30, 120, 300, 1800]  # seconds: 30s, 2m, 5m, 30m

DEFAULT_INTERVALS: dict[str, int] = {
    "greenhouse": 3600,    # 1 hour
    "lever": 3600,         # 1 hour
    "wellfound": 7200,     # 2 hours
}

SourceFn = Callable[[], dict]


@dataclass
class SourceState:
    last_run: float = 0.0
    consecutive_failures: int = 0
    next_run: float = 0.0

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> SourceState:
        return cls(**d)


@dataclass
class SchedulerState:
    sources: dict[str, SourceState] = None

    def __post_init__(self):
        if self.sources is None:
            self.sources = {}

    def to_dict(self) -> dict:
        return {"sources": {k: v.to_dict() for k, v in self.sources.items()}}

    @classmethod
    def from_dict(cls, d: dict) -> SchedulerState:
        sources = {k: SourceState.from_dict(v) for k, v in d.get("sources", {}).items()}
        return cls(sources=sources)


def _get_state_path() -> Path:
    from job_hunt.settings import get_data_dir
    return get_data_dir() / STATE_FILE


def load_state() -> SchedulerState:
    path = _get_state_path()
    if path.exists():
        try:
            data = json.loads(path.read_text())
            return SchedulerState.from_dict(data)
        except (json.JSONDecodeError, KeyError):
            log.warning("Corrupted scheduler state, starting fresh")
    return SchedulerState()


def save_state(state: SchedulerState) -> None:
    path = _get_state_path()
    path.write_text(json.dumps(state.to_dict(), indent=2))


def calculate_backoff(consecutive_failures: int) -> float:
    if consecutive_failures <= 0:
        return 0.0
    idx = min(consecutive_failures - 1, len(BACKOFF_DELAYS) - 1)
    return float(BACKOFF_DELAYS[idx])


def check_interval(
    state: SourceState,
    interval: int,
    now: float,
) -> bool:
    if state.next_run > 0 and now < state.next_run:
        return False
    if state.last_run == 0:
        return True
    elapsed = now - state.last_run
    return elapsed >= interval


def run_scheduler_loop(
    source_fns: dict[str, SourceFn],
    intervals: dict[str, int] | None = None,
    once: bool = False,
) -> None:
    if intervals is None:
        intervals = DEFAULT_INTERVALS
    state = load_state()

    for source_name in source_fns:
        if source_name not in state.sources:
            state.sources[source_name] = SourceState()

    if once:
        _run_due_sources(source_fns, intervals, state)
        save_state(state)
        return

    log.info("Scheduler entering main loop")
    while True:
        ran_any = _run_due_sources(source_fns, intervals, state)
        save_state(state)
        if ran_any:
            now = time.time()
            soonest = min(
                (s.next_run for s in state.sources.values() if s.next_run > 0),
                default=now + 3600,
            )
            sleep_time = max(1.0, min(60.0, soonest - now))
        else:
            sleep_time = 60.0
        time.sleep(sleep_time)


def _run_due_sources(
    source_fns: dict[str, SourceFn],
    intervals: dict[str, int],
    state: SchedulerState,
) -> bool:
    now = time.time()
    ran_any = False
    for source_name, fn in source_fns.items():
        src_state = state.sources.get(source_name)
        if src_state is None:
            continue
        interval = intervals.get(source_name, 3600)
        if not check_interval(src_state, interval, now):
            continue

        log.info("Running source: %s", source_name)
        try:
            result = fn()
            src_state.consecutive_failures = 0
            src_state.last_run = now
            src_state.next_run = now + interval
            log.info("Source %s completed: %s", source_name, result)
            ran_any = True
        except Exception as e:
            src_state.consecutive_failures += 1
            backoff = calculate_backoff(src_state.consecutive_failures)
            src_state.next_run = now + backoff
            log.error("Source %s failed (%d): %s", source_name, src_state.consecutive_failures, e)
            ran_any = True
    return ran_any


def _stub_source(name: str) -> SourceFn:
    def _run() -> dict:
        log.info("Stub source %s would fetch jobs now", name)
        return {"source": name, "jobs_found": 0, "jobs_new": 0}
    return _run


if __name__ == "__main__":
    import sys
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    once = "--once" in sys.argv
    stubs = {name: _stub_source(name) for name in DEFAULT_INTERVALS}
    run_scheduler_loop(stubs, once=once)
