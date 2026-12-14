#!/usr/bin/env bash
# On a connected staging machine. Default target: RHEL9-compatible Linux x86_64 CPython 3.11.
# Do not run pip here against private indexes that embed credentials in their URLs.
set -euo pipefail
if [ "${ELTA_CONNECTED_STAGING:-}" != "yes" ]; then
  printf '%s\n' 'Connected staging only. Not an installation step inside ELTA.'
  exit 2
fi
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
python3 -m pip download --only-binary=:all: \
  --platform manylinux_2_28_x86_64 --platform manylinux2014_x86_64 \
  --implementation cp --python-version 311 --abi cp311 \
  --dest "$ROOT/offline/wheels" \
  -r "$ROOT/requirements.txt" -r "$ROOT/requirements-data.txt"
printf '%s\n' 'Review licenses/security approvals and validate installation on the actual target.'
