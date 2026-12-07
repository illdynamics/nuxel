#!/usr/bin/env bash
# Development-only, owner-present acoustic test. Only dials 1200.
set -euo pipefail
exec python3 "$(dirname "$0")/acceptance_controller.py" "$@"
