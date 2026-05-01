#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

if [[ -f .env ]]; then
  set -a
  source .env
  set +a
fi

if [[ -z "${SIXSEVEN_WEBHOOK_URL:-}" ]]; then
  echo "SIXSEVEN_WEBHOOK_URL is not set. Copy .env.example to .env and fill it in." >&2
  exit 1
fi

exec .venv/bin/python sixseven.py
