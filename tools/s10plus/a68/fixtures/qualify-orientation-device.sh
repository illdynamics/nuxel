#!/bin/sh
# PERF18W ACTION-06: runs ENTIRELY on the device (immune to ssh flakiness).
# Repeated portrait<->landscape scope transitions with a real Stremio toplevel.
# Results are written to /tmp/qual-orientation-results.txt on the device.
#
# Usage (from host): sh qualify-orientation-device.sh [ssh-target] [transitions]
set -eu
HOST="${1:-nuxel-s10}"
N="${2:-100}"
scp -q "$(dirname "$0")/qualify-orientation-loop.sh" "$HOST:/tmp/qualify-orientation-loop.sh" 2>/dev/null || \
  scp -q "$(cd "$(dirname "$0")" && pwd)/qualify-orientation-loop.sh" "$HOST:/tmp/qualify-orientation-loop.sh"
OUT=$(ssh "$HOST" "N=$N nohup sh /tmp/qualify-orientation-loop.sh >/tmp/qual-orientation-results.txt 2>&1 & echo started \$!")
echo "$OUT"
echo "Results will be written to $HOST:/tmp/qual-orientation-results.txt"
