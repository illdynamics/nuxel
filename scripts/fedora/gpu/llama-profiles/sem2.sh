#!/bin/bash
# SCOOPAGEDDON R3 sanitized adapter from Fedora ~/bin/ai-sem2.
# No model weights are included. Override NUXEL_MODEL_DIR, NUXEL_LLAMA_HOST
# and LLAMA_SERVER as needed. Do not expose the unauthenticated server publicly.
"${LLAMA_SERVER:-/usr/local/bin/llama-server}" \
  -m "${NUXEL_MODEL_DIR:-/models}/semcoder_s_1030.IQ4_XS.gguf" \
  --alias sem \
  -lv 3 \
  -ngl all \
  -fit off \
  -np 1 \
  -fa 1 \
  -c 65536 \
  -n 32768 \
  -ctk q8_0 \
  -ctv q8_0 \
  --top-p 0.9 \
  --temp 0.1 \
  --repeat-penalty 1.1 \
  --keep -1 \
  --no-kv-offload \
  --load-mode mmap+mlock \
  --tools all \
  --agent \
  --host 127.0.0.1 \
  --port 8888 \
  --cors-origins "*" \
  --reasoning auto \
  --reasoning-format auto \
  --reasoning-preserve \
  --rope-scaling yarn \
  --yarn-orig-ctx 16384 \
  --rope-scale 4 \
  --override-kv qwen2.context_length=int:65536 \
  --override-kv qwen2.rope.scaling.type=str:yarn \
  --override-kv qwen2.rope.scaling.original_context_length=int:16384 \
  --override-kv qwen2.rope.scaling.factor=float:4 \
  --override-kv qwen2moe.context_length=int:65536 \
  --jinja
