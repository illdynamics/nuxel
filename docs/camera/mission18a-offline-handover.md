# Mission 18A Offline Handover

# Mission 18A Offline Persistence and Automatic Startup Handover

## Status and scope

- Date: 2026-12-29
- Repository: `illdynamics/nuxel`
- Branch: `cs/pwn-cam-m18a`
- Baseline SHA: `f39d6821610ba5afdbd22244ed8a23d204abc345`
- Target: Samsung SM-G975F `beyond2lte` rev26, native Linux
- Handset actions performed: **0** (SSH 0, ADB 0, USB 0, deploy 0, service restart 0, reboot 0, TWRP 0, Heimdall 0, flash 0)
- Scope classification: camera-only R4. MFC/hardware video codec capability is **DEFERRED_OUTSIDE_CAMAGEDDON**, not PASS and not a hardware-codec mission.

## Second-pass verdict

- `MISSION_18A_OFFLINE_PASS` is **claimed for the actionable offline implementation and fixture gates only**; physical persistence remains **NOT RUN**.
- `MISSION_18B_READY=YES` for bounded staged qualification, subject to M23B handover and the owner's merge of the M23B five-camera candidate into `origin/main` as required by M18B.
- Physical startup, installed target parity, real media, three normal reboots, cold boot and hardware recovery remain **NOT RUN** in M18A. Fixtures are explicitly staged/mocked evidence and never physical PASS.

## Implemented production startup path

1. `nuxel-camera-runtime --apply --switchable` remains the single approved runtime probe and still verifies target kernel/ABI/config, exact module/firmware/overlay hashes and the `runtime-approved.json` manifest before loading anything.
2. New `nuxel-camera-boot.service` runs `--recover` after the runtime and before the provider. `--recover` is a bounded idempotent state convergence (default rear-main/wide plus one armed front endpoint) under the existing handoff fence and switch lock; it never probes, binds an unarmed sensor, or runs when a live lease is held.
3. New `/usr/libexec/nuxel/nuxel-camera-startup --check-only` validates role calibration identity, capture-node presence, privacy and local executables and is used as the provider's `ExecStartPre`. It writes no hardware state and reports `capture_verified=false`.
4. `nuxel-camera-provider.service` now has explicit runtime/boot ordering, bounded start/restart limits (`StartLimitIntervalSec=90`, `StartLimitBurst=4`), and the existing five-second idle STREAMOFF remains the idle-power policy.
5. `nuxel-session.sh` no longer calls `systemctl start nuxel-camera-provider.service`; it asks the boot gate to start. Normal startup therefore passes through the approved runtime dependency instead of bypassing it.
6. The provider startup validator rejects stale/missing `runtime-approved.json` role entries, wrong sensor identity, missing capture node, malformed privacy or blocked privacy before GStreamer/native ISP initialization.
7. The launcher FIFO path now validates the requested registry id, retries a not-yet-created WebKit view a bounded 25×200 ms, reports deferred/failed/refused states, and checks `window.__nuxelLastLaunchRefusal`; `launchApp()` returns `false` for an unknown id instead of silently returning success.

## Package lifecycle and packaging

- `install-camera-provider.sh --root DIR` stages every camera artifact under a disposable target root, never calls `systemctl`, uses host-portable parent creation, supports repeat install/reinstall, timestamped rollback backups, and `--uninstall` removes only owned camera artifacts while preserving user media/preferences.
- The Fedora rootfs builder now installs the boot gate, startup checker, provider, runtime units, portal impl/descriptor, polkit rules, calibration profiles, approval/privacy configs and the camera provider/impl paths; the enabled boot path is `nuxel-camera-provider.service` (which pulls `nuxel-camera-boot.service`).
- `package-live.py` and `scripts/nuxel-deploy-live.py` include the same tracked production paths. No kernel/DTB/firmware/partition payload is added or changed.
- `nuxel-live-install.py --root` was exercised with a disposable payload and preserved user media; `--files-only` enables the camera provider unit without starting it.

## Offline evidence and test commands

All commands below were run in the retained M24A worktree; outputs were isolated to `/tmp` or `TemporaryDirectory` roots.

