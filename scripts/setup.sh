#!/usr/bin/env bash
# Creates only the application venv; never provisions or changes Greenplum.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PYTHON="${PYTHON:-python3}"
"$PYTHON" -c 'import sys; assert (3,11) <= sys.version_info[:2] <= (3,13), "Use Python 3.11–3.13; bundled offline wheels require 3.11"'
"$PYTHON" -m venv "$ROOT/.venv"
if [ "${1:-}" = "--offline" ]; then
  "$ROOT/.venv/bin/python" -m pip install --no-index --find-links "$ROOT/offline/wheels" -r "$ROOT/requirements.txt"
elif [ "${1:-}" = "--online" ]; then
  "$ROOT/.venv/bin/python" -m pip install -r "$ROOT/requirements.txt"
else
  printf '%s\n' 'Choose --offline (staged wheels) or --online (approved internet access).'
  exit 2
fi
printf '%s\n' 'Application dependencies installed. Read docs/02_INSTALLATION.md before starting.'
