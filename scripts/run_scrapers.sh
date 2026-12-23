#!/usr/bin/env bash
# Daily scraper run, for cron. One failing source does not stop the others.
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."
UV="$(command -v uv || echo /opt/homebrew/bin/uv)"
exec "$UV" run jobos scrape
