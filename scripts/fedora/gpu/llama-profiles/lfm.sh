#!/bin/bash
# SCOOPAGEDDON R3 sanitized adapter from Fedora ~/bin/ai-lfm.
# No model weights are included. Override NUXEL_MODEL_DIR, NUXEL_LLAMA_HOST
# and LLAMA_SERVER as needed. Do not expose the unauthenticated server publicly.
"${LLAMA_SERVER:-/usr/local/bin/llama-server}" \
  -m "${NUXEL_MODEL_DIR:-/models}/LFM2.5-8B-A1B-Q3.8-TBrilliance-NEO-MAX-IQ4_XS.gguf" \
  --alias lfm \
  -lv 3 \
  -ngl all \
  -fit off \
  -np 1 \
  -fa 1 \
  -c 65536 \
  -n 32768 \
  --top-p 0.9 \
  --temp 0.1 \
  --repeat-penalty 1.1 \
  --keep -1 \
  --jinja \
  --kv-offload \
  --load-mode mmap+mlock \
  --tools all \
  --agent \
  --host 127.0.0.1 \
  --port 8888 \
  --cors-origins "*"
