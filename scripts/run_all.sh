#!/usr/bin/env bash
# ============================================
# 一键运行（macOS / Linux / Git Bash）
# 用法：bash scripts/run_all.sh [-m smoke]
# ============================================
set -euo pipefail
cd "$(dirname "$0")/.."

if [ ! -d ".venv" ]; then
  echo "[1/5] 创建虚拟环境..."
  python -m venv .venv
else
  echo "[1/5] 虚拟环境已存在，跳过"
fi

# Windows Git Bash 与 Unix 的路径不同
if [ -f ".venv/Scripts/python.exe" ]; then
  PY=".venv/Scripts/python.exe"
else
  PY=".venv/bin/python"
fi

echo "[2/5] 安装依赖..."
"$PY" -m pip install -q -r requirements.txt

echo "[3/5] 检查浏览器内核..."
"$PY" -m playwright install chromium

echo "[4/5] 运行测试..."
"$PY" -m pytest "$@"

echo "[5/5] 生成 Allure 报告..."
allure generate reports/allure-results -o reports/allure-report --clean

echo
echo "完成。报告路径：reports/allure-report/index.html"
