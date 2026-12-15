#!/bin/bash
# Keep the existing entry point. The supervisor uses Python's monotonic clock
# and a separate process group; no hardware action is performed on import.
set -eu
exec python3 "$(dirname -- "$0")/nuxel_bbd_trial_watchdog.py" "$@"
