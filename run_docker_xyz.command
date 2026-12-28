#!/usr/bin/env bash
set -euo pipefail

# One-click Docker runner + XYZ Bank clean-slate seeder & export bundle (./xyzbank_data/).
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "${ROOT_DIR}"

echo "============================================================"
echo " PRAMAAN — DOCKER MODE (XYZ Bank)"
echo "============================================================"

if ! docker info >/dev/null 2>&1; then
  echo "[ERROR] Docker Desktop is not running. Start Docker Desktop or use ./run_local_xyz.command instead."
  exit 1
fi

echo "==> Starting local AI model server (LM Studio) if installed..."
LMS_BIN="${HOME}/.lmstudio/bin/lms"
if [ -x "${LMS_BIN}" ]; then
  "${LMS_BIN}" server start --port 1234 >/dev/null 2>&1 || true
  CHAT_MODEL="$("${LMS_BIN}" ls --json 2>/dev/null | python3 -c '
import json, sys
try:
    items = json.load(sys.stdin)
    chats = [m for m in items if m.get("type") == "llm" and not any(k in str(m.get("modelKey","")).lower() for k in ("embed","nomic-embed","bge-","minilm"))]
    chats.sort(key=lambda m: int(m.get("sizeBytes") or 0), reverse=True)
    print(chats[0].get("modelKey","") if chats else "")
except Exception:
    print("")
' || echo "")"
  if [ -n "${CHAT_MODEL}" ]; then
    echo "    [GREEN] Loading local chat model: ${CHAT_MODEL}"
    "${LMS_BIN}" load "${CHAT_MODEL}" -y >/dev/null 2>&1 || true
  else
    echo "    [RED] LM Studio is installed, but NO chat LLM is downloaded yet (only embedding models found)."
    echo "          To enable local LLM phrasing: ${LMS_BIN} get qwen2.5-7b-instruct"
  fi
else
  echo "    [RED] LM Studio CLI not found. AI Assistant will run in strict Live DB + RBI RAG mode."
fi

echo "==> Starting PostgreSQL, Mailpit (dev SMTP), migrator, backend, and frontend containers..."
docker compose --profile dev -f docker-compose.yml -f docker-compose.dev-smtp.yml up --build -d

echo "==> Waiting for backend /readyz..."
for _ in $(seq 1 30); do
  if curl -fsS http://127.0.0.1:8000/readyz >/dev/null 2>&1; then
    break
  fi
  sleep 1
done
curl -fsS http://127.0.0.1:8000/readyz && echo ""

echo "==> Seeding XYZ Bank & generating ./xyzbank_data/..."
RESET_AUDIT_LOGS="${RESET_AUDIT_LOGS:-true}" bash "${ROOT_DIR}/ops/seed_xyz_bank.sh"

echo "============================================================"
echo " READY (Docker Mode)"
echo "  Frontend:      http://localhost:3000"
echo "  Backend API:   http://localhost:8000/readyz"
echo "  Mailpit Inbox: http://localhost:8025   (view all OTPs & Magic Links)"
echo "  XYZ Bank Data: ${ROOT_DIR}/xyzbank_data/"
echo "  Logins Guide:  ${ROOT_DIR}/xyzbank_data/XYZ_BANK_LOGINS_AND_GUIDE.md"
echo "============================================================"
