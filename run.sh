#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
PYTHON_BIN="${PYTHON:-python3}"
if ! "$PYTHON_BIN" -c 'import sys; raise SystemExit(not ((3,10) <= sys.version_info[:2] <= (3,12)))'; then
    echo "Python 3.10–3.12 required. Set PYTHON=python3.12."
    exit 1
fi
if [[ ! -x .venv/bin/python ]]; then
    "$PYTHON_BIN" -m venv .venv || { echo "Ubuntu: sudo apt install python3.12-venv"; exit 1; }
fi
if [[ ! -f .venv/.requirements-installed || requirements.txt -nt .venv/.requirements-installed ]]; then
    .venv/bin/python -m pip install -r requirements.txt
    touch .venv/.requirements-installed
fi
exec .venv/bin/python Hand_Gesture.py "$@"
