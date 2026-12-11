#!/usr/bin/env bash
# Roll back local staging to a previously published, gate-passed image.
# Usage: ./scripts/rollback-local.sh <previous-commit-sha>
set -euo pipefail

PREV_TAG="${1:?usage: rollback-local.sh <previous-commit-sha>}"
COMPOSE="docker compose -f docker/docker-compose.yml"
APP_IMAGE="${APP_IMAGE:-ghcr.io/aasz253/automated-devsecops-pipeline}"

command -v docker >/dev/null || { echo "ERROR: docker not installed (docs/03)." >&2; exit 1; }

echo "==> Rolling back staging to ${APP_IMAGE}:${PREV_TAG}"
IMAGE_TAG="${PREV_TAG}" APP_IMAGE="${APP_IMAGE}" ${COMPOSE} pull app
IMAGE_TAG="${PREV_TAG}" APP_IMAGE="${APP_IMAGE}" ${COMPOSE} up -d

for _ in $(seq 1 30); do
  if curl -fsS "http://127.0.0.1:${APP_PORT:-8000}/health" >/dev/null 2>&1; then
    echo "ROLLBACK OK: staging healthy on ${PREV_TAG}"
    exit 0
  fi
  sleep 2
done
echo "ERROR: rollback deployment failed health check; inspect logs:" >&2
${COMPOSE} logs --tail=100 >&2 || true
exit 1
