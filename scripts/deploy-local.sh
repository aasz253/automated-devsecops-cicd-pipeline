#!/usr/bin/env bash
# Local staging deployment. Runs ONLY on the developer laptop, after CI's
# security gate passed and the image was published to GHCR.
# Usage: IMAGE_TAG=<commit-sha> ./scripts/deploy-local.sh
set -euo pipefail

IMAGE_TAG="${IMAGE_TAG:?IMAGE_TAG required (use the commit SHA published by CI)}"
COMPOSE="docker compose -f docker/docker-compose.yml"

command -v docker >/dev/null || { echo "ERROR: docker not installed (docs/03)." >&2; exit 1; }

echo "==> Pulling gated image ghcr.io/<owner>/<repo>:${IMAGE_TAG}"
# APP_IMAGE is composed of registry+repo; override per environment, e.g.
# APP_IMAGE=ghcr.io/aasz253/automated-devsecops-pipeline ./scripts/deploy-local.sh
APP_IMAGE="${APP_IMAGE:-ghcr.io/aasz253/automated-devsecops-pipeline}"

if [[ -n "${APP_IMAGE}" ]]; then
  IMAGE_TAG="${IMAGE_TAG}" APP_IMAGE="${APP_IMAGE}" ${COMPOSE} pull app
fi

echo "==> Starting staging container"
IMAGE_TAG="${IMAGE_TAG}" APP_IMAGE="${APP_IMAGE}" ${COMPOSE} up -d

echo "==> Waiting for health check (max ~60s)"
for _ in $(seq 1 30); do
  if curl -fsS "http://127.0.0.1:${APP_PORT:-8000}/health" >/dev/null 2>&1; then
    echo "HEALTH OK: staging is up at http://127.0.0.1:${APP_PORT:-8000}/"
    exit 0
  fi
  sleep 2
done

echo "ERROR: health check failed. Logs:" >&2
${COMPOSE} logs --tail=100 >&2 || true
echo "Rollback: ./scripts/rollback-local.sh <previous-sha>" >&2
exit 1
