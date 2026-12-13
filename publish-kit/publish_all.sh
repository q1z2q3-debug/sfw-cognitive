#!/usr/bin/env bash
# 一键发布：PyPI + Zenodo
# 凭据来源二选一：
#   a) 直接 export TWINE_USERNAME / TWINE_PASSWORD / ZENODO_TOKEN
#   b) 把加密凭据目录放到 ./secrets 或设 SFW_CREDS_DIR（含 credentials.enc + master.key）
# 用法: bash publish_all.sh
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
cd "$HERE"
echo "=== 1/2 PyPI ==="
python3 run_with_creds.py python3 publish_pypi.py
echo "=== 2/2 Zenodo ==="
python3 run_with_creds.py python3 publish_zenodo.py
echo "✅ 发布流程结束"
