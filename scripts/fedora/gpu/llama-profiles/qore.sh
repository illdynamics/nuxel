#!/bin/bash
# SCOOPAGEDDON R3 sanitized adapter from Fedora ~/bin/ai-qore.
# No model weights are included. Override NUXEL_MODEL_DIR, NUXEL_LLAMA_HOST
# and LLAMA_SERVER as needed. Do not expose the unauthenticated server publicly.
"${LLAMA_SERVER:-/usr/local/bin/llama-server}" \
  -m "${NUXEL_MODEL_DIR:-/models}/bugtraceai-core-fast.gguf" \
  --alias apex \
  -lv 3 \
  -ngl all \
  -fit off \
  -np 1 \
  -fa 0 \
  -c 8192 \
  -n 2048 \
  --top-p 0.9 \
  --temp 0.1 \
  --repeat-penalty 1.1 \
  --keep -1 \
  --jinja \
  --kv-offload \
  --load-mode auto \
  --reasoning on \
  --reasoning-format auto \
  --reasoning-effort high \
  --reasoning-budget 2048 \
  --tools all \
  --agent \
  --host 127.0.0.1 \
  --port 8888 \
  --cors-origins "127.0.0.1,localhost"
