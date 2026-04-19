#!/usr/bin/env bash
#
# 运行后端 API 测试脚本
#

# 获取脚本所在目录（项目根目录）
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$SCRIPT_DIR"

cd "$PROJECT_ROOT"

echo "========================================"
echo "运行后端 API 测试"
echo "========================================"
echo ""

uv run python backend/test_backend_api.py
