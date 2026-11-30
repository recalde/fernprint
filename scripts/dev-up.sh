#!/usr/bin/env bash
# FernPrint devlab-01 workflow — prototype host only.
set -euo pipefail

REPO="${FERNPRINT_REPO:-/home/recalde/workspaces/fernprint}"
PORT="${FERNPRINT_PORT:-8050}"

echo "FernPrint prototype targets devlab-01 only:"
echo "  DNS:  devlab-01.1fern.com"
echo "  LAN:  10.1.1.227"
echo "  Repo: $REPO"
echo
echo "From another machine (e.g. 1-fern-game):"
echo "  ssh devlab"
echo "  cd $REPO"
echo
echo "Local native stack:"
echo "  cd $REPO && uv sync"
echo "  (cd apps/web && npm install && npm run build)"
echo "  uv run --package fernprint-api uvicorn fernprint_api.main:app --host 0.0.0.0 --port 8000"
echo
echo "Docker Compose on devlab (port ${PORT}):"
echo "  cd $REPO && docker compose up --build -d"
echo "  curl -fsS http://127.0.0.1:${PORT}/api/v1/health"
echo
echo "Do NOT deploy to apps-01 or add print.1fern.com ingress until devlab validation is complete."

cd "$REPO"
if command -v docker >/dev/null && docker compose version >/dev/null 2>&1; then
  docker compose up --build -d
  sleep 3
  curl -fsS "http://127.0.0.1:${PORT}/api/v1/health" && echo " — OK"
else
  echo "Docker Compose not available; run native commands above."
fi