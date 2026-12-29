# Mission 18 — Persistence and Automatic Startup Acceptance Ledger (M18A)

## Scope and safety

R4 camera-only scope. MFC/hardware video decoding/encoding/codec firmware and
hardware codec throughput are **DEFERRED_OUTSIDE_CAMAGEDDON**, never PASS.
No Android HAL, Bionic, libhybris, fake frames/FPS, weakened privacy/security,
handset access, deployment, service restart, reboot, TWRP or flash occurred in
M18A.

## Gate ledger

| Gate | M18A result | Evidence | M18B status |
| --- | --- | --- | --- |
| G01 kernel/ABI/config fail-closed approval | PASS (offline source/test) | runtime `manifest()`, `verify_loaded()`, existing + new runtime tests | Revalidate target hashes |
| G02 firmware/module/overlay compatibility | PASS (fixture fail-closed) | `runtime-approved.json` validation + provider validator | Physical check NOT RUN |
| G03 startup dependency graph/ordering | PASS (offline fixture) | `nuxel-camera-runtime.service`, `nuxel-camera-boot.service`, provider unit; `test-camera-boot.py` | Real boot NOT RUN |
| G04 user session/portal/PipeWire/WirePlumber | BLOCKED (offline dependency fixture only) | session now starts boot gate; portal/unconditional `capture_verified=false` | Real handset NOT RUN |
| G05 provider discovery without capture | PASS (offline contract) | idle STREAMOFF=5 and startup gate; no camera access in tests | Physical startup NOT RUN |
| G06 permissions/ownership/idle cleanup | PASS (offline fixture) | staged root perms, lock/fence recovery, privacy fail-closed | Real revocation NOT RUN |
| G07 missing/mismatched artifacts | PASS (staged/mocked) | `test-camera-boot.py`, provider/runtime validation | Physical NOT RUN |
| G08 bounded retry/duplicate start/crash recovery | PASS (staged/mocked) | start limits, flock authority, `--recover`, startup tests | Physical recovery NOT RUN |
| G09 install/upgrade/reinstall/uninstall | PASS (staged root) | `install-camera-provider.sh --root`, disposable lifecycle test | Installed parity NOT RUN |
| G10 rollback/interruption recovery | PASS (staged/mocked) | timestamped backup + rollback paths; lock/fence tests | Physical rollback NOT RUN |
| G11 FIFO launcher fixed and bounded | PASS (source/static) | `nuxel-pwa-host.c` retry/state reporting + `apps.js` boolean contract | Physical launcher NOT RUN |
| G12 package/rootfs/live parity | PASS (source-only) | payload 851 files, `verify-live.py`, source-only verify | Installed parity NOT RUN |
| G13 real media/A-V/duration/privacy | NOT RUN | no handset access in M18A | Required M18B |
| G14 real provider/camera behavior | NOT RUN | no handset access in M18A | Required M18B |
| G15 three normal reboots | NOT RUN | no reboot authorization executed | Required M18B |
| G16 cold boot | NOT RUN | no power cycle/HW access | Required M18B if practical |
| G17 hardware recovery/rollback | NOT RUN | staged only | Required M18B |

## Explicit offline counts

- New startup/lifecycle suite: **12 passed**.
- Full `tools/s10plus/tests/test-*.py` sweep: **276 passed**.
- Camera runtime + M24A packaging focused suite: **29 passed**.
- Bridge camera checks: **34 checks, 0 failures**.
- A52 camera frontend/portal checks: **0 failures**.
- Source payload: **v0.9.90-beta, 851 regular files**, SHA-256
  `2cbff469416f0f7a8d7589bb91e23bedfa6dbd857189912783b6452470807207`
  (source-only, not installed on handset).

## M18B entry conditions

1. Fetch `origin/main` and verify the owner-merged M23B five-camera candidate
   (or squash-equivalent changes), then merge `origin/main` normally into
   `cs/pwn-cam-m18a` and resolve overlaps semantically.
2. Re-run the affected offline suites and regenerate the payload manifest.
3. Obtain exclusive handover; verify target kernel/ABI, firmware/module/overlay
   hashes, permissions, backup and tested rollback before deployment.
4. Run the three-normal-reboot and one-cold-boot campaign only when authorized,
   recording boot IDs, failed units, automatic provider readiness, five-sensor
   operation, genuine media/audio, gallery, privacy and idle shutdown.

M18A verdict: **`MISSION_18A_OFFLINE_PASS` for actionable offline gates;
physical M18B gates NOT RUN; `MISSION_18B_READY=YES` after the handover and
M23B integration check above.**
