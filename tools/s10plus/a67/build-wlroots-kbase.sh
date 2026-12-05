#!/usr/bin/env bash
# Compatibility entry point: all rebuilds use the pinned cumulative patch.
set -euo pipefail
exec "$(cd "$(dirname "$0")" && pwd)/build-wlroots-kbase-linear.sh" "$@"
