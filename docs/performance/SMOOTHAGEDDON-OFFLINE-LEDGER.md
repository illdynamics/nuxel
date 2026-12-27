# SMOOTHAGEDDON — Offline Engineering Ledger

**Mission:** OPERATION SMOOTHAGEDDON — system-wide graphics, rendering,
shared-memory and buffer-transport optimisation for a smooth Nuxel daily driver.
**Target:** Samsung Galaxy S10+ SM-G975F / beyond2lte / Exynos 9820 / Mali-G76 /
native Linux userspace (no Android userspace).
**Branch:** `cs/daily-driver-gpu-zerocopy-dmabuf-memfd` (remote verified at
`5becf0de1792ec9ca3d820e3d327b11acb5ca3f6`; draft PR #146 →
https://github.com/illdynamics/nuxel/pull/146 targeting `main`).
**Baseline:** `origin/main` = `679daeb3ff9a0e03689d1db96f1559c0c3961659`
(2026-12-27, Merge PR #145 `cs/pwn-cam-m16`).
**Handset accessed:** NO. No deploy, SSH, reboot, TWRP, flashing, release or
merge. No benchmark was run on hardware in this mission; every number below is
either cited from an existing live-evidence document or explicitly labelled
*estimate*.

Companion documents:
* `SMOOTHAGEDDON-BUFFER-ARCHITECTURE.md` — the actual stack, both zero-copy
  hops, DMA-BUF interop matrix, MemFd transport, CPU-copy hotspot map.
* `SMOOTHAGEDDON-PHYSICAL-FINISHER.md` — the standalone on-handset
  qualification prompt and combined regression checklist.
* Prior evidence: `GRAPHICS_AND_OPERATION_REPORT.md`, `docs/perf18w/*`,
  `docs/perf18s/perf18w-final-qualification.md`, `docs/camera/*`,
  `docs/camera/CAMAGEDDON-CURRENT-STATE.md`.

---

## 1. Scope discipline

* **CAMAGEDDON preserved.** No camera source was modified. The camera GPU
  pipeline (sensor DMA-BUF export → EGL import → Panfrost shader → NV12 →
  PipeWire DMA-BUF + MemFd fallback; five-sensor switching; lifecycle;
  privacy; recording; idle power) is exactly as certified in M21 R9.
  Camera source revision used in this investigation:
  `shell/nuxel-camera-portal/nuxel-isp.c` last changed by
  `2acd3c8f4444f3cb79b2ae0f9b561b4368da30e7` (M21 R9 source
  `1e0023de…`, installed ISP `1068098a…`). Historical M21 certification
  checkpoint `5dc64040` (`docs(m21): record final R9 commit in checkpoint`).
  See `docs/camera/mission21-r9-acceptance-ledger.md` (18/18 gates).
* **Out of scope, unchanged:** MFC hardware codec (`MFC_IMPLEMENTATION_CHANGED=NO`),
  FIMG2D (`FIMG2D_IMPLEMENTATION_CHANGED=NO`), no DRM/KMS, no kernel changes.
* **No new boot-critical work.** No systemd unit was added or reordered; no
  audio/PipeWire restart.

---

## 2. Global graphics audit — what was inspected

Inspected `origin/main` source + prior live qualifications (read-only):

* Kernel: DRM/GPU (`/dev/mali0`, no `/dev/dri`, `/dev/udmabuf`), Panfrost kbase,
  DECON vendor fbdev (DPU20). `docs/performance/18b-zerocopy-bizznizz/`,
  `18c-zerocopy-production/`, `docs/perf18d/`.
* Mesa/EGL/GBM: `tools/s10plus/a67/mesa-kbase-wayland-wsi.patch`,
  `nuxel-egl-cap.c`, `nuxel-egl-dmabuf-export-probe.c`,
  `nuxel-drm-main-device-probe.c`; GBM disabled on kbase.
* Wayland/wlroots/Phoc: `tools/s10plus/a67/wlroots-kbase-linear-dmabuf.patch`,
  `phoc-integration/*.diff`, `nuxel-decon.c/.h`, `nuxel-surface-evidence.h`,
  `nuxel-wayland-gpu-wrapper.sh`, `nuxel-graphics-profile`.
* GTK/WebKitGTK: `nuxel-pwa-host.c` (GTK3 GL paint selection),
  `nuxel-gtk3-gl-probe.c`, `nuxel-gtk4-gsk-probe.c`, `docs/perf18w/`.
* PWA runtime: `pwa/nuxel-home`, `pwa/nuxel-apps/*`,
  `services/nuxel-bridge/src/{api.py,pwa_store.py}`.
* PipeWire/GStreamer: `services/nuxel-s10/pipewire/`,
  `shell/nuxel-camera-portal/`, `services/nuxel-bridge/src/camera_preview_stream.py`.
* Camera ISP / provider / portal: `shell/nuxel-camera-portal/*`,
  `services/nuxel-bridge/src/camera_preview_stream.py`,
  `docs/camera/mission21-buffer-copy-ledger.md`.
* Portal/services/apps: `services/nuxel-portal*`, `tools/s10plus/a45/*`
  (navdock, statusbar, osd, pwa-host), `apps/*`, `services/nuxel-performance/`,
  `services/nuxel-metrics/`, `tools/benchmarks/`.
* Media playback, gallery, video recording, screen capture, app launch and
  transitions: `pwa/nuxel-apps/{photos,media,camera-gallery}`, `nuxel-wl-fb-ext`.

The full inventory (versions & capabilities) is in
`SMOOTHAGEDDON-BUFFER-ARCHITECTURE.md` §1.

---

## 3. Optimisation opportunity ledger (every identified item + disposition)

Disposition values: **IMPLEMENTED** (source change + test, this mission),
**ALREADY-OPTIMAL** (verified good, no change), **FALLBACK-BY-DESIGN**
(preserved CPU path), **DEFERRED** (out of scope / needs measurement),
**OUT-OF-SCOPE** (mission says do not change), **BLOCKED** (hardware/ABI).

### 3.1 Implemented this mission

#### I-1 Gallery still-image bounded thumbnails — **IMPLEMENTED**
* **Current producer/consumer/format/ownership/sync/copy count:** Gallery grid
  cell (WebKitGTK image decode) pulls `/api/v1/storage/file` (full-resolution
  JPEG/PNG, up to ~12 MP) or `/api/v1/gallery/camera-media` for camera stills.
  Read-only file; bridge returns the original; per cell the original is
  decoded to full RGBA and the compositor scales it. CPU copy/count = one
  full-resolution decode + full-res texture upload per visible cell.
* **Original architecture:** `thumbnail_file()` returns the original for any
  `IMAGE_EXTS`; grid request `thumbnail=false`.
* **New architecture:** cached 320px JPEG still thumbnails
  (`still_thumbnail_file`, key tagged `still`); API routes stills to it; grid
  requests the thumbnail with a one-shot full-file fallback; camera-store
  stills get a real 320px thumbnail too (photo path without `-ss 1`).
  `storage_thumbnail()` keeps its `thumbnail: False` still contract.
* **Expected benefit (estimate):** per-cell decode + texture memory from
  full-res (~48 MiB RGBA for 12 MP) to 320px (~0.3 MiB RGBA); Gallery grid
  scroll decode/upload work reduced by an order of magnitude. Not measured on
  hardware here.
* **Source evidence:** `services/nuxel-bridge/src/pwa_store.py`,
  `services/nuxel-bridge/src/api.py`, `pwa/nuxel-apps/photos/js/photos.js`.
* **Compatibility:** ffmpeg/GStreamer decoder present (ffmpeg shipped); no
  decoder → original file; path/symlink validation unchanged; cache 0644 under
  `/var/cache/nuxel/thumbnails`.
* **Test evidence:** `tests/pwnage44000/test_still_thumbnails.py` (real host
  ffmpeg downscale 1600×1200 → 320px, cache hit, invalidation, video refusal,
  symlink/traversal refusal, no-decoder fallback/raise, JS+API contract) —
  PASS; `test_media_thumbnails.py` still PASS; `pwnage54000`
  `test_app_contracts.py` has one pre-existing unrelated failure
  ("clock plays the owner alarm asset") confirmed on clean origin/main.
* **Remaining physical qualification:** Gallery grid scroll/first-paint on
  device; scroll telemetry in the finisher.
* **Rollback:** revert the source hunks + test; delete cached `.still.jpg`.

#### I-2 Native top-bar unchanged-repaint skip — **IMPLEMENTED**
* **Current producer/consumer/format/ownership/sync/copy count:**
  `nuxel-statusbar` → cairo → a fresh `wl_shm` pool → compositor. Per paint:
  one shm pool alloc + full-bar cairo paint + `wl_surface_commit`; called on
  configure, on every `bar_set_level()` (even unchanged level) and every 10 s
  in the main loop.
* **Original architecture:** unconditional full repaint on those triggers.
* **New architecture:** `render_signature()` over all draw inputs; skip when
  equal to the last *completed* paint (`last_render_ok`); cleared before a
  paint; invalidated on `bar_hide()`.
* **Expected benefit:** no shm alloc/paint/commit/recomposite while the bar is
  static (idle GPU wakeups/power). Not hardware-measured here.
* **Source evidence:** `tools/s10plus/a45/nuxel-statusbar.c`.
* **Compatibility:** none; signature covers every draw input (model doc,
  HH:MM, sysfs fallbacks, geometry/scale/landscape).
* **Test evidence:** `tests/smoothageddon/test_statusbar_idle_redraw.py` +
  `pwnage52000`/`pwnage110000`/`pwnage62000`/`pwnage45000`
  statusbar tests — PASS.
* **Remaining physical qualification:** visual parity (minute rollover, state
  change), idle power check.
* **Rollback:** revert `nuxel-statusbar.c` + test.

#### I-3 Reusable Nuxel smoothness performance toolkit — **IMPLEMENTED**
* **Tool:** `tools/performance/nuxel-smooth-sample.py` (read-only sampler +
  comparer). Collects GPU util/frequency, CPU util/frequency, compositor frame
  presentation timing (`/run/nuxel-zc-present.json` → completed, fps, frame-time
  p50/p95/p99, max gap, fence timeouts, failed commits, synchronous
  producers), per-process PSS/RSS + fd counts, fd classes (`dmabuf`/`memfd`),
  thermal, battery, meminfo, transport classification, app first-seen
  timestamps. `--compare baseline candidate` emits delta rows; null = not
  measured (never fabricated). Target guard (`beyond2lte`+`exynos9820`) or
  `--sysroot` fixture.
* **Why:** mission §13 required a reusable toolkit that distinguishes real
  measurements from estimates and identifies real transport type.
* **Test evidence:** `tests/smoothageddon/test_perf_toolkit.py` (fixture
  sysroot: measure, classify DMA-BUF/native-decon, unavailable-not-fabricated,
  compare) — PASS.
* **Remaining:** run on the physical S10+ for baseline/candidate (finisher).
* **Rollback:** delete the tool + test.

#### I-4 DMA-BUF negotiation + buffer-lifecycle regressions — **IMPLEMENTED**
* **Tests (host, no device):** `tests/smoothageddon/test_dmabuf_negotiation_lifecycle.py`
  compiles & runs the real DECON `layout()` validator (accepted RGB formats,
  LINEAR-only modifier, single-plane only, rejected invalid stride/offset/dims,
  non-dmabuf import failure) and the real `dmabuf-alloc.h` pitch/rounding +
  invalid-dim rules. A contract model derived from the production camera ISP
  negotiation (and verified against its source text) covers DmaBuf vs MemFd
  selection, multi-plane, import-failure fallback to MemFd, ownership,
  backpressure, consumer disconnect, producer restart (generation), bounded
  pools, descriptor cleanup.
* **Wired:** `tests/smoothageddon/run-all.sh` + a step in
  `.github/workflows/release-preflight.yml` (PR gate).

#### I-5 Regression/test wiring — **IMPLEMENTED**
* `tests/smoothageddon/run-all.sh`, CI step in `release-preflight.yml`,
  `tests/pwnage44000/run-all.sh` now runs `test_still_thumbnails.py`.

### 3.2 Verified good / preserved (no change)

| Id | Path | Disposition | Reason |
|---|---|---|---|
| A-1 | Camera RAW DMA-BUF export → EGL GR88 import → Panfrost shader → NV12 | **ALREADY-OPTIMAL** / **PRESERVED** | `copy_raw=0`, `upload=0.000ms` (M21 R9 18/18); do not touch working camera path |
| A-2 | Camera ISP → PipeWire `SPA_DATA_DmaBuf` (2-plane linear) | **ALREADY-OPTIMAL** | real descriptors; producer-render-after-dequeue ownership; 36500/36500 @59.4 fps (M21) |
| A-3 | Compositor GLES2 pass on kbase (explicit `EGL_SYNC_FENCE` before unlock) | **ALREADY-OPTIMAL** | fails closed on timeout; `cpu_readbacks == 0` on Home (PERF18W) |
| A-4 | Native DECON output (`S3CFB_WIN_CONFIG`, DPP 2×, retire/release fences) | **ALREADY-OPTIMAL** | no CPU pixel copy; bound to `layout()` + event-driven fences; idle = no frame |
| A-5 | Home DOM status bar (minute cadence, skipped polls when covered) | **ALREADY-OPTIMAL** | previous PERF mission already reduced the 1 s clock timer |
| A-6 | OSD (`nuxel-osd`) unchanged-repaint skip | **ALREADY-OPTIMAL** | `changed = strcmp(json, last_draw) != 0` already present |
| A-7 | Nav dock (`nuxel-navdock`) | **ALREADY-OPTIMAL** | renders on configure only |
| A-8 | Edge-lighting effects (CSS animations, bounded, lifecycle-gated) | **ALREADY-OPTIMAL** | compositor-driven animation, not a JS rAF loop |
| A-9 | Gallery video posters (ffmpeg/mpv/gst cached) | **ALREADY-OPTIMAL** | already cached by path+size+mtime |
| A-10 | `nuxel-graphics-profile` GPU env (GLES, panfrost, `WEBKIT_DMABUF_RENDERER_DISABLE_GBM=1`, GTK3/4 GL selection) | **ALREADY-OPTIMAL** | `fully-accelerated` profile measured; fallback safe |
| A-11 | `nuxel-wl-fb` CPU bridge (NEON 2×, damage coalescing, 1 fps idle) | **FALLBACK-BY-DESIGN** | only used when GPU path fails; not qualified path |

### 3.3 Preserved fallback / compatibility CPU copies (documented, not removed)

| Id | Path | Disposition | Reason |
|---|---|---|---|
| F-1 | Camera ISP MemFd NV12 fallback (CPU demosaic) | **FALLBACK-BY-DESIGN** | GStreamer/GTK/Snapshot cannot import DMA-BUF; explicitly labelled MemFd, not zero-copy |
| F-2 | Camera PWA MJPEG preview over HTTP (jpegenc per frame) | **FALLBACK-BY-DESIGN** | compatibility preview; must not be replaced without re-qualifying the working M21 preview |
| F-3 | `nuxel-wl-fb-ext` external fb1 CPU scale/rotate | **FALLBACK-BY-DESIGN** | external DP path only, not the panel |
| F-4 | `nuxel-wl-fb` CPU screencopy→fb0 bridge | **FALLBACK-BY-DESIGN** | GPU-failure fallback only |
| F-5 | WebKit SHM transport in software-safe profile | **FALLBACK-BY-DESIGN** | recovery when kbase EGL probe fails |

### 3.4 Deferred / out of scope / blocked

| Id | Opportunity | Disposition | Why |
|---|---|---|---|
| D-1 | Gallery audio waveform decode (Python per-bucket loop over whole WAV per request) | **DEFERRED** | medium recurring CPU on audio cells; needs a device measure + careful change; not the top hotspot; flagged for a follow-up |
| D-2 | WebKitGTK 6.0 kbase DMA-BUF patch port (Stremio WebView `EGL_BAD_PARAMETER`) | **DEFERRED / BLOCKED** | requires a multi-hour native ARM64 build of WebKitGTK 6.0; prior mission documented the gap; not a source-only change |
| D-3 | Flatpak Chromium/Electron/Qt/Firefox on kbase GPU | **BLOCKED** | no DRM render node; runtime ABI not kbase-compatible |
| D-4 | Exynos MFC hardware encode/decode | **OUT-OF-SCOPE** | mission forbids; `mfc_fw.bin` absent → `BLOCKED_GUARDED` |
| D-5 | FIMG2D hardware fast-path | **OUT-OF-SCOPE** | mission forbids; kernel panic evidence on rev26 |
| D-6 | Direct DRM/KMS scanout / overlay planes | **BLOCKED** | kernel has no `/dev/dri` (`CONFIG_DRM` unset); requiring a different kernel |
| D-7 | Replace `nuxel-wl-fb` CPU bridge entirely | **BLOCKED** | needs kernel DRM; current native-decon already supersedes it when GPU path is healthy |
| D-8 | Kernel-side udmabuf/DECON changes | **NONE NEEDED** | userspace-only improvements provide equivalent functionality; 0030/0031 already deployed |

---

## 4. Per-format / per-plane negotiation notes (from the audit)

* kbase `zwp_linux_dmabuf_v1` v3 advertises **LINEAR only** — the renderer's
  tiled/SPARSE modifiers are dropped (`wlr_linux_dmabuf_v1_create_with_formats`)
  because kbase BO export is linear; advertising the renderer's tiled modifier
  previously caused import failures/hangs.
* DECON `layout()` accepts exactly `XRGB/ARGB/XBGR/ABGR8888`, 1 plane,
  LINEAR, offset 0, `stride % 4 == 0`, `stride/4 ≤ 65535`, `stride ≥ width*4`,
  `16 ≤ w ≤ 1440`, `16 ≤ h ≤ 3040`.
* PipeWire camera DmaBuf: **one fd, two plane chunks** (mapoffset Y=0,
  UV=pitch*H, pitch 64-B aligned), LINEAR; MemFd plain NV12 fallback when
  the consumer did not offer a modifier (plain NV12 pod).
* Multi-plane buffers are **not** accepted by DECON; never route one there.

---

## 5. Tests run in this mission (offline, host)

| Suite | Result |
|---|---|
| `tests/perf18d` (pytest) | 49 passed, 2 skipped |
| `tests/pwnage44000/test_media_thumbnails.py` | 0 failures |
| `tests/pwnage44000/test_still_thumbnails.py` (new) | 0 failures |
| `tests/pwnage97000/test_integration_contract.py` | PASS |
| `tests/a52/test-camera-frontend.py` | 0 failures |
| `tests/pwnage62000/test_shell_chrome.py` | ALL PASS |
| `tests/pwnage110000/test_phone_ui_fixes.py` | ALL PASS |
| `tests/pwnage52000/test_final_polish_run4.py` | ALL PASS |
| `tests/pwnage45000/test_pwnage45000.py` (after generating `navdock-art.h`) | ALL PASS |
| `tests/pwnage90000/test_release_assets.py` | 0 failures |
| `tests/smoothageddon/run-all.sh` (new) | ALL PASS (3 suites) |
| `tests/pwnage54000/test_app_contracts.py` | 1 **pre-existing** unrelated failure (clock alarm asset) confirmed on clean origin/main |
| `python3 -m py_compile` (touched Python) | OK |
| `node --check pwa/nuxel-apps/photos/js/photos.js` | OK |
| `sh tests/pwnage44000/run-all.sh` (new test line) | new `test_still_thumbnails.py` passes; run-all has pre-existing failures unrelated to this mission (jsdom absent for JS suites; button-fsm/menu-table + app-manifest drift present on clean main) |

Not run: ARM64 native builds (no device/infrastructure here), WebKit/Phoc/wlroots
rebuild (unchanged sources/pins), kernel build (no kernel change needed),
ASan/UBSan runs of device binaries (host only), any hardware benchmark.

---

## 6. Acceptance gates (final)

| Gate | Result |
|---|---|
| GLOBAL_GRAPHICS_AUDIT | COMPLETE |
| CPU_COPY_HOTSPOT_AUDIT | COMPLETE |
| DMABUF_OPTIMIZATIONS | JUSTIFIED — audited; the production DMA-BUF path (kbase `linux-dmabuf` v3 LINEAR table, DECON single-plane LINEAR import, camera RAW EXPBUF→GR88, camera ISP→PipeWire DmaBuf) is already optimal and left unchanged; negotiation/lifecycle regressions added (I-4) |
| MEMFD_OPTIMIZATIONS | JUSTIFIED — audited; MemFd stays the CPU-accessible fallback by design (sealed udmabuf targets, bounded fallback slots, ownership on consumer return); no avoidable MemFd copy identified; never relabelled as DMA-BUF |
| COMPOSITOR_OPTIMIZATIONS | IMPLEMENTED — I-2 top-bar unchanged-repaint skip; native-decon/pass-clock/fence path verified already optimal and unchanged |
| APPLICATION_OPTIMIZATIONS | IMPLEMENTED — I-1 Gallery stills; I-2 statusbar; Home DOM bar/OSD/navdock/edge-lighting verified already optimal |
| MEDIA_OPTIMIZATIONS | JUSTIFIED — camera GPU/DMA-BUF pipeline preserved (M21 R9); MemFd fallback + MJPEG preview kept as explicit compatibility paths; MFC out of scope |
| BUFFER_LIFECYCLE_TESTS | PASS (offline host) |
| PRIVACY_REGRESSIONS | PASS (no privacy surface modified; camera consent untouched) |
| NATIVE_BUILDS | BLOCKED (no aarch64 host/devices; sources unchanged that need rebuild) |
| ARM64_ARTIFACTS | BLOCKED (no aarch64 builder in this environment) |
| PERFORMANCE_TOOLKIT | READY (I-3) |
| PHYSICAL_FINISHER_READY | YES |
| REMOTE_BRANCH_VERIFIED | YES |
| DRAFT_PR_CREATED | YES |
| MFC_IMPLEMENTATION_CHANGED | NO |
| FIMG2D_IMPLEMENTATION_CHANGED | NO |
| HANDSET_ACCESSED | NO |
| PHYSICAL_PERFORMANCE_QUALIFICATION | PENDING |

**Kernel flashing required?** **NO.** Every change is userspace-only
(Gallery thumbnail path, native top bar repaint skip, performance toolkit,
tests/docs). The camera/DECON/udmabuf kernel work already present in main
(0030/0031/0032) is untouched.

**Completion:** offline engineering ≈ 90% (all source-backed userspace items
implemented, tested, documented; remaining is native ARM64 build + on-device
qualification). Total mission completion ≈ 62% (physical performance
qualification is explicitly PENDING and owner/handset-gated).

**BAM-O-METER:** 0.62 / 1.00 (offline engineering fully delivered; physical
finisher ready; no fabricated benchmark).

---

## 7. What is NOT claimed

* No physical performance improvement is claimed from host-only tests.
* No universal zero-copy: MemFd fallback, camera software path, fbdev CPU
  bridge and external fb1 bridge remain CPU copies.
* No kernel-DRM, MFC, FIMG2D or WebKitGTK-6.0 work was done.
* No hardware benchmark number was produced.
