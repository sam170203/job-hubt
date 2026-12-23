"""Turn unexpected failures into JSON the website can show."""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

log = logging.getLogger(__name__)


def _body(request: Request, detail: str) -> dict[str, str]:
    return {"detail": detail, "requestId": getattr(request.state, "request_id", "-")}


async def _integrity_error(request: Request, exc: Exception) -> JSONResponse:
    log.warning("Integrity error: %s", exc)
    return JSONResponse(_body(request, "That conflicts with existing data."), status_code=409)


async def _unexpected(request: Request, exc: Exception) -> JSONResponse:
    request_id = getattr(request.state, "request_id", "-")
    log.error("Unhandled error [%s] on %s", request_id, request.url.path, exc_info=exc)
    return JSONResponse(
        _body(request, "Something went wrong on the server."),
        status_code=500,
        headers={"X-Request-ID": request_id},
    )


def install(app: FastAPI) -> None:
    app.add_exception_handler(IntegrityError, _integrity_error)
    app.add_exception_handler(Exception, _unexpected)
