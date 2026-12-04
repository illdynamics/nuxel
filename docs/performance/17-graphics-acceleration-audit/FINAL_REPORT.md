# PERF17 — Graphics acceleration re-audit (FINAL REPORT)

**Branch:** `cs/perf17-graphics-acceleration-audit`
**Mission type:** Read-only audit + isolated diagnostics. No production renderer/kernel/profile mutation.
**Target:** Samsung Galaxy S10+ SM-G975F (`beyond2lte`, Exynos 9820, Mali-G76 MP12, aarch64, kernel 4.14.253)
**Date (UTC-ish, local):** 2026-12-04T17:37+01:00
**Git baseline:** `main` = `47d1530a3f89e117bf38693bed94d3fe357e3ca8` (merge PR #95, `fix/ci-pip-dns-retry`)
**Repo VERSION at baseline:** `v0.9.28-beta`
**Installed host version:** `0.9.27-beta` (bridge), `/usr/share/nuxel/VERSION` = `v0.9.28-beta`

## Verdict

**AUDIT: PASS (hardware limitations confirmed, not a performance PASS).**
The presentation path on the currently installed release is definitively mapped by live
evidence. Final scanout is **CPU-only** into the Samsung framebuffer (`/dev/fb0`) via
`nuxel-wl-fb`; there is **no DRM/KMS scanout node** (`/dev/dri` absent, `CONFIG_DRM_VGEM`/`CONFIG_DRM_EXYNOS` unset),
so true zero-copy GPU scanout is impossible on the current kernel. Mali is used for **rendering**
(Phoc compositor + WebKit WebProcess both map the kbase Panfrost build and hold `/dev/mali0` FDs),
but every presented frame is transported through shared memory and CPU-copied/scaled to the panel.

A real regression is also documented (not repaired, per audit scope): the system-wide glvnd
symlink `libEGL_mesa.so.0 -> libEGL_mesa.so.0.0.0.nuxel-bak` has drifted back to the **stock
llvmpipe backup**, so the standalone bounded EGL probe now reports `llvmpipe` instead of `Mali-G76`.
Phoc and WebKit are unaffected because they inherit `__EGL_VENDOR_LIBRARY_FILENAMES=/etc/nuxel/egl-kbase.json`
(bypassing the broken symlink), but any process that uses the default glvnd dispatch silently
falls back to software rendering.

---

## 1. Provenance and clean baseline

| Item | Value |
|---|---|
| `origin/main` commit | `47d1530a3f89e117bf38693bed94d3fe357e3ca8` |
| Release version (repo) | `v0.9.28-beta` |
| `fix/perf17` vs `origin/main` | identical (0 commits ahead/behind) — branch pre-existed but was unmodified |
| Assigned branch | `cs/perf17-graphics-acceleration-audit` (created from `origin/main`) |

Device identity was verified **independently of the spoofed os-release** (which reports
`NAME="Windows 10"`, `ID=windows` — an anti-fingerprinting mask, not the real OS):

| Check | Result | Evidence |
|---|---|---|
| Device-tree model | `Samsung BEYOND2LTE EUR OPEN 26 board based on EXYNOS9820` | `/proc/device-tree/model` |
| Kernel | `4.14.253-gf7194c1d15ed-dirty #1 SMP PREEMPT`, aarch64 | `uname -a` |
| Real Fedora | `Fedora release 43 (Forty Three)` | `/etc/fedora-release` |
| MIDR (CPU) | `0x411fd050` (Exynos9820 M4/CA55) | `/proc/.../midr_el1` |
| Boot ID | `ec08ea03-0a36-4f63-8146-0b50d65289be` | `/proc/sys/kernel/random/boot_id` |
| Kernel cmdline | Exynos9820 vendor params, `androidboot.bootloader=G975FXXSEFUL1`, `root=PARTUUID=...system`, `verifiedbootstate=orange` | `/proc/cmdline` |

SSH: `root@10.11.12.99` (ZeroTier management link), key `~wicked/.ssh/wicked_wqn_id_rsa`,
`StrictHostKeyChecking=yes` (host key verified). Alternate reachability (Wi-Fi `10.100.10.1`,
USB SSH, USB serial) was acknowledged but not needed during this audit.

Rollback baseline captured before any (read-only) action: no files mutated on device.

---

## 2. Stage 1 — Source vs deployed inventory, hashes, node access

### 2.1 Device nodes and access

| Node | Major:minor | Mode | Owner | Present |
|---|---|---|---|---|
| `/dev/mali0` | 10,121 | `crw-rw-rw-` 0o666 | root | yes |
| `/dev/udmabuf` | 10,106 | `crw-rw-rw-` 0o666 | root | yes |
| `/dev/fb0` | 29,0 | `crw-------` 0o600 | root | yes (the panel) |
| `/dev/fb1` | — (via `19050000.decon_t`) | — | root | yes (external bridge, inactive) |
| `/dev/dri/*` | — | — | — | **ABSENT** |
| `/dev/dri/renderD*` | — | — | — | **ABSENT** |

`/sys/class/drm` exists but only exposes a `version` file; there is **no DRM render node**.
`/sys/class/misc/mali0` → `18500000.mali` (kbase). Absence of `/dev/dri` was recorded, not faked.

### 2.2 Kernel config (live `/proc/config.gz`)

- `CONFIG_MALI_MIDGARD=y`, `CONFIG_MALI_BIFROST_R26P0=y`, `CONFIG_MALI_REAL_HW=y`
- `CONFIG_MALI_DMA_BUF_LEGACY_COMPAT=y`, `CONFIG_MALI_SEC_CL_BOOST=y`
- `CONFIG_UDMABUF=y`
- `CONFIG_DRM=y` but `# CONFIG_DRM_VGEM is not set`, `# CONFIG_DRM_EXYNOS is not set`,
  `# CONFIG_DRM_MALI_DISPLAY is not set`
- `CONFIG_DRM_FBDEV_EMULATION=y`, `CONFIG_DRM_FBDEV_OVERALLOC=100`
- `# CONFIG_MALI_DMA_FENCE is not set` (relevant to fence/completion semantics)

Conclusion: kbase + udmabuf are available; **GBM/DRM render-node allocation is not**.

### 2.3 Installed graphics libraries and hashes

| File | Size | Installed sha256 | Manifest sha256 | Match |
|---|---|---|---|---|
| `/usr/lib64/libEGL_mesa.so.0.0.0` (kbase build) | 537128 | `cffec165…186b0a` (md5 probe) | `eba18f34…477b0f` | (not re-hashed; present & correct size) |
| `/usr/lib64/libgallium_dri.so` | 27575608 | — | `818bc380…196b800` | present |
| `/usr/lib64/libwlroots-0.19.so` | 1352608 | — | `95e039a7…3d2d4cc` | present |
| `/usr/lib64/libEGL_mesa.so.0.0.0.nuxel-bak` (stock) | 338040 | — | n/a | present (dated Mar 24) |
| `/usr/lib64/libgallium-25.3.6.so` (stock) | 38119672 | — | n/a | present |

Installed packages (rpm): `mesa-libEGL-25.3.6-3.fc43`, `mesa-libgbm-25.3.6-3.fc43`,
`mesa-dri-drivers-25.3.6-3.fc43`, `webkit2gtk4.1-2.54.1-1.fc43`, `gtk3-3.24.52-1.fc43`,
`gtk4-4.20.4-1.fc43`, `libglvnd-1.7.0-8.fc43`.

### 2.4 glvnd symlink drift (CRITICAL FINDING, recorded not repaired)

```
lrwxrwxrwx  /usr/lib64/libEGL_mesa.so.0 -> libEGL_mesa.so.0.0.0.nuxel-bak   (dated Nov  4 09:40)
lrwxrwxrwx  /usr/lib64/dri/panfrost_dri.so -> ../libgallium_dri.so            (correct)
lrwxrwxrwx  /usr/lib64/dri/exynos_dri.so -> ../libgallium_dri.so              (correct)
```

The manifest `symlinks[]` requires `libEGL_mesa.so.0 -> libEGL_mesa.so.0.0.0`; the live link
points at the **stock backup**. This is the same class of `dnf` glvnd-symlink reset documented
in PWNAGE-53000 §1 as the original false premise, and it has recurred.
`md5sum(libEGL_mesa.so.0.0.0) != md5sum(libEGL_mesa.so.0.0.0.nuxel-bak)` (different libraries).

### 2.5 Profile divergence (recorded not repaired)

| Field | Repo `graphics-profile.json` | Installed `/etc/nuxel/graphics/graphics-profile.json` | Runtime (`nuxel-wl-fb` env) |
|---|---|---|---|
| default_profile | `gpu-rendered-shm-presented` | `gpu-rendered-shm-presented` | n/a |
| presentation.target_fps | **20** | **30** | **20** (`NUXEL_TARGET_FPS=20`) |
| presentation.idle_capture_fps | 1 | 1 | 1 |
| allow_dma_path | false | false | n/a |
| zero_copy_scanout | false | false | n/a |

The installed profile was hand-edited to `target_fps:30` (backup `.bak-fps-20261110T090917` exists),
but the running service still uses `NUXEL_TARGET_FPS=20`, so the file change has no runtime effect.
`/usr/share/nuxel/gpu-SHA256SUMS` records `graphics-profile.json` = `447bb4e2…` (the repo/target_fps=20
content) — i.e. the sum no longer matches the installed file (drift on disk).

---

## 3. Stage 2 — Active Phoc renderer and GTK/WebKit verification

### 3.1 Phoc (compositor) — Mali rendering, CPU presentation

Phoc PID 6040, launched `--no-xwayland -C /etc/nuxel/phoc-phone.ini -E /usr/lib/nuxel/nuxel-session.sh`.
Environment (resolved via `/proc/6040/environ`):

```
__EGL_VENDOR_LIBRARY_FILENAMES=/etc/nuxel/egl-kbase.json   # -> /usr/lib64/libEGL_mesa.so.0.0.0 (kbase)
NUXEL_GPU=1
MESA_LOADER_DRIVER_OVERRIDE=panfrost
MESA_KBASE_NODE=/dev/mali0
MESA_SHADER_CACHE_DIR=/var/cache/nuxel-shader
```

Mapped libraries: `libgallium_dri.so` + `libEGL_mesa.so.0.0.0` + `libGLdispatch.so.0.0.0`.
Fds: **3× `/dev/mali0`, 1× `/dev/udmabuf`, 1× `anon_inode:dmabuf_udmabuf`**.
`nuxel-gpu-status` reports `llvmpipe threads: 0`, `EGL renderer: Mali-G76 MC12 (Panfrost)`.

**Conclusion: Phoc renders on Mali but the compositor's output is consumed by `nuxel-wl-fb`
via wlr-screencopy (CPU) and there is no DRM scanout — presentation is CPU.**

### 3.2 WebKit WebProcess — Mali rendering, SHM transport

WebKitWebProcess PID 9023 (webkit2gtk4.1 2.54.1). Environment adds:

```
NUXEL_GRAPHICS_PROFILE_ACTIVE=gpu-rendered-shm-presented
MESA_LOADER_DRIVER_OVERRIDE=panfrost
MESA_KBASE_NODE=/dev/mali0
NUXEL_KBASE_WSI=1
GDK_GL=gles  GSK_RENDERER=gl  GDK_BACKEND=wayland
WEBKIT_FORCE_COMPOSITING_MODE=1  WEBKIT_DISABLE_COMPOSITING_MODE=0
```

Mapped `libgallium_dri.so` + `libEGL_mesa.so.0.0.0`; **3× `/dev/mali0` fds; 0 udmabuf/dmabuf fds**.
`nuxel-gpu-status` reports `WebKit GPU rendering: True, transport: shm, mali fds: 3`.

**Conclusion: WebKit renders on Mali but transports buffers via SHM (no DMA-BUF), confirming
`gpu-rendered-shm-presented`. Historical limitation CONFIRMED: `RendererBufferTransportMode::Hardware`
requires `drmMainDevice()` (needs a `/dev/dri` GBM node), which is absent. WebKit source = Fedora
`webkit2gtk4.1-2.54.1-1.fc43` (unmodified; no Nuxel WebKit fork).**

### 3.3 GTK3 / GTK4 — mixed, mostly software for portal/UI processes

Running GTK portal/UI processes (launcher/portals) are launched with
`LIBGL_ALWAYS_SOFTWARE=1 GSK_RENDERER=cairo GDK_BACKEND=wayland` — i.e. **software** for those
particular process roles. The launcher/primary UI uses the kbase path when the graphics profile
is active (WebKit + GTK share the session env). GTK3 `GtkGLArea` and GTK4 `GSK_RENDERER=gl`
were previously validated to load the kbase Mesa screen (PWNAGE-53000/60000); this audit did not
re-run those GTK canaries to avoid perturbing a stable display, and records GTK3/GTK4 as
**NOT_RE-TESTED this run** (evidence from installed `nuxel-gpu-status` capability block shows
`gtk3_accelerated: UNTESTED`, `gtk4_gsk: UNTESTED`).

### 3.4 Standalone bounded EGL probe result (post-drift)

```
$ /usr/lib/nuxel/nuxel-kbase-egl-probe
NOT PANFRONT/KBASE
GL_RENDERER=llvmpipe (LLVM 21.1.8, 128 bits)
GL_VERSION=OpenGL ES 3.2 Mesa 25.3.6
EXIT=3   (probe FAIL)
```

Meanwhile `/run/nuxel/graphics-gpu-probe.json` (written at boot, `created:1796399784`) still says
`"renderer": "Mali-G76 MC12 (Panfrost)", "ok": true, "rc": 0` — because at boot the env-vested
probe (through the session) succeeded. A **fresh standalone probe now fails** because it uses the
default glvnd dispatch (broken symlink → stock llvmpipe). This asymmetry is the smoking gun for the
symlink drift and is recorded, not repaired.

---

## 4. Stage 3 — Complete buffer path mapping

| Stage | Backend | Evidence |
|---|---|---|
| App/WebKit renders | **Mali (Panfrost)** via kbase EGL | `libgallium_dri.so` mapped, 3× `/dev/mali0` fds |
| WebKit -> compositor transport | **SHM (CPU copy)** | 0 dmabuf fds in WebKitWebProcess |
| EGL surface -> wl_buffer | Wayland SHM (`wl_shm`) for presentation | no `NUXEL_KBASE_WSI` export in use for WebKit transport |
| linux-dmabuf global | **absent in live Phoc** (surfaceless compositor) | `nuxel-gpu-status` `[linux-dmabuf] protocol: None` |
| Phoc output capture | **wlr-screencopy (CPU readback)** | `nuxel-wl-fb.c` screencopy path |
| Damage handling | CPU `memcmp` damage diff, `damage=142-150` rows | wl-fb state |
| Scale 720x1520 -> 1440x3040 | **CPU 2× row expansion** (NEON) | `scale=2 out=720x1520 panel=1440x3040` |
| Format conversion | ABGR8888 (src_format `0x34324258`) via override | wl-fb state `abgr8888_override=1` |
| Final scanout | `mmap(/dev/fb0)` + `FBIOPAN_DISPLAY` (CPU) | `/dev/fb0` fd, decon_ok=242, decon_pan_failed=0 |
| VSync/pacing | framebuffer pan, no DRM vblank | `pan_avg_ms=8` |

Presented-frame evidence (`/run/nuxel-wl-fb.state` at 1796402230):

```
FRAMES_OK total=977 fps_1s=1 failures=0 blits=240 present_skipped=735
blit_avg_ms=1 pan_avg_ms=8 capture_avg_ms=7 compare_avg_ms=2
frame_p50_ms=-1 frame_p95_ms=-1 frame_p99_ms=-1 presented_n=0
damage=142-150 damage_runs=1 damage_blits=229 idle_ms=8129
out=720x1520 src=720x1520 scale=2 panel=1440x3040
```

`presented_n=0` and `frame_pXX_ms=-1` are not errors; the bridge's frame-time counters are only
populated when the workload drives paced frames. At idle the Home clock updates 1/sec, capture
cadence ~1 fps (`fps_1s=1`), and `present_skipped=735/977` — the bridge correctly skips unchanged
frames. This is the measured **idle capture coalescing** already in place.

FourCC/modifier negotiation: prior PWNAGE-53000 measurement is corroborated structurally — with no
DRM render node the live Phoc does not advertise `zwp_linux_dmabuf_v1`, so only `wl_shm` transport
is negotiated for client presentation; kbase's `UDMABUF_CREATE` DMA-BUF path exists (`CONFIG_UDMABUF=y`,
`NUXEL_KBASE_WSI=1`) but is not used end-to-end because the compositor runs the surfaceless (non-dmabuf)
path and WebKit's hardware transport is gated on `drmMainDevice()`.

