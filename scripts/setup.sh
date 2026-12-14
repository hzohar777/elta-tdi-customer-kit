#!/usr/bin/env bash
# OFFLINE ONLY. Creates only the application venv; no OS or DB changes.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PYTHON="${PYTHON:-python3}"
if [ "${1:---offline}" != "--offline" ]; then
  printf '%s\n' 'Only --offline is supported. No external package index is used.'
  exit 2
fi
export PIP_NO_INDEX=1 PIP_DISABLE_PIP_VERSION_CHECK=1 PIP_CONFIG_FILE=/dev/null
"$PYTHON" -c 'import sys; assert (3,11) <= sys.version_info[:2] <= (3,13), "Use Python 3.11–3.13; bundled offline wheels require 3.11"'
# Resolve against local wheels before creating/modifying the application venv.
"$PYTHON" -m pip --isolated --disable-pip-version-check install \
  --dry-run --ignore-installed --no-index --only-binary=:all: \
  --find-links "$ROOT/offline/wheels" --target "$ROOT/.venv" -r "$ROOT/requirements.txt"
"$PYTHON" -m venv "$ROOT/.venv"
"$ROOT/.venv/bin/python" -m pip --isolated --disable-pip-version-check install \
  --no-index --only-binary=:all: --find-links "$ROOT/offline/wheels" -r "$ROOT/requirements.txt"
printf '%s\n' 'Application dependencies installed. Read docs/02_INSTALLATION.md before starting.'
