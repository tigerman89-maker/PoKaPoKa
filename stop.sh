#!/bin/bash
# Ferma il server avviato da start.sh.
cd "$(dirname "$0")"
PIDFILE=".server.pid"

if [ -f "$PIDFILE" ] && kill -0 "$(cat "$PIDFILE")" 2>/dev/null; then
  kill "$(cat "$PIDFILE")"
fi
rm -f "$PIDFILE"
