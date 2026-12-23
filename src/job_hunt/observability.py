"""Logging setup and per-request ids."""

from __future__ import annotations

import json
import logging
import re
import time
import uuid
from collections.abc import Awaitable, Callable
from contextvars import ContextVar
from datetime import UTC, datetime

from fastapi import Request, Response

from job_hunt.settings import log_format

request_id_var: ContextVar[str] = ContextVar("request_id", default="-")
_SAFE_ID = re.compile(r"[A-Za-z0-9._-]{1,64}")

access_log = logging.getLogger("job_hunt.access")


class _RequestIdFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = request_id_var.get()
        return True


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        entry = {
            "ts": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "request_id": getattr(record, "request_id", "-"),
            "message": record.getMessage(),
        }
        if record.exc_info:
            entry["exception"] = self.formatException(record.exc_info)
        return json.dumps(entry, ensure_ascii=False)


def configure_logging(level: int = logging.INFO) -> None:
    """Attach one handler to the ``job_hunt`` logger. Safe to call repeatedly."""
    logger = logging.getLogger("job_hunt")
    logger.setLevel(level)
    if any(getattr(h, "_jobos", False) for h in logger.handlers):
        return
    handler = logging.StreamHandler()
    handler._jobos = True  # type: ignore[attr-defined]
    handler.addFilter(_RequestIdFilter())
    if log_format() == "json":
        handler.setFormatter(JsonFormatter())
    else:
        handler.setFormatter(
            logging.Formatter("%(asctime)s %(levelname)s [%(request_id)s] %(name)s: %(message)s")
        )
    logger.addHandler(handler)


async def request_context(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    """Tag the request with an id, log it once, and return the id to the client."""
    incoming = request.headers.get("x-request-id", "")
    request_id = incoming if _SAFE_ID.fullmatch(incoming) else uuid.uuid4().hex[:12]
    token = request_id_var.set(request_id)
    request.state.request_id = request_id
    start = time.perf_counter()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        response.headers["X-Request-ID"] = request_id
        return response
    finally:
        # The path only: query strings can hold search terms or addresses.
        access_log.info(
            "%s %s -> %s in %.0fms",
            request.method,
            request.url.path,
            status,
            (time.perf_counter() - start) * 1000,
        )
        request_id_var.reset(token)
