"""Project settings — paths, env loading. No business logic."""

import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parents[2]


@lru_cache(maxsize=1)
def get_data_dir() -> Path:
    override = os.getenv("JOB_HUNT_DATA_DIR")
    if override:
        return Path(override)
    return PROJECT_ROOT / "data"


def get_db_path() -> Path:
    return get_data_dir() / "jobs.db"


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name, "").strip().lower()
    if not raw:
        return default
    return raw in {"1", "true", "yes", "on"}


def auth_disabled() -> bool:
    """Explicit opt-out of login. Only for local development and tests."""
    return _env_bool("JOBOS_AUTH_DISABLED")


def cookie_secure() -> bool:
    """Send the session cookie over HTTPS only. Turn on for any real deployment."""
    return _env_bool("JOBOS_COOKIE_SECURE")


def cors_origins() -> list[str]:
    raw = os.getenv("JOBOS_CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000")
    return [o.strip() for o in raw.split(",") if o.strip()]


def sender_name() -> str:
    """Name used to sign generated emails."""
    return os.getenv("JOBOS_SENDER_NAME", "").strip() or "Saksham"


def log_format() -> str:
    return os.getenv("JOBOS_LOG_FORMAT", "text").strip().lower()
