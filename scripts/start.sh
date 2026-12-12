#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
: "${ELTA_GP_DSN:?Source protected customer environment first}"
: "${ELTA_S3_BUCKET:?Set customer bucket}"
exec "$ROOT/.venv/bin/python" "$ROOT/app/elta_control_api.py"
