#!/usr/bin/env bash
# 一键复用入口: bash reuse.sh <env|build|pypi|zenodo|git|selftest>
set -e
cd "$(dirname "$0")"
python3 sfw_reuse.py "${1:-env}"
