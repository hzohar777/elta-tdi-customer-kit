#!/bin/bash
# Opens the ELTA TDI deck with no internet connection required.
#
# Preferred path: serve the folder on localhost, because Safari (and some
# locked-down Chrome policies) refuse to load local iframes over file://.
# Fallback: open index.html directly, which works fine in Chrome.

cd "$(dirname "$0")" || exit 1

PORT=8752
while lsof -nP -iTCP:$PORT -sTCP:LISTEN >/dev/null 2>&1; do
  PORT=$((PORT + 1))
done

if command -v python3 >/dev/null 2>&1; then
  echo "Serving the deck at http://localhost:$PORT/index.html"
  echo "Close this Terminal window when you are done presenting."
  python3 -m http.server "$PORT" --bind 127.0.0.1 >/dev/null 2>&1 &
  SERVER_PID=$!
  sleep 1
  open "http://localhost:$PORT/index.html"
  trap 'kill $SERVER_PID 2>/dev/null' EXIT
  wait $SERVER_PID
else
  echo "python3 not found - opening the file directly (use Chrome for this mode)."
  open index.html
fi
