#!/bin/bash
# Avvia il server in background (se non e' gia' attivo) e apre il browser.
set -e
cd "$(dirname "$0")"

PORT=5050
PIDFILE=".server.pid"
URL="http://127.0.0.1:$PORT/"

is_running() {
  [ -f "$PIDFILE" ] && kill -0 "$(cat "$PIDFILE")" 2>/dev/null
}

if ! is_running; then
  if [ ! -d venv ]; then
    python3 -m venv venv
    ./venv/bin/pip install --quiet -r requirements.txt
  fi
  nohup ./venv/bin/python app.py > server.log 2>&1 &
  echo $! > "$PIDFILE"
fi

for _ in $(seq 1 30); do
  if curl -s -o /dev/null "$URL"; then
    break
  fi
  sleep 1
done

open "$URL"
