#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

if [[ -x "backend/.venv/Scripts/python.exe" ]]; then
  PY="backend/.venv/Scripts/python.exe"
elif [[ -x "backend/.venv/bin/python" ]]; then
  PY="backend/.venv/bin/python"
else
  PY="python"
fi

"$PY" scripts/verify.py
