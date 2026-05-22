#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

VENV="${VENV:-.venv}"
PY="${PY:-python3}"
STAMP="$VENV/.requirements.stamp"

if [ ! -d "$VENV" ]; then
    echo "Creating virtualenv at $VENV ..."
    "$PY" -m venv "$VENV"
fi

. "$VENV/bin/activate"

export QT_LOGGING_RULES="${QT_LOGGING_RULES:-*=false}"

if [ ! -f "$STAMP" ] || [ requirements.txt -nt "$STAMP" ]; then
    echo "Installing requirements ..."
    pip install --upgrade pip >/dev/null
    pip install -r requirements.txt
    touch "$STAMP"
fi

exec python recorder.py "$@"
