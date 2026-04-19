#!/bin/bash

set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$PROJECT_ROOT"

lsof -ti:8000 | xargs -r kill -9 2>/dev/null || true
lsof -ti:3000 | xargs -r kill -9 2>/dev/null || true

echo "Starting Stock Agent..."

echo "Syncing Python dependencies..."
uv sync

export PYTHONPATH="$PROJECT_ROOT${PYTHONPATH:+:$PYTHONPATH}"

echo "Starting Backend on http://localhost:8000..."
uv run python -m backend.main &
BACKEND_PID=$!

echo "Starting Frontend on http://localhost:3000..."
cd frontend
npm install
npm run dev &
FRONTEND_PID=$!

echo "Stock Agent is running!"
echo "Access the web interface at http://localhost:3000"
echo "Press Ctrl+C to stop."

trap "kill $BACKEND_PID $FRONTEND_PID; exit" INT TERM
wait
