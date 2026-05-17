#!/usr/bin/env bash
set -e
cd "$(dirname "$0")/.."
export STOCKS_CONFIG="${STOCKS_CONFIG:-$(pwd)/config.yaml}"
stocks init-db 2>/dev/null || true
echo "Web: http://127.0.0.1:8000  （需先 cd web && npm run build）"
exec python3 -m uvicorn stocks.api.app:app --host 127.0.0.1 --port 8000
