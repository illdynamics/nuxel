# Mission 18 — Persistence and Automatic Startup Acceptance Ledger (M18A)

## v1.0.0 — 2026-12-31

The owner cleared release with suspend/resume and physical power-cycle qualification
**DEFERRED_BY_OWNER**. No reboot or cold boot pass is claimed. Earlier release
holds and test instructions below are historical.

M18 orders the approved camera runtime, bounded recovery and provider at startup.
M24A integrates permission checks, mirrored preview and saved media handling,
exposure controls and transactional camera switching across native and web clients.
M24B physical validation remains open. M12 remains deferred and hardware codecs
remain outside camera qualification.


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
| G04 user session/portal/PipeWire/WirePlumber | PASS (offline contract) | session now starts boot gate; portal/descriptor checked; `capture_verified=false` | Real handset NOT RUN |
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

## 2026-12-31 M18B physical checkpoint — BLOCKED

PR #171 merged at 988f4c1b9893f2a02e8eb67cdb674ae904dc41f9. Integration
33fdfbba contains that tree and M18A. Candidate d8017bb305275f3d47f687d4a147d2e731f57c7b
on cs/pwn-cam-m18a. M23B R14 remains 6/6 non-power. The historical matrix
above describes M18A only. No M17 physical signoff was found in the ledger.

- **G01–02** Verified beyond2lte rev26, kernel 4.14.253-g73727632c863-dirty
  #2 SMP PREEMPT Tue Dec 29 11:34:37 CET 2026. Runtime verify_loaded checked
  config, module identities, firmware and overlay. Baseline R12 hashes 22/22
  matched at entry and following first rollback. No kernel changes.
- **G03–06** Current boot 886b6632-40cd-4a06-84fb-1e3fad83e558 only.
  Targeted userspace activation, not automatic boot evidence. Recovery selected
  front_main, rear_main and rear_wide. Root PipeWire and WirePlumber present.
  UID 1000 portal IsCameraPresent true. Panfrost RAW DMA-BUF export logged
  12 buffers, pitch 3648. No end-to-end software codec copy measurement.
  Idle STREAMOFF after five seconds, four receivers and front sensor suspended.
  Final system running, provider 264884, zero restarts, battery 78%, 25.1 C.
  See [health](evidence/m18b/health.txt). Fresh revocation remains open.
- **G07–08** Staged fail-closed checks passed. Duplicate start initially
  failed because recovery reacquired the live lease. RemainAfterExit fixed it.
  Duplicate start preserved PID 257522. Killing only the idle provider main
  process with systemctl kill --kill-whom=main --signal=KILL nuxel-camera-provider
  recovered automatically to 258297 with one restart on 69e29af9. Recheck
  crash and consumer recovery on the final candidate.
- **G09–12, G17** Staged lifecycle tests passed. Live payload gate passed
  at 69e29af9 (884 files). Native launcher built on target, SHA-256
  59e3037c49bb352a449cb8a93bffe2c1770d8fc33ad0174e0d63f564d5dd6ae1.
  Launcher and session changes still need activation with recovery access.
  Camera-only update, rollback and reinstall exercised. Initial rollback
  copied directory metadata to /, restricting it to 0700 and preventing user
  access. Restored root:root 0755 and policy label system_u:object_r:root_t:s0.
  Replaced both private rollback scripts with file-only restoration and
  retested. Seven original files verified, three additions removed, provider
  active. Reinstalled [ten files](evidence/m18b/installed.sha256), 10/10
  verified. Private handset backup and rollback script under
  /var/tmp/m18b.Q5BSfcZa. Full image parity, interrupted target installation,
  hardware recovery and launcher FIFO qualification remain open.
- **G13–16** No media captured. Normal boots 0/3, cold boot 0/1, unexpected
  boots 0, TWRP 0, flashes 0. No automatic startup claim. Two 120-second
  owner windows polling USB online, usb0 carrier and UDC returned 0, 0,
  not attached. SSH traverses the phone network. No independent recovery
  path was verified. The finisher prohibits reboot without recovery.

### Resume with exclusive access and a working recovery path

```sh
git fetch origin
git merge-base --is-ancestor 988f4c1b origin/cs/pwn-cam-m18a
python3 -m pytest -q tools/s10plus/tests/test-{mission23a*,mission24a*,camera-boot,camera-runtime,camera-native}.py
python3 tools/s10plus/a43/test-live-payload-release-gate.py
ssh -o StrictHostKeyChecking=yes -o BatchMode=yes nuxel-s10 'cat /proc/sys/kernel/random/boot_id /sys/class/udc/*/state /sys/class/net/usb0/carrier; systemctl --failed'
ssh -o StrictHostKeyChecking=yes -o BatchMode=yes nuxel-s10 'cd / && sha256sum -c -' < docs/camera/evidence/m18b/installed.sha256
```

199 focused tests passed on d8017bb3. Verify rescue connectivity before
power operations. Finish G06–12 and G17, then observe readiness without
initialization after each distinct boot. Record hashes, timing, kernel and
unit failures, five roles, GTK and Web photos and A/V clips, Gallery,
privacy, idle and actual power-off evidence. No M19, M24B or M12 execution.
MISSION_18_PASS=BLOCKED, MISSION_18B_PASS=BLOCKED, MISSION_19_READY=NO.
