from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from job_hunt.settings import get_data_dir


def load_tracked_companies() -> list[dict[str, Any]]:
    path = _get_companies_path()
    if path.exists():
        try:
            data = json.loads(path.read_text())
            if isinstance(data, list):
                return data
        except (json.JSONDecodeError, ValueError):
            pass
    return _create_default_companies(path)


def _get_companies_path() -> Path:
    return get_data_dir() / "tracked_companies.json"


def _create_default_companies(path: Path) -> list[dict[str, Any]]:
    defaults = [
        {"name": "Stripe", "greenhouse_token": "stripe"},
        {"name": "Vercel", "greenhouse_token": "vercel"},
        {"name": "Linear", "greenhouse_token": "linear"},
        {"name": "Figma", "greenhouse_token": "figma", "lever_slug": "figma"},
        {"name": "Supabase", "greenhouse_token": "supabase", "lever_slug": "supabase"},
        {"name": "Modal", "greenhouse_token": "modal"},
        {"name": "Perplexity", "greenhouse_token": "perplexity", "lever_slug": "perplexity"},
        {"name": "Scale", "greenhouse_token": "scale", "lever_slug": "scale"},
        {"name": "Neon", "greenhouse_token": "neon", "lever_slug": "neon"},
        {"name": "Render", "greenhouse_token": "render", "lever_slug": "render"},
        {"name": "Fly", "greenhouse_token": "fly", "lever_slug": "fly"},
        {"name": "Groq", "greenhouse_token": "groq", "lever_slug": "groq"},
        {"name": "Warp", "greenhouse_token": "warp", "lever_slug": "warp"},
        {"name": "Anthropic", "greenhouse_token": "anthropic"},
        {"name": "OpenAI", "greenhouse_token": "openai"},
        {"name": "Ramp", "greenhouse_token": "ramp", "lever_slug": "ramp"},
        {"name": "Mercury", "greenhouse_token": "mercury", "lever_slug": "mercury"},
        {"name": "Notion", "greenhouse_token": "notion", "lever_slug": "notion"},
        {"name": "Cloudflare", "greenhouse_token": "cloudflare"},
        {"name": "Cursor", "greenhouse_token": "cursor", "lever_slug": "cursor"},
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(defaults, indent=2))
    return defaults


def get_env(key: str, default: str | None = None) -> str | None:
    return os.getenv(key, default)


def has_wellfound_key() -> bool:
    return bool(os.getenv("WELLFOUND_API_KEY"))
