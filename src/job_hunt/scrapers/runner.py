"""Run every scraper, stage the results, and promote them into ``jobs``.

One failing source never stops the others.
"""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable
from dataclasses import dataclass, field

from job_hunt.clock import utcnow
from job_hunt.pipeline.run import PipelineStats, run_pipeline
from job_hunt.scrapers.base import Scraper, write_to_staging
from job_hunt.scrapers.careers_pages import CareersPagesScraper
from job_hunt.scrapers.gmail_inbox import GmailInboxScraper
from job_hunt.scrapers.hn_hiring import HNHiringScraper
from job_hunt.scrapers.wellfound import WellfoundScraper
from job_hunt.scrapers.x_search import XSearchScraper

log = logging.getLogger(__name__)

SCRAPERS: dict[str, Callable[[], Scraper]] = {
    "hn": HNHiringScraper,
    "careers": CareersPagesScraper,
    "wellfound": WellfoundScraper,
    "x": XSearchScraper,
    "gmail": GmailInboxScraper,
}


@dataclass
class ScrapeReport:
    scraped: dict[str, int] = field(default_factory=dict)
    failed: dict[str, str] = field(default_factory=dict)
    pipeline: PipelineStats = field(default_factory=PipelineStats)

    @property
    def ok(self) -> bool:
        """False only when no source worked at all."""
        return bool(self.scraped)


def run_all(sources: list[str] | None = None) -> ScrapeReport:
    report = ScrapeReport()
    started = utcnow()
    for name in sources or list(SCRAPERS):
        try:
            rows = SCRAPERS[name]().run()
            staged = write_to_staging(rows, scraped_at=started)
        except Exception as exc:  # a source may fail in any way; keep going
            log.exception("Scraper %s failed", name)
            report.failed[name] = f"{type(exc).__name__}: {exc}"
            continue
        report.scraped[name] = len(rows)
        log.info("Scraper %s: found=%d staged=%d", name, len(rows), staged)
    report.pipeline = run_pipeline()
    log.info("Pipeline: new=%d duplicates=%d", report.pipeline.promoted, report.pipeline.duplicates)
    return report


def run_forever(every_hours: float, stop: threading.Event) -> None:
    """Scrape now and then on a fixed interval until ``stop`` is set."""
    while not stop.is_set():
        try:
            run_all()
        except Exception:
            log.exception("Scrape run failed; trying again at the next interval")
        stop.wait(every_hours * 3600)
