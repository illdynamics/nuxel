# Nuxel agent queue launchers

Sanitized adapters recovered from `/x/nuxel-pwnage-runs/20261103-1954-finish/`:

- `run-one.sh` — runs one historical `codeseeq` agent mission.
- `run-queue.sh` — runs supplied mission IDs (default `70000 71000`) with a
  21,600-second timeout.

The hard-coded `/x/nuxel` checkout, run directory and private LAN model endpoint
were replaced by `NUXEL_REPO`, `RUN`, and `GGUF_BASE_URL` (default loopback).

> **REVIEW_REQUIRED** — these launchers invoke an autonomous coding agent and
> can modify a checkout. They were not executed during rescue.
