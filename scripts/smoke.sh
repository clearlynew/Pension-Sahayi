#!/usr/bin/env bash
# The browser smoke test (scripts/smoke.py) against a running server, in the official Playwright container. Needs only Docker.
#   scripts/smoke.sh                        # the server at http://localhost:8000
#   scripts/smoke.sh http://localhost:8010
set -euo pipefail
cd "$(dirname "$0")/.."
docker run --rm --network host --ipc=host -v "$PWD":/app:ro -w /app -e HOME=/tmp mcr.microsoft.com/playwright/python:v1.65.3-noble \
  sh -c 'pip install -q --root-user-action=ignore playwright==1.65.3 && python scripts/smoke.py --url "$0"' "${1:-http://localhost:8000}"
