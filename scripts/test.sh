#!/usr/bin/env bash
# Run the same checks as CI (ruff, then pytest with the 85% coverage floor) in a Python 3.12 container. Needs only Docker.
#   scripts/test.sh                            # everything
#   scripts/test.sh tests/test_consent.py      # some tests only (no coverage floor)
set -euo pipefail
cd "$(dirname "$0")/.."
COV="--cov=backend --cov-fail-under=85"
[ $# -gt 0 ] && COV=""
docker run --rm -v "$PWD":/app:ro -w /app -e HOME=/tmp -e PYTHONDONTWRITEBYTECODE=1 -e COVERAGE_FILE=/tmp/.coverage -e COV="$COV" \
  python:3.12-slim sh -c 'pip install -q --root-user-action=ignore --disable-pip-version-check -r requirements-dev.txt \
  && ruff check --no-cache backend tests \
  && python -m pytest -q -p no:cacheprovider $COV "$@"' sh "$@"
