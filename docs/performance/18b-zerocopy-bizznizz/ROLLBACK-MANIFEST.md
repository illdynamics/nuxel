# ROLLBACK-MANIFEST.md — PERF18B

## Current (baseline) installed state — the rollback target

- Kernel: `4.14.253-gf7194c1d15ed-dirty` (unchanged, no flash)
- BOOT: sda14 sha256 `da02faee…d920` (backed up)
- `libwlroots-0.19.so`: patched (Nov 3, sha256 in gpu-manifest)
- `nuxel-wl-fb`: original A67 NEON bridge (unchanged)
- `phoc`: original (unchanged)
- Graphics profile: `gpu-rendered-shm-presented`, target_fps=20 (unchanged)

## What this mission introduced (to be rolled back if needed)

- `tools/s10plus/a69-nuxel-zc-present/` — new source test tools (host repo only)
- `docs/performance/18b-zerocopy-bizznizz/` — new docs (host repo only)
- `/tmp/nuxel-zc-firstlight`, `/tmp/nuxel-zc-present`, `/tmp/nuxel-screencopy-*` —
  ephemeral test binaries on the device (removable, not installed)

**No system files, services, binaries, or kernel were mutated on the device.**
Rollback = simply use the existing `nuxel-wl-fb` (already active).

## Kernel rollback

Not applicable (no kernel flash). IF a later stage flashes a candidate BOOT,
use `.recovery/perf18b-20261204T184228Z/restore-boot.sh` (guarded).