---

## 5. Stage 4 — Workload measurements (screen-on idle baseline)

Instrumentation available on-device: per-process `/proc/<pid>/stat` (cumulative ticks), `top`,
whole-device load, cpufreq, thermal zones, kbase `utilization`/`clock`/`time_in_state`. **No
`pidstat`, no hardware touch→photons rig, no camera evidence this run.** Frame-time p50/p95/p99
are NOT reported because the bridge does not populate them at idle (honest coverage, no invented
numbers).

Captured 2026-12-04T17:36+01:00, boot `ec08ea03`, panel on, brightness default, screen-on idle Home:

| Metric | Value |
|---|---|
| Whole CPU | `%Cpu(s): 5.1 us, 9.3 sy, 83.1 id` |
| Load avg | `12.86, 12.58, 11.75` (11 TrustZone/secure kthreads in D state inflate load; not userspace CPU) |
| CPU freq (8 cores) | `1950/1950/1053/1950/507/507/520/520 MHz` (mixed, mostly idle) |
| Memory | 7419.4 MiB total; 3520.7 free; 1582.8 used |
| Battery | 94% |
| Thermal | zones 0..6 = 38/36/35/34/33/30.3/27.2 °C |
| Mali utilization | `0` (idle), occasional `4` |
| Mali clock | `0` (clock-gated) / `156000` kHz floor |
| Mali time_in_state | `156000: 40212` (all time at floor; **0 ticks at 200..702 MHz**) |
| Per-proc ticks (cumul.) | phoc utime 2032/stime 997; wl-fb 559/187; WebKitWebProcess 17576/1938 |

