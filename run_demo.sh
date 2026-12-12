#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
PORT="${1:-8000}"
python3 -m http.server "$PORT" --bind 127.0.0.1 --directory "$ROOT/demo" &
SERVER_PID=$!
trap 'kill "$SERVER_PID" 2>/dev/null || true' EXIT INT TERM
sleep 1
open "http://127.0.0.1:$PORT"
wait "$SERVER_PID"
