#!/bin/bash
# SCOOPAGEDDON R3 sanitized adapter from Fedora /x/nuxel-pwnage-runs/.../run-one.sh.
# REVIEW_REQUIRED: this invokes an autonomous coding agent against a live checkout.
set -u
: "${RUN:?set RUN to the pwnage run directory}"
: "${NUXEL_REPO:?set NUXEL_REPO to the Nuxel checkout}"
m="$1"
file="$RUN/worker-$m-input.md"
cd "$NUXEL_REPO" || exit 99
export GGUF_BASE_URL="${GGUF_BASE_URL:-http://127.0.0.1:8888}"
export CODESEEQ_TEMPERATURE="${CODESEEQ_TEMPERATURE:-0.6}"
export CODESEEQ_ALLOW_UPSTREAM_CODEX_SERVICES="${CODESEEQ_ALLOW_UPSTREAM_CODEX_SERVICES:-true}"
export CODESEEQ_RUNTIME_MODE="${CODESEEQ_RUNTIME_MODE:-host}"
export CODESEEQ_THINKING="${CODESEEQ_THINKING:-true}"
export CODESEEQ_GGUF_ENABLE_THINKING="${CODESEEQ_GGUF_ENABLE_THINKING:-true}"
export CODESEEQ_REASONING_EFFORT="${CODESEEQ_REASONING_EFFORT:-max}"
exec "${CODESEEQ_BIN:-codeseeq}" run -m gguf@auto -R max --thinking -y "$(cat "$file")"