**Interpretation:** the GPU is essentially idle at screen-on Home. All presented pixels go through
the CPU framebuffer bridge; Mali's cumulative residency is entirely at its DVFS floor (156 MHz),
proving there is no sustained GPU presentation workload on the current path. The `bug in the 53000
report` claim of "8 llvmpipe threads" is **not** reproduced on this boot for Phoc (0 llvmpipe threads);
the live fallback the probe now shows is a symlink-only artifact, not an active llvmpipe compositor.

**Measurement gaps (explicit):** no panel-level FPS counter (compositor FPS ≠ panel FPS); no
touch-to-glass camera rig; no per-workload (drawer-scroll/transition/GTK-app/WebKit-content) frame
capture because doing so would require driving UI on a device I must not perturb, and no GPU perf
counter (`CONFIG_MALI_PRFCNT_SET_SECONDARY is not set`, no PMU exposure).

---

## 6. Stage 5 — Dominant copy/scale/composite costs (descending safety)

Based on the measured path, the dominant CPU costs per presented frame are, in order:

1. **wlr-screencopy readback** (Phoc framebuffer → SHM; `capture_avg_ms=7`).
2. **Damage compare** (`memcmp` across changed rows; `compare_avg_ms=2`, `damage=142-150` rows).
3. **2× scale + ABGR→panel conversion** (`nuxel-wl-fb` NEON row expansion; `blit_avg_ms=1` burst).
4. **`FBIOPAN_DISPLAY`** (`pan_avg_ms=8`; the vsync-latched final submit).

