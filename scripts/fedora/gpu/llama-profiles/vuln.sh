#!/bin/bash
# SCOOPAGEDDON R3 sanitized adapter from Fedora ~/bin/ai-vuln.
# No model weights are included. Override NUXEL_MODEL_DIR, NUXEL_LLAMA_HOST
# and LLAMA_SERVER as needed. Do not expose the unauthenticated server publicly.
"${LLAMA_SERVER:-/usr/local/bin/llama-server}" \
  -m "${NUXEL_MODEL_DIR:-/models}/VulnLLM-R-7B-iq4_xs.gguf" \
  --alias vuln \
  -lv 3 \
  -ngl all \
  -fit off \
  --split-mode none \
  -np 1 \
  -fa 0 \
  -c 12288 \
  -n 6144 \
  --top-p 0.9 \
  --temp 0.1 \
  --repeat-penalty 1.1 \
  --keep -1 \
  --jinja \
  --kv-offload \
  --load-mode mmap+mlock \
  --reasoning off \
  --tools all \
  --agent \
  --host 127.0.0.1 \
  --port 8888 \
  --cors-origins "*"
