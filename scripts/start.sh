#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
: "${ELTA_GP_DSN:?Source protected customer environment first}"
export ELTA_SOURCE_MODE="${ELTA_SOURCE_MODE:-local}"
if [ "$ELTA_SOURCE_MODE" = "s3" ]; then
  : "${ELTA_S3_BUCKET:?Set the optional S3-compatible bucket}"
fi
exec "$ROOT/.venv/bin/python" "$ROOT/app/elta_control_api.py"