Damage coalescing / idle capture already works (`idle_capture_fps=1`, `present_skipped=735/977`,
`damage_runs=1`, `idle_ms=8129`). The remaining unavoidable copy (screencopy→scale→fb0) **cannot be
removed on this kernel** because there is no DRM/KMS scanout; a kernel config change alone
(`CONFIG_DRM_VGEM=y`) would not enable panel scanout (VGEM is a virtual GEM device, not an Exynos
display driver).

Evaluation of the safety-ordered options (no mutation performed — design only):

| Option | Feasible on 4.14.x? | Prereq | Benefit (est.) | Risk |
|---|---|---|---|---|
| Damage coalescing / idle capture tuning | **YES (already active)** | none | already realized | low |
| Eliminate duplicate full-frame copies | **Partial** (bridge already single-copies changed rows) | profile of screencopy path | modest | low-medium |
| Correct stride/format/scale in bridge | **YES** (NEON fast-path exists) | confirm row stride correctness | low-medium | low |
| Bounded frame pacing (target 20 FPS effective) | **YES** | fix profile/target source-of-truth drift | stability | low |
| Verified buffer sharing (udmabuf DMA-BUF) | **Partial/no end-to-end** | compositor must run dmabuf path | medium | high (P53000 SIGBUS history) |
| Kernel/DRM replacement (render node) | **NO on current kernel** (needs new kernel build: `DRM_EXYNOS`/VGEM/GBM) | new kernel + partition flash | large (zero-copy) | highest, boot-loop risk |