```sh
# Core offline camera/startup suites
python3 -m pytest -q tools/s10plus/tests/test-*.py
# result: 276 passed

# Focused lifecycle/startup suite
python3 -m pytest tools/s10plus/tests/test-camera-boot.py -q
# result: 12 passed

# Existing camera runtime + M24A packaging regressions
python3 -m pytest tools/s10plus/tests/test-camera-runtime.py \
  tools/s10plus/tests/test-mission24a-r3-packaging.py -q
# result: 29 passed

# Bridge and A52 camera contracts
python3 services/nuxel-bridge/test-camera-bridge.py          # 34 checks, 0 failures
python3 services/nuxel-bridge/test-launcher-activation.py    # all checks passed
python3 tests/a52/test-camera-frontend.py                    # 0 failures
python3 tests/a52/test-camera-portal-impl.py                 # 0 failures

# Syntax and static unit checks
node --check pwa/nuxel-home/js/apps.js
python3 -m py_compile services/nuxel-s10/bin/nuxel-camera-runtime \
  shell/nuxel-camera-portal/nuxel_camera_provider.py \
  shell/nuxel-camera-portal/nuxel-camera-startup \
  scripts/nuxel-deploy-live.py tools/s10plus/a43/package-live.py \
  scripts/nuxel-live-install.py
bash -n images/s10plus/build-phone-rootfs-inside-fedora.sh \
  tools/s10plus/a45/nuxel-session.sh
sh -n shell/nuxel-camera-portal/install-camera-provider.sh
python3 tools/s10plus/a33/verify-app-registry.py             # apps=51, problems=0, deferred=1

# Full source payload build/verification (isolated temp tar; no handset)
tmp=$(mktemp -d)
python3 tools/s10plus/a43/package-live.py "$tmp/payload.tar.gz"
python3 tools/s10plus/a43/verify-live.py "$tmp/payload.tar.gz"
python3 tools/release/verify-installed-image.py --source-only \
  --runtime-payload "$tmp/payload.tar.gz"
# observed payload SHA-256: 2cbff469416f0f7a8d7589bb91e23bedfa6dbd857189912783b6452470807207
# observed payload: v0.9.90-beta, 851 regular files; source-only verification only
```

The current checkout's service-graph checker reports a pre-existing unrelated `nuxel-console.service` fixture/template failure; the camera units are not named in that failure. No unrelated console unit was changed.

## Fail-closed and recovery matrix (offline suite)

| Gate | Result | Evidence class |
| --- | --- | --- |
| Kernel/ABI/config approval remains manifest-gated | PASS | source + existing runtime tests |
| Missing/malformed role calibration or capture node | PASS | staged fixture |
| Blocked/malformed camera privacy | PASS | staged fixture |
| Missing/mismatched approval role entry | PASS | staged fixture |
| Boot-gate recovery lock/busy rejection and interrupted binding convergence | PASS | mocked runtime fixture |
| Duplicate start / stale owner record / crash-lock authority | PASS | mocked lock fixture |
| Staged install, reinstall, backups, uninstall and media-preservation | PASS | disposable root |
| FIFO launcher bounded retry and failure/state reporting | PASS | source/static + Node syntax |
| Packaging source-to-target mapping | PASS | temp-root package verification |
| Physical provider startup/discovery | **NOT RUN** | requires M18B handover |
| Real installed artifact parity | **NOT RUN** | requires M18B handover |
| Real media/A-V/duration/privacy lifecycle | **NOT RUN** | requires M18B handover |

## Artifact hashes and manifest

The payload manifest was generated from the final tracked tree by `tools/s10plus/a43/package-live.py`; it is intentionally not committed because it contains a generated 851-file snapshot. The camera-owned install map is:

