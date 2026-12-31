# Fedora GPU and local-compute tooling

This folder is isolated from target-device Nuxel runtime components.

## Recovered environment

- NVIDIA GeForce RTX 3060 Laptop GPU, 6144 MiB, compute capability 8.6
- NVIDIA driver `580.142`
- CUDA Toolkit `13.2.2`, `nvcc` `13.2.86` (NVML reports CUDA capability 13.0)
- `llama.cpp` checkout `/x/llama.cpp` at commit
  `1863ac0333fdf84b66c02bed947f066fa290b316`
- `/usr/local/bin/llama-server` version `0.4.0-dev (build 10811, commit 1863ac033)`
- Binary SHA-256:
  `b18b955c8183c8f2038e1cda5ad71b0c1c39e9e01097be6dfa20e5cb36722c61`

`llama-cpp-build-config.txt` records the relevant recovered CMake cache values:
Release build, `GGML_CUDA=ON`, `GGML_NATIVE=ON`, server/examples/tests enabled,
shared libraries enabled.

## Files

- `llama-profiles/*.sh` — eight sanitized launch profiles recovered from
  `~/bin/ai-*`. Model paths use `${NUXEL_MODEL_DIR:-/models}` and binding uses
  `${NUXEL_LLAMA_HOST:-127.0.0.1}`. No GGUF weights are included.
- `gpu-smoketest.py` — Cycles/CUDA feasibility check adapted from
  `~/gpu_smoke/gpu_smoketest.py`. The host-specific side effect was replaced by
  an optional `--report PATH`; default execution is read-only.
- `llama-cpp-build-config.txt` — sanitized CMake configuration excerpt.

## Safety

- The server wrappers have no authentication; do not expose them on a LAN.
- The smoke test requires Blender's `bpy` module and was not run during rescue.
- Do not commit model weights, datasets, prompts, caches or runtime state.
