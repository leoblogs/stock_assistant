#!/bin/bash

set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$PROJECT_ROOT"

uv sync --quiet

PYTHONPATH="$PROJECT_ROOT" uv run python mcp_servers/mcp_test_tool.py "$@"