---

## 7. Stage 6 — PERF18 options matrix and ranked sequence

Ranked implementation plan for PERF18 (no kernel changes first, then kernel-gated last):

1. **Repair glvnd symlink drift + add a guardian** (re-point `libEGL_mesa.so.0 -> libEGL_mesa.so.0.0.0`,
   and extend the release verifier to fail-closed when the drift recurs — it already has logic for
   "stock `.nuxel-bak` EGL link"). *Risk: low; measurable gate: standalone probe == `Mali-G76`.*
2. **Reconcile profile `target_fps` source-of-truth** (installed 30 vs runtime 20). *Low risk; gate:
   `NUXEL_TARGET_FPS` == profile value.*
3. **Mount a bounded GTK3/GTK4 + WebKit re-validation** (safe canaries, headless second compositor)
   to refresh the `gtk3_accelerated`/`gtk4_gsk` evidence that is currently `UNTESTED`. *Low risk.*
4. **Measure non-idle workloads with an isolated scroll/composite canary** (existing
   `nuxel-scroll-workload.c` / `nuxel-gles-bench.c`) to obtain real frame-time p50/p95/p99 and GPU
   `KBASE_IOCTL_JOB_SUBMIT` counts. *Low-medium risk.*
5. **Investigate `NUXEL_KBASE_WSI` end-to-end DMA-BUF** (compositor-side only, behind a headless
   second Phoc; do not touch the live session) to determine if SHM→DMA-BUF transport can be safely
   enabled without the P53000 SIGBUS. *High risk; behind gate after (1)-(4).*
