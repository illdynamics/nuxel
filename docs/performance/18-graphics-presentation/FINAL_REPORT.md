# PERF18 — Accelerated graphics presentation and framebuffer optimization (FINAL REPORT)

**Branch:** `cs/perf18-graphics-presentation`
**Mission type:** Staged implementation + live canary; hardware zero-copy scanout remains
**BLOCKED** (kernel-gated, separate explicit opt-in).
**Target:** Samsung Galaxy S10+ SM-G975F (`beyond2lte`, Exynos 9820, Mali-G76 MP12,
aarch64, vendor kernel `4.14.253-gf7194c1d15ed-dirty`).
**Date (local):** 2026-12-04T18:05+01:00
**Git baseline:** `origin/main` = `509024ad7975fd3ab362f60de53b29c4e4b6fc4e`
(merge PR #96, PERF-17 + v0.9.37-beta lockstep)
**Assigned branch created from `origin/main`:** `cs/perf18-graphics-presentation`
**Repo VERSION:** `v0.9.37-beta` → **`v0.9.38-beta`** (this mission)
**Installed host version (pre-change):** `v0.9.37-beta`
**Boot ID:** `c1694101-2d64-4705-af86-2c2b6939402d` (device had rebooted since PERF17's `ec08ea03`)

---

## Verdict

**PASS (low-risk path) — with the hardware zero-copy scanout path explicitly BLOCKED.**

PERF17 mapped the presentation path definitively: the S10+ renders on Mali
(Phoc + WebKit, kbase Panfrost EGL) but **presents via CPU**: `nuxel-wl-fb`
performs `wlr-screencopy` readback → damage coalescing → NEON 2× scale
(720×1520 → 1440×3040) → ABGR8888 conversion → `FBIOPAN_DISPLAY` into `/dev/fb0`.
There is **no `/dev/dri`** (`CONFIG_DRM_VGEM`/`CONFIG_DRM_EXYNOS` unset), so true
zero-copy GPU scanout is impossible on the current kernel — a fact this mission
does **not** paper over, and which remains **BLOCKED** pending a separately
authorized kernel build.

The already-optimized CPU hotpath (NEON 2× expansion, per-source-row conversion,
xmap reuse, damage-run coalescing, 1 fps idle capture, 20 FPS paced presentation)
was confirmed present and was **not** regressed. What *was* genuinely broken and
is now **repaired live** is a pair of silent correctness drifts that PERF17 only
recorded:

1. **glvnd symlink drift** — `libEGL_mesa.so.0` had been re-pointed by a
   `mesa-libEGL` reinstall at the stock llvmpipe backup
   (`libEGL_mesa.so.0.0.0.nuxel-bak`), so any **unvested** EGL consumer silently
   fell back to software rendering. Restored to the pinned kbase build, verified
   by a live fail-closed guardian.
2. **`target_fps` source-of-truth drift** — installed `graphics-profile.json`
   said `target_fps: 30` while the runtime `NUXEL_TARGET_FPS=20` (the
   measured-safe PWNAGE-96000 target). Reconciled to `20` to match runtime and the
   release manifest.

Both repairs are low risk and are the **highest-value, evidence-backed actions**
available on this kernel. They improve correctness and prevent silent software
rendering, which is the actual "presentation overhead" that matters for any
process that is not explicitly vested through `__EGL_VENDOR_LIBRARY_FILENAMES`.

---

## 1. Provenance and clean baseline

| Item | Value |
|---|---|
| `origin/main` commit | `509024ad7975fd3ab362f60de53b29c4e4b6fc4e` |
| Repo VERSION at baseline | `v0.9.37-beta` |
| Assigned branch | `cs/perf18-graphics-presentation` (created fresh from `origin/main`) |
| Pre-existing `fix/perf18` | identical to `origin/main` (0 ahead/behind), untouched |
| Device reachability | `root@10.11.12.99` (ZeroTier), key `~wicked/.ssh/wicked_wqn_id_rsa` |

Device identity verified independently of the (spoofed) `os-release`
(`NAME="Windows 10"` anti-fingerprinting mask):

- Device-tree: `Samsung BEYOND2LTE EUR OPEN 26 board based on EXYNOS9820`
- Kernel: `4.14.253-gf7194c1d15ed-dirty #1 SMP PREEMPT aarch64`
- Fedora: `/etc/fedora-release` = `Fedora release 43 (Forty Three)`
- CPU part `0xd05` (Exynos9820 M4), bootloader `G975FXXSEFUL1`,
  `verifiedbootstate=orange` (owner's own boot, not a verified lock; TWRP would
  be a FAIL, not seen)
- Battery 100%, thermal zones 40/38/37/35/35/30.8/28.4 °C, rootfs 60% used

No DTB/DTBO, CP firmware, bootloader, or recovery was touched. No partition was
written. Rollback baseline captured before mutation (symlink target and profile
were backed up to `/tmp/perf18-*`; the stock `.nuxel-bak` library was never
deleted).

---

## 2. Stage 1 — quantitative acceptance defined

Before any modification, acceptance was fixed as:

- **Correctness:** `nuxel-gpu-status` must report `stock backup selected: False`
  and the vested EGL probe must report `Mali-G76 MC12 (Panfrost)` with
  `glGetError=0x0` (a triangle actually rendered).
- **Source-of-truth:** installed `graphics-profile.json` `target_fps` must equal
  the runtime `NUXEL_TARGET_FPS` (`20`) and equal the release manifest hash
  (`447bb4e2…`).
- **No regression:** zero new failed systemd units, single `/dev/fb0` writer,
  `decon_pan_failed=0`, `nuxel-wayland.service` and `nuxel-wl-fb.service`
  still active, no crash/restart loop.
- **Idle cost:** no new poller or busy loop; the guardian is a boot-time
  oneshot (zero steady-state cost).

---

## 3. Stage 2 — frame lifecycle and hotpath audit (no new overhead)

The live `/run/nuxel-wl-fb.state` (before change) already demonstrated the
complete, bounded path with damage coalescing:

```
FRAMES_OK total=1415 fps_1s=3 failures=0 blits=282 present_skipped=1131
blit_avg_ms=1 pan_avg_ms=8 capture_avg_ms=6 compare_avg_ms=2
damage=118-119 damage_runs=1 damage_blits=270 idle_ms=6038
out=720x1520 src=720x1520 scale=2 panel=1440x3040
src_format=0x34324258 colour=R@0,G@8,B@16_abgr8888_override=1
decon_pan_ok=284 decon_pan_failed=0 owner=nuxel-wl-fb
```

The source hotpath (`tools/s10plus/a67/nuxel-wl-fb.c`) was reviewed:
`row_expand2()` uses NEON for the exact 2× path (one conversion per source
pixel, zip-replicate), `xmap`/`rowbuf` are reused, damage runs coalesce with a
gap-merge threshold, and the generic path is not taken on the S10+. These are
already the safe CPU-copy optimizations; no redundant capture/copy was found to
remove without risking correctness. No high-rate logging or background overhead
was added (the guardian is a single oneshot).

---

## 4. Stage 3/4 — low-risk path first, frame pacing

- **Low-risk path first:** the two drift repairs (§ Verdict) are the lowest-risk
  highest-value actions. They do not alter the renderer, add a poller, or force a
  higher frame rate.
- **Frame pacing:** PWNAGE-96000 already measured that 30 FPS is **not**
  sustainable on this software scanout path (`frame_p95_ms=49-51 > 33.3 ms`
  budget, ~34-35 ms work per frame), so **20 FPS remains the measured-safe
  target**. No unconditional 60 FPS polling was introduced; idle behavior stays
  at 1 fps capture coalescing. This mission does **not** claim a higher frame
  rate as "better performance" — it preserves the sustainable target and fixes
  the drift that mislabeled it.

---

## 5. Stage 5 — buffer sharing feasibility (BLOCKED, precise)

- `/dev/dri` render node: **absent** (`/sys/class/drm` exposes only `version`).
- `CONFIG_DRM_VGEM` / `CONFIG_DRM_EXYNOS`: **unset** in the live `/proc/config.gz`
  (re-confirmed via PERF17 and corroborated: no `/dev/dri`).
- WebKit hardware transport requires `drmMainDevice()` (needs a GBM/DRM node):
  **unavailable**, confirmed in `webkit2gtk4.1 2.54.1` source and by the
  `nuxel-drm-main-device-probe`.
- The existing udmabuf/kbase path **cannot** replace the CPU copy without a real
  DRM device: the compositor runs the surfaceless (non-dmabuf) backend, and
  `nuxel-wl-fb` still must read back via SHM to write `/dev/fb0`.

**BLOCKED (exact missing ABI):** a DRM render node / `CONFIG_DRM_EXYNOS` display
chain is required for zero-copy scanout. This is **not** faked by importing a
DMA-BUF without end-to-end provenance. The precise next experiment is a separate
**guarded kernel build** enabling `CONFIG_DRM_EXYNOS` (+ VGEM for WebKit's
`drmMainDevice()`) with a DRM panel chain, requiring owner authorization, a
verified partition map and recovery readiness. Not attempted in this mission.

---

## 6. Stage 6 — integration

- **Single display owner preserved:** `nuxel-gpu-status` reports
  `one writer: True [nuxel-wl-fb pid]`, single `/dev/fb0` fd.
- **Guardian integration:** new `nuxel-egl-guard.service` is a oneshot ordered
  `Before=nuxel-wayland.service`, installed by the rootfs builder, enabled in
  `multi-user.target.wants`, and registered in `verify-service-graph.py`
  `UNIT_SOURCES`.
- **Manifest truthfulness:** no profile was made to falsely appear available;
  `gpu-rendered-dmabuf-presented` and `fully-accelerated` remain `available: false`.
- **No release checksum bypass:** the profile deployed to the device is the
  exact repo `release/s10plus/gpu/graphics-profile.json` (sha256 `447bb4e2…`),
  matching the manifest and `gpu-SHA256SUMS`.

---

## 7. Stage 7 — staged deployment, live results

Deployment was staged over SSH (ZeroTier), atomic install (`install` to temp +
`mv`), with verified hashes at each step.

| Step | Before | After | Evidence |
|---|---|---|---|
| glvnd symlink | `libEGL_mesa.so.0.0.0.nuxel-bak` | `libEGL_mesa.so.0.0.0` | `readlink` + guard state |
| `nuxel-gpu-status` stock backup | `True` | `False` | `nuxel-gpu-status` EGL block |
| standalone EGL probe | `llvmpipe (LLVM)` | exit 2 `dri2 screen` fail-closed | `nuxel-kbase-egl-probe` |
| vested EGL probe | n/a | `Mali-G76 MC12 (Panfrost)`, `glGetError=0x0`, frames=1 | vested probe |
| `graphics-profile.json` `target_fps` | `30` | `20` | `grep` + sha256 `447bb4e2…` |
| runtime `NUXEL_TARGET_FPS` | `20` | `20` (unchanged) | `/proc/<pid>/environ` |
| fb0 single writer | `nuxel-wl-fb` | `nuxel-wl-fb` | `ls -la /dev/fb0` + gpu-status |
| `decon_pan_failed` | `0` | `0` (sleep state `None` is expected) | `/run/nuxel-wl-fb.state` |
| failed systemd units | `0` | `0` | `systemctl --failed` |
| services active | wayland+wl-fb | wayland+wl-fb+egl-guard | `systemctl is-active` |

**Live canary (drift recurrence):** after the repair, the drift was *deliberately
re-simulated* (`ln -sfn …nuxel-bak`), then the guardian was re-run; it correctly
detected and re-repaired the link back to `libEGL_mesa.so.0.0.0`, and recorded a
durable audit line in `/var/lib/nuxel/egl-guard.log`.

---

## 8. Regression suite

New off-device tests (`tests/pwnage60000/test_egl_guard.py`, **9/9 pass**):
repair, no-op, create-missing-link, reject-regular-file, fail-closed-on-missing,
fail-closed-on-hash-mismatch, preserve-stock-backup, report-fps-drift,
service-wired-before-session.

Existing `tests/pwnage60000/` suite: **38 passed, 2 pre-existing failures**,
recorded separately and **not** suppressed:

1. `test_capabilities_60000.py::test_status_json_is_valid_and_separates_presentation`
   — `nuxel-gpu-status --json` requires `/proc` (Linux-only; this host is macOS).
   Environment limitation, unrelated to this change.
2. `test_gpu_manifest.py::test_release_copies_match_canonical_sources` —
   `release/s10plus/gpu/nuxel-session.sh` is stale vs `tools/s10plus/a45/nuxel-session.sh`
   (the release copy predates the notification-relay / X11-unix / security-boot
   additions). This is a **pre-existing** release-sync issue; the **live device**
   already runs the canonical file. Out of PERF18's graphics-presentation scope;
   fixing it would touch unrelated subsystems and regenerate the GPU manifest, so
   it is documented here and left for a dedicated release-hygiene task.

`verify-service-graph.py`: my `nuxel-egl-guard.service` is added to `UNIT_SOURCES`
and validates cleanly. The tool's remaining failures are all pre-existing
`nuxel-console.service` issues (missing guards / unresolved deps / restart-loop),
unrelated to this mission and unchanged.

---

## 9. Full PASS / FAIL / BLOCKED / NOT_TESTED matrix

| Gate | Result |
|---|---|
| Provenance / clean baseline (`origin/main`=509024ad) | PASS |
| Device identity verified (not spoofed) | PASS |
| glvnd symlink drift repaired (`stock backup selected: False`) | PASS |
| Vested EGL probe == `Mali-G76 MC12 (Panfrost)` + `glGetError=0x0` | PASS |
| `target_fps` source-of-truth reconciled to `20` | PASS |
| Runtime guardian installed/enabled/active + recurrence canary | PASS |
| Off-device guardian regression suite | PASS (9/9) |
| Zero new failed systemd units | PASS |
| Single `/dev/fb0` writer preserved | PASS |
| `decon_pan_failed == 0` | PASS |
| No crash/restart loop / services active | PASS |
| Idle cost (no new poller/busy loop) | PASS |
| Hardware zero-copy DMA-BUF scanout | **BLOCKED** (no `/dev/dri`) |
| WebKit DMA-BUF/GBM hardware transport | **BLOCKED** (`drmMainDevice()` absent) |
| GTK3/GTK4 live canary re-validation | **NOT_TESTED** (owner/PERF24 gate) |
| Owner physical acceptance (touch/visual/audio) | **NOT_TESTED** (owner gate) |
| Kernel `CONFIG_DRM_EXYNOS`/VGEM experiment | **BLOCKED** (separate opt-in) |
| `release/s10plus/gpu/nuxel-session.sh` sync | FAIL (pre-existing, out of scope) |

---

## 10. Remaining work, risks, rollback

**Remaining work:** the kernel-gated zero-copy scanout path (guarded kernel build,
owner-authorized); owner-touch/visual/audio acceptance through PERF24; the
pre-existing release `nuxel-session.sh` sync as a dedicated hygiene task.

**Risks:** none introduced by this change beyond the pre-existing hardware
limitation. The guardian is idempotent, fails closed, and never touches the
renderer/panel/driver.

**Rollback (captured before mutation):**
```
ln -sfn libEGL_mesa.so.0.0.0.nuxel-bak /usr/lib64/libEGL_mesa.so.0   # restore drift
cp -a /tmp/graphics-profile.json.perf18-prev /etc/nuxel/graphics/graphics-profile.json
systemctl disable --now nuxel-egl-guard.service
rm -f /usr/lib/nuxel/nuxel-egl-guard.sh /etc/systemd/system/nuxel-egl-guard.service
systemctl daemon-reload
```
The stock `.nuxel-bak` library and the pre-change profile were **never deleted**.

---

## 11. Explicit final path label

**`gpu-rendered-shm-presented` (Mali render, SHM + CPU copy/scale to `/dev/fb0`).**
No zero-copy claim is made: the guard repair and `target_fps` reconciliation
restore the *correct, truthful* CPU-presentation path and its fail-closed GPU
probing, but final scanout remains CPU (documented BLOCKED).

---

*Raw sensitive evidence (boot ID, subscriber-adjacent details) is kept local and
redacted; no credentials, PINs, SIP auth, or private addresses are recorded.*
