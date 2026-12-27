# SMOOTHAGEDDON — Offline Engineering Ledger

**Mission:** OPERATION SMOOTHAGEDDON — system-wide graphics, rendering,
shared-memory and buffer-transport optimisation for a smooth Nuxel daily driver.
**Target:** Samsung Galaxy S10+ SM-G975F / beyond2lte / Exynos 9820 / Mali-G76 /
native Linux userspace (no Android userspace).
**Branch:** `cs/daily-driver-gpu-zerocopy-dmabuf-memfd` (R2 code checkpoint
`3936463531678f7deb39f998a09e8e75149c955c`; draft PR #146 →
https://github.com/illdynamics/nuxel/pull/146 targeting `main`).
**Baseline verified for R2:** `origin/main` =
`cc058d93d9925d8e612f193e28e65109ab860a8a` (2026-12-27, PR #150), clean
`git merge-tree` against the R2 branch. R1 merge base was
`679daeb3ff9a0e03689d1db96f1559c0c3961659` (PR #145).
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
* **R2 hardening:** unique same-directory temporary files retain `.jpg` so
  ffmpeg performs the first decode and honors EXIF orientation; cached bytes
  must have both JPEG SOI and EOI markers (`valid_jpeg`) or are regenerated;
  striped in-process locks coalesce concurrent decodes; cache directories are
  `0700` and files `0600`; the disposable cache is bounded to 64 MiB and 2048
  entries by default. `storage_thumbnail()` still keeps its `thumbnail: False`
  contract for stills.
* **Compatibility:** ffmpeg/GStreamer decoder present (ffmpeg shipped); no
  decoder → original file; path/symlink validation unchanged; cache 0700/0600
  under `/var/cache/nuxel/thumbnails`.
* **Test evidence:** `tests/pwnage44000/test_still_thumbnails.py` — 35 checks
  PASS (real ffmpeg downscale, cache hit/invalidation, corrupt-cache repair,
  concurrency coalescing, entry/byte bounds, EXIF orientation, malformed media,
  video-helper contract, fallback, path/symlink/traversal refusal, 0600/0700
  modes and API authorization); `test_media_thumbnails.py` — 15 checks PASS.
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
* **New architecture:** `render_signature()` covers the complete raw model,
  HH:MM minute, battery/location/wifi sysfs fallbacks, bar level, geometry,
  scale and landscape; the expensive `iw` fallback is skipped when the model
  supplies `wifi_quality`. `render()` skips allocation/paint/commit only when
  the signature matches the last **completed** paint. Cache invalidation runs
  on hide, surface creation and layer-close recovery; output mode/scale events
  trigger signature-checked renders.
* **Expected benefit:** removes periodic full-bar shm alloc + cairo paint +
  compositor recomposite while the bar is static (idle power, GPU wakeups). Not
  hardware-measured here.
* **Source evidence:** `tools/s10plus/a45/nuxel-statusbar.c`.
* **Test evidence:** `tests/smoothageddon/test_statusbar_idle_redraw.py` compiles
  and runs the real production parser/signature helper under normal and
  ASan/UBSan builds; `tests/smoothageddon/smoke_statusbar_arm64.sh` passes on
  the real aarch64 binary under headless Wayland/pixman (initial paint, static
  skip, state change, resize, scale and 10 s idle timer). This is a protocol/
  lifecycle smoke, not a GPU/kbase qualification.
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
* **Test evidence:** `tests/smoothageddon/test_perf_toolkit.py` — PASS
  (target fixture, GPU/CPU sampling, frame p50/p95/p99, transport
  classification, separate DMA-BUF/MemFd fd classes, PSS/RSS, thermal/battery,
  missing metrics remaining null, percentile helper, comparison, non-fabrication).
* **Remaining:** run on the physical S10+ for baseline/candidate (finisher).
* **Rollback:** delete the tool + test.

#### I-4 DMA-BUF negotiation + buffer-lifecycle regressions — **IMPLEMENTED**
* **Production-code tests (host, no device):**
  `tests/smoothageddon/test_dmabuf_negotiation_lifecycle.py` compiles and runs
  the real DECON `layout()` validator and `dmabuf-alloc.h` allocator, plus the
  extracted real camera `gpu_dmabuf_alloc()` against injected
  ftruncate/fcntl/open/ioctl/mmap failures to prove every descriptor is closed.
  All native harnesses run in normal and ASan/UBSan builds. A separately labelled
  contract model derived from production camera source covers DmaBuf-vs-MemFd
  selection, multi-plane layout, import-failure fallback, ownership,
  backpressure, consumer disconnect, producer restart/generation, bounded pools
  and descriptor cleanup; source assertions pin the cleanup branches.
* **Wired:** `tests/smoothageddon/run-all.sh` + a step in
  `.github/workflows/release-preflight.yml` (PR gate).

#### I-5 Regression/test wiring — **IMPLEMENTED**
* `tests/smoothageddon/run-all.sh` runs statusbar, performance toolkit, DECON/
  camera buffer lifecycle, waveform cache and userspace-packaging tests;
  release-preflight runs this suite plus `test_still_thumbnails.py`;
  `tests/pwnage44000/run-all.sh` also carries the still-thumbnail suite.

#### I-6 Gallery audio waveform cache + privacy gate — **IMPLEMENTED**
* `PwaStore.storage_waveform()` caches successful peak/RMS models in a bounded
  in-process LRU (64 entries by default), keyed by resolved path, device,
  inode, size, mtime_ns and bucket count. Concurrent requests for one key
  coalesce to one PCM decode; errors and files changed mid-decode are not
  cached; callers receive copied arrays so cache state cannot be mutated.
* The HTTP `/api/v1/storage/waveform` route now requires the same bound Gallery
  identity as `/storage/file` and `/storage/thumbnail`; Gallery audio cells use
  `NuxelBridge.bridgeFetch('/storage/waveform…')` rather than an unauthenticated
  direct localhost fetch. No waveform data is written to disk.
* **Evidence:** `tests/smoothageddon/test_gallery_waveform_cache.py` — 13
  checks PASS (real WAV, cache hit/miss, mutation isolation, 8-way concurrency,
  size invalidation, entry bound, malformed input, route/auth/JS contracts).

#### I-7 Isolated aarch64 production build, smoke and checksummed packaging — **IMPLEMENTED**
* `tools/performance/build-smoothageddon-arm64.sh` runs the canonical Fedora 43
  userspace recipe inside an isolated `linux/arm64` container (QEMU user
  emulation, read-only source mount). It builds `nuxel-statusbar`,
  `nuxel-navdock`, `nuxel-osd` and `nuxel-foreign-toplevel`, verifies AArch64
  ELF class/machine, interpreter, NEEDED dependencies, no RPATH/RUNPATH and
  required symbols, then runs the real aarch64 statusbar under headless Wayland
  with `WLR_RENDERER=pixman` (no GPU/kbase claim).
* `tools/performance/package-smoothageddon-userspace.py` emits a deterministic,
  checksummed 5-file artifact (`nuxel-statusbar`, `pwa_store.py`, `api.py`,
  `photos.js`, `nuxel-smooth-sample.py`) with manifest target paths, sources,
  modes and SHA-256s. Final R2 artifact:
  `build/out/smoothageddon-arm64/nuxel-smoothageddon-r2-userspace-arm64.tar.gz`
  (`sha256 5a733078e8646904ef163a11d04b864f5a3a14eb561dbdd79e0cebdbf61b6bc9`, source commit `39364635`). Generated artifacts
  stay untracked; the reproducible commands are in §5.
* Packaging parity also synced `release/s10plus/gpu/nuxel-session.sh` and its
  `gpu-manifest.json`/`SHA256SUMS` entries to the pre-existing canonical
  `tools/s10plus/a45/nuxel-session.sh`; this fixes the stale GPU-release copy
  exposed by `pwnage60000` (44 pass vs 1 baseline failure on clean main) and
  adds no R2 audio/service behavior.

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
| D-2 | Custom WebKitGTK 6.0 kbase DMA-BUF build (Stremio WebView) | **DEFERRED / SUPERSEDED FOR CURRENT POLICY** | The qualified policy pins GNOME Platform 50 to `ca8d07f0` (WebKitGTK 2.54.1, no custom WebKit/EGL override); live prior evidence shows 926 DMA-BUF commits / 651 completed draws / 0 import failures. A custom 2.54.3/GTK4 port has no active consumer, requires the absent buildstreet VM and a multi-hour ~8,926-target ARM build, and the prior patched 2.54.3 run still hit upstream Stremio `messageHandlers.ipc` failure. Do not disable sandboxing or inject undocumented switches. |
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

## 5. R2 commands, evidence and test results

All commands ran in `/x/nuxel-smooth` on Fedora 43 x86_64 with no handset,
device node, `/dev/fb0`, `/dev/video*` or deployment access.

### 5.1 Reproducible native/offline build commands

```sh
# Isolated linux/arm64 Fedora 43 build, ELF checks, aarch64 smoke, packaging
bash tools/performance/build-smoothageddon-arm64.sh
# exit 0 — 4 aarch64 ELFs + 5-file deterministic artifact

# Verify the emitted archive and installed payload modes without deployment
cd build/out/smoothageddon-arm64
sha256sum -c nuxel-smoothageddon-r2-userspace-arm64.tar.gz.sha256
tar -xOf nuxel-smoothageddon-r2-userspace-arm64.tar.gz SHA256SUMS | sha256sum -c -
# exit 0

# Host-only native ASan/UBSan and contract harnesses (executed by run-all)
bash tests/smoothageddon/run-all.sh
```

Build/toolchain evidence: Fedora 43 aarch64, GCC `15.3.1-1.fc43`, Wayland
`1.26.0-1.fc43`, Cairo `1.18.6-1.fc43`, Pango `1.57.1-1.fc43`, GLib
`2.86.5-1.fc43`, Sway `1.11-2.fc43`; all four binaries are ELF64 little-endian
AArch64 EXEC, interpreter `/lib/ld-linux-aarch64.so.1`, no RPATH/RUNPATH and
all `ldd` dependencies resolve. The smoke explicitly uses `WLR_RENDERER=pixman`;
it proves protocol/lifecycle behavior only, never Mali/kbase performance.
Deterministic re-packaging from the same staged tree produced the identical
archive SHA-256 (`cmp` exit 0).

| Validated artifact file | Mode | SHA-256 |
|---|---:|---|
| `nuxel-smoothageddon-r2-userspace-arm64.tar.gz` (155,419 B) | 0644 | `5a733078e8646904ef163a11d04b864f5a3a14eb561dbdd79e0cebdbf61b6bc9` |
| `/usr/lib/nuxel/nuxel-statusbar` (79,944 B ELF64 AArch64) | 0755 | `cdbc77466ac980a3705728ba91ac47379a3097711bc707a3df4009d327efa8d6` |
| `/usr/lib/nuxel/nuxel-bridge/pwa_store.py` (61,167 B) | 0644 | `c13e0d8f440377c623f16378435c915969cf75194d4660e4babb07b287982930` |
| `/usr/lib/nuxel/nuxel-bridge/api.py` (444,270 B) | 0644 | `3bf0aa72dd439706026572e987a0ac66da447215b35548bb6fb16654ad5e0eda` |
| `/usr/share/nuxel/pwa/nuxel-apps/photos/js/photos.js` (30,615 B) | 0644 | `209cc8bd7a8b266c351f3d34c8ca14f478e3eaaeb6a61e553cb995e7feae5d96` |
| `/usr/lib/nuxel/nuxel-smooth-sample.py` (17,634 B) | 0755 | `42769103d07d15e583fbe439e502212f69a6f69cafd188a9757809916621331d` |
| `manifest.json` | 0644 | `1c809ec1841565e4bc135f1d9a2b6b483857f02c4054643f4a8862ea3d90aba6` |

### 5.2 Requested regression matrix

| Command | Result / exit | Disposition |
|---|---|---|
| `bash tests/smoothageddon/run-all.sh` | exit 0 — 5 suites ALL PASS (141 PASS checks) | Mission gate including normal + ASan/UBSan native harnesses |
| `pytest -q -rs tests/perf18d` | exit 0 — 51 passed, 0 skipped | R1's 2 skips were the two Linux-only `/proc/self/fd` `bwrap-compat` assertions; this Linux host ran both |
| `python3 tests/pwnage44000/test_still_thumbnails.py` | exit 0 — 35 checks PASS | Includes cache bounds/concurrency/corruption/EXIF/privacy |
| `python3 tests/pwnage44000/test_media_thumbnails.py` | exit 0 — 15 checks PASS | Video-helper contract preserved |
| `python3 tests/pwnage62000/test_shell_chrome.py` | exit 0 — 35 checks ALL PASS | Packaging/supervisor shell contracts |
| `python3 tests/pwnage45000/test_pwnage45000.py` | exit 0 — 91 checks ALL PASS | Release/UI static gate |
| `python3 tests/pwnage90000/test_release_assets.py` | exit 0 — 59 checks, 0 failures | Version/asset lockstep |
| `python3 tools/s10plus/a43/test-live-payload-release-gate.py` | exit 0 — 840 files, `v0.9.90-beta`, sha256 `52fad09d13a9f9f016749a856d9605edbb969b4a62ab538e6660863ff1a41b3b` | Real package + verify + installed-image source parity |
| `pytest -q -rs tests/pwnage60000` | exit 0 — 44 passed | Stale GPU `nuxel-session.sh` release copy fixed; clean `origin/main` fails this same test |
| `python3 shell/nuxel-camera-portal/test-camera-provider.py` | exit 0 — 10 passed, 4 skipped | Host lacks GStreamer GI; every privacy fail-closed check passes |
| `pytest -q -rs tests/pwnage110000/test_phone_ui_fixes.py` | exit 1 — 17 passed, 1 failed | **Pre-existing baseline** failure; identical on clean `origin/main` |
| `pytest -q -rs tests/pwnage52000/test_final_polish_run4.py` | exit 1 — 2 passed, 5 failed | **Pre-existing baseline** failures; identical on clean `origin/main` (combined 19 pass / 6 fail) |
| `python3 tests/pwnage54000/test_app_contracts.py` | exit 1 — 21 pass, 1 failed | **Pre-existing baseline** clock alarm-asset literal check; identical on clean `origin/main` |
| `bash tests/a52/run-all.sh` | exit 1 — 2 camera agent-policy verb checks | **Pre-existing baseline** mismatch (`camera.roles`, `camera.select-role` in app/policy); identical on clean main; privacy/safety checks pass |
| `python3 -m py_compile ...`; `node --check photos.js`; `bash -n ...`; `git diff --check` | all exit 0 | Syntax/whitespace clean |

CI history: the first R2 run (`52159601770`, head `e9f63244`) failed only
because the Ubuntu runner lacked `wayland-scanner`; `60a554da` added
`pkg-config`/Wayland/Cairo/Pango dev packages to Release preflight and made the
missing-tool path explicit. The rerun `52159864893` passed every step
(3m42s), including the live-payload gate and real statusbar C harness;
Camera offline gates `52159864868` also passed (43s).

R1 erroneously recorded `test_phone_ui_fixes.py` and
`test_final_polish_run4.py` as pass by running them with `python3`; those files
contain pytest functions and no top-level runner. R2 ran them with `pytest`
and proved the failures are unchanged from clean `origin/main` (archived
`cc058d93` checkout). They are not masked or repaired as SMOOTHAGEDDON changes.

Not run / not claimable: physical handset measurements, deployment, kernel or
WebKit rebuild, MFC/FIMG2D, hardware endurance. `perf18d`, native harnesses and
headless Wayland are real host/emulated tests, not GPU performance evidence.

---

## 6. Acceptance gates (R2)

| Gate | Result |
|---|---|
| GLOBAL_GRAPHICS_AUDIT | PASS — stack/buffer audit preserved; current camera revision still `2acd3c8f` |
| CPU_COPY_HOTSPOT_AUDIT | PASS — H5/H7/H8 addressed; fallback copies remain explicit |
| DMABUF_OPTIMIZATIONS | **JUSTIFIED** — production DMA-BUF paths unchanged/already optimal; R2 hardened negotiation, multi-plane rejection, invalid-import and descriptor-cleanup tests |
| MEMFD_OPTIMIZATIONS | **JUSTIFIED** — CPU-accessible fallback by design; ownership/close/error paths verified; never relabelled DMA-BUF |
| MEDIA_OPTIMIZATIONS | **JUSTIFIED** — M21 camera GPU/DMA-BUF pipeline, MemFd fallback and MJPEG compatibility path preserved; no MFC change |
| APPLICATION_OPTIMIZATIONS | **IMPLEMENTED** — cached/bounded 320px stills, corrupt-cache recovery, EXIF orientation, bounded concurrent waveform cache + Gallery auth |
| COMPOSITOR_OPTIMIZATIONS | **IMPLEMENTED** — statusbar signature skip + complete invalidation; native DECON/fence path verified unchanged |
| NATIVE_BUILDS | **PASS** — isolated aarch64 production build of 4 native tools |
| ARM64_ARTIFACTS | **PASS** — deterministic 5-file checksummed artifact, sha256 `5a733078e8646904ef163a11d04b864f5a3a14eb561dbdd79e0cebdbf61b6bc9` |
| USERSPACE_PACKAGING | **PASS** — build/live/rootfs parity, modes, C-source/binary separation, payload gate |
| REGRESSIONS | **PASS for mission gates**; requested baseline suites retain the exact 7 unrelated failures reproduced on clean `origin/main` |
| SKIP_DISPOSITION | **PASS** — `perf18d` 0 skips (51 passed); 4 camera-provider skips are host-only missing GStreamer GI and unrelated to changed code |
| BUFFER_LIFECYCLE | **PASS** — real DECON/allocator/camera helper harnesses + explicitly labelled contract model, normal + ASan/UBSan |
| PRIVACY | **PASS** — thumbnail cache 0700/0600, Gallery/camera/waveform auth ordering, corrupt-cache regeneration, camera fail-closed privacy tests preserved |
| CI | **PASS** — Release preflight `52159864893` (3m42s) and Camera offline gates `52159864868` (43s) passed on `60a554da` |
| TOOLKIT | **PASS** — nulls, percentiles, transport classification, FD/PSS/RSS, thermal/battery, compare validated on fixtures |
| INTEGRATION | **PASS** — five branch families inspected read-only with exact revisions/conflicts recorded in buffer architecture §8 |
| PHYSICAL_FINISHER | **PASS — updated and ready**, including artifact hashes, deploy/rollback and combined checklist |
| REMOTE_PARITY | **PASS** — remote branch advanced to `60a554da` without force; final docs-only delivery commit is pushed after this record and verified against `origin/cs/daily-driver-gpu-zerocopy-dmabuf-memfd` |
| MFC_IMPLEMENTATION_CHANGED | NO |
| FIMG2D_IMPLEMENTATION_CHANGED | NO |
| HANDSET_ACCESSED | NO |
| PHYSICAL_PERFORMANCE_QUALIFICATION | PENDING |

**Kernel flashing required?** **NO.** All R2 changes are userspace-only
(Gallery cache/waveform/privacy, native statusbar, ARM64 build/packaging,
tests/docs). Kernel 0030/0031/0032/0034/0035 work in main is untouched.
**No handset access, deployment, reboot, flashing or production release was
performed.**

**Completion estimate:** offline implementation **96%**, offline qualification
**94%**, overall mission **64%**, **BAM-O-METER 0.64 / 1.00**. The residual is
explicitly: physical handset qualification (PENDING), the 7 pre-existing
baseline test failures outside this mission, and the superseded/no-current-
consumer custom WebKitGTK 6.0 port. No 100% claim is made.

---

## 7. What is NOT claimed

* No physical performance improvement is claimed from host, QEMU or headless
  pixman tests.
* No universal zero-copy: MemFd fallback, camera software fallback, fbdev CPU
  bridge and external fb1 bridge remain CPU copies.
* The aarch64 smoke used headless Wayland + pixman; it does not claim Mali/
  kbase GPU behavior.
* No custom WebKitGTK 6.0 port is claimed built or qualified; the qualified
  Stremio policy remains the pinned GNOME Platform 50 WebKitGTK 2.54.1 runtime
  plus persistent kbase override.
* No kernel DRM, direct scanout, explicit-sync extension, MFC, FIMG2D, kernel
  or sandbox/thermal-policy change was made.
* The pre-existing `pwnage54000`, `phone_ui_fixes`, `final_polish_run4` and
  A52 verb-policy failures on clean main are not claimed fixed.
* No hardware benchmark, deployment or physical acceptance number was produced.