| Source | Target | Mode |
| --- | --- | --- |
| `services/nuxel-s10/bin/nuxel-camera-runtime` | `/usr/lib/nuxel/nuxel-camera-runtime` | 0755 |
| `services/nuxel-s10/systemd/nuxel-camera-runtime.service` | `/etc/systemd/system/nuxel-camera-runtime.service` | 0644 |
| `services/nuxel-s10/systemd/nuxel-camera-runtime.timer` | `/etc/systemd/system/nuxel-camera-runtime.timer` | 0644 |
| `services/nuxel-s10/systemd/nuxel-camera-boot.service` | `/etc/systemd/system/nuxel-camera-boot.service` | 0644 |
| `shell/nuxel-camera-portal/nuxel_camera_provider.py` | `/usr/libexec/nuxel/nuxel_camera_provider.py` | 0755 |
| `shell/nuxel-camera-portal/nuxel-camera-startup` | `/usr/libexec/nuxel/nuxel-camera-startup` | 0755 |
| `shell/nuxel-camera-portal/nuxel_camera_portal_impl.py` | `/usr/libexec/nuxel/nuxel-camera-portal-impl` | 0755 |
| `shell/nuxel-camera-portal/systemd/nuxel-camera-provider.service` | `/etc/systemd/system/nuxel-camera-provider.service` | 0644 |
| `shell/nuxel-camera-portal/nuxel_camera_prefs.py` / `nuxel_camera_switch.py` | `/usr/lib/nuxel/nuxel-camera-portal/` | 0644 |
| `shell/nuxel-camera-native/nuxel_camera_caps.py` | `/usr/lib/nuxel/nuxel-camera-native/` | 0644 |
| `shell/nuxel-camera-portal/calibration/*.json` | `/etc/nuxel/camera/calibration/` | 0600 |
| `configs/nuxel/camera/runtime-approved.json` | `/etc/nuxel/camera/runtime-approved.json` | 0644 |
| `configs/nuxel/privacy/camera.json` | `/etc/nuxel/privacy/camera.json` | 0644 |
| `shell/nuxel-camera-portal/polkit/50-nuxel-camera-{provider,switch}.rules` | `/etc/polkit-1/rules.d/` | 0644 |

Exact SHA-256 values are available from the final commit/payload manifest command:

```sh
git ls-tree -r --name-only HEAD | grep -E \
  'services/nuxel-s10/(bin/nuxel-camera-runtime|systemd/nuxel-camera-)|shell/nuxel-camera-portal/(nuxel_camera_provider|nuxel-camera-startup|nuxel_camera_portal_impl|systemd/nuxel-camera-provider|polkit/50-nuxel-camera)|configs/nuxel/(camera/runtime-approved|privacy/camera)' \
  | xargs sha256sum
```

## Rollback and deterministic M18B next steps

M18B must first obey its reconciliation gate: fetch `origin/main`, verify the owner-merged M23B five-camera candidate is present, merge `origin/main` normally into `cs/pwn-cam-m18a`, resolve semantically, then rerun the affected offline commands above. Do not deploy stale artifacts.

After handover, run these **only with the explicit M18B handover/maintenance authorization** (they are recorded, not executed here):

```sh
# Read-only identity/receipt before deployment
ssh nuxel-s10 'uname -r; cat /proc/sys/kernel/random/boot_id; '
# install bundled payload from a staged local artifact after hash verification
# (the deploy script builds/verifies the payload; --files-only avoids service start)
python3 scripts/nuxel-deploy-live.py --host <handover-host> --user nuxel \
  --apply --files-only
# On the target, verify each installed camera path against the staged manifest,
# then load the approved runtime only if kernel/ABI/firmware/overlay hashes match:
ssh nuxel-s10 'nuxel-camera-runtime --switch rear_main --command true'
ssh nuxel-s10 'systemctl is-active nuxel-camera-provider.service'
# Reboot campaign: perform three owner-authorized normal reboots and one cold
# power cycle, collecting boot_id, failed units, provider node and idle status
# after each; do not infer PASS from a fixture.
```

Rollback is file-only and hash-checked: restore the camera-owned paths from the `/var/lib/nuxel/live-deploy/rollback-<stamp>/` tree (or the timestamped `.bak-camera-provider-*` files), run `nuxel-camera-runtime --status`, and only if the restored kernel/ABI/approval manifest matches, reload the boot gate/provider. A rollback must never flash, change the kernel, disable privacy, or write partition/DTB/DTBO/firmware paths.
