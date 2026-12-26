#!/usr/bin/env bash
set -e

cd "$(dirname "$0")"

echo "=== SENTINEL RBIA — Starting Production Stack ==="

if [ ! -f .env ]; then
  cp .env.example .env
  echo "[OK] Created .env from .env.example"
fi

# Start OrbStack on macOS if installed and Docker socket is not ready
if ! docker info >/dev/null 2>&1; then
  if [ -d "/Applications/OrbStack.app" ]; then
    echo "[INFO] Starting OrbStack..."
    open -a OrbStack
  elif [ -d "/Applications/Docker.app" ]; then
    echo "[INFO] Starting Docker Desktop..."
    open -a Docker
  fi
  for i in $(seq 1 20); do
    docker info >/dev/null 2>&1 && break
    sleep 2
  done
fi

if ! docker info >/dev/null 2>&1; then
  echo "[ERROR] Docker is not running. Please start OrbStack or Docker Desktop and re-run."
  exit 1
fi

docker compose up --build -d

echo "[INFO] Waiting for backend health check..."
for i in $(seq 1 20); do
  curl -sf http://localhost:8000/health >/dev/null 2>&1 && break
  sleep 2
done

echo ""
echo "SENTINEL RBIA is live:"
echo "  App:     http://localhost:3000"
echo "  API:     http://localhost:8000/docs"
echo "  Mailpit: http://localhost:8025"
echo ""

if command -v open >/dev/null 2>&1; then
  open http://localhost:3000
fi
