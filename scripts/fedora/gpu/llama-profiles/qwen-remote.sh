#!/bin/bash
# SCOOPAGEDDON R3 sanitized adapter from Fedora ~/bin/ai-qwen-remote.
# No model weights are included. Override NUXEL_MODEL_DIR, NUXEL_LLAMA_HOST
# and LLAMA_SERVER as needed. Do not expose the unauthenticated server publicly.
"${LLAMA_SERVER:-/usr/local/bin/llama-server}" \
  -m "${NUXEL_MODEL_DIR:-/models}/Qwen3.8-4B-Q4_K_M.gguf" \
  --alias qwen \
  -lv 3 \
  -ngl all \
  -fit off \
  -np 1 \
  -fa 1 \
  -c 65536 \
  -n 8192 \
  --top-p 0.9 \
  --temp 0.1 \
  --repeat-penalty 1.1 \
  --keep -1 \
  --kv-offload \
  --load-mode mmap \
  --tools all \
  --agent \
  --host "${NUXEL_LLAMA_HOST:-127.0.0.1}" \
  --port 8888 \
  --cors-origins "*" \
  --reasoning auto \
  --reasoning-format auto \
  --reasoning-preserve \
  --rope-scaling yarn \
  --yarn-orig-ctx 32768 \
  --rope-scale 4 \
  --jinja
