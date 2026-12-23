# API, scraper and command line.
FROM python:3.13-slim-bookworm

WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_NO_DEV=1

RUN pip install --no-cache-dir "uv>=0.9,<1"
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-install-project

# An editable install: the app reads its word lists from ./config.
COPY config config
COPY scripts scripts
COPY src src
RUN uv sync --frozen \
    && useradd --uid 1000 --no-create-home jobos \
    && install -d -o jobos /data

USER jobos
ENV PATH=/app/.venv/bin:$PATH PYTHONUNBUFFERED=1 JOB_HUNT_DATA_DIR=/data JOBOS_LOG_FORMAT=json
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s --start-period=20s \
    CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://localhost:8000/readyz', timeout=4)"]
# One process: SQLite and the login throttle both expect it.
CMD ["uvicorn", "job_hunt.api.app:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
