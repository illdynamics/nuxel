#!/usr/bin/env bash
# Development-only, owner-present acoustic test. GUI observer only. Never dials.
set -euo pipefail
exec python3 "$(dirname "$0")/acceptance_controller.py" "$@"