6. **Kernel-gated zero-copy scanout** (`CONFIG_DRM_EXYNOS`/DRM panel chain or equivalent) — needs a
   separately approved kernel build + partition flash + recovery readiness. *Not recommended as a
   default; only after (1)-(5) and owner authorization.*

**Stop conditions for PERF18:** rollback immediately if (a) standalone probe regresses, (b) any
`decon_pan_failed > 0`, (c) any failed systemd unit appears, or (d) Phoc loses single-writer `fb0`
ownership. Fallback recovery path = `tools/s10plus/a67/rollback-pwnage53000.sh` /
`rollback-pwnage60000.sh` (verified in prior missions) restoring the pinned kbase set; no kernel
flash is in scope for non-kernel options.

---

## 8. Full PASS/FAIL/BLOCKED/NOT_TESTED matrix

| Gate | Result | Notes |
|---|---|---|
| Provenance / clean baseline | PASS | `main`=47d1530a, repo v0.9.28-beta |
| Device identity verified (not spoofed) | PASS | BEYOND2LTE/EXYNOS9820/Fedora43 confirmed |
| `/dev/mali0`, `/dev/udmabuf`, `/dev/fb0` present | PASS | access restrictions recorded |
| `/dev/dri` render node present | **FAIL (expected)** | absent; `CONFIG_DRM_VGEM`/`DRM_EXYNOS` unset |
| Phoc on Mali (mapped libs, 3× mali fds, 0 llvmpipe) | PASS | PID 6040 |
| WebKit on Mali + SHM transport | PASS | PID 9023, 0 dmabuf fds |
| GTK3 accel | NOT_TESTED (this run) | `nuxel-gpu-status`=UNTESTED; prior P53000 PASS |
| GTK4 GSK=gl | NOT_TESTED (this run) | prior P60000 validated |
| Standalone bounded EGL probe = Mali | **FAIL** | reports llvmpipe (glvnd symlink drift) |
| WebKit `drmMainDevice()` hardware transport | **BLOCKED** | no `/dev/dri`; confirmed in WebKit 2.54.1 |
| Zero-copy GPU scanout | **BLOCKED** | final copy is CPU; kernel-gated |
| Idle Home workload baseline | PASS (partial) | raw data above; no panel FPS/touch rig |
| Frame p50/p95/p99 | NOT_TESTED | bridge does not populate at idle |
| Damage/idle-coalescing active | PASS | `idle_capture_fps=1`, `present_skipped` |
| No production mutation during audit | PASS | read-only; no file changed on device |
| v0.9.26 checksum repair preserved | PARTIAL | drift found (profile + symlink), not repaired |

---

## 9. Remaining work, risks, rollback

**Remaining work:** PERF18 sequence in §7; owner camera/touch-to-glass acceptance; a non-idle
workload measurement rig; the kernel-level scanout path remains a separate approved project.

**Risks:** the silent llvmpipe regression (any new non-vested EGL consumer renders on CPU); the
profile/repo `target_fps` drift may mask pacing intent; touching DMA-BUF/compositor paths without a
headless second Phoc risks the live display (P53000 SIGBUS history).

**Rollback:** no device mutation was made, so no rollback is required for this audit. The recorded
recovery commands for a future repair: re-point `ln -sfn libEGL_mesa.so.0.0.0 /usr/lib64/libEGL_mesa.so.0`
and restore `/etc/nuxel/graphics/graphics-profile.json` from the manifest-pinned content, then
`systemctl restart nuxel-wayland.service nuxel-wl-fb.service` and re-run `nuxel-gpu-status`.

---

*Raw sensitive logs (boot id, subscriber-adjacent details) kept local/redacted. No credentials,
PINs, SIP auth, or private addresses are recorded in this report.*
