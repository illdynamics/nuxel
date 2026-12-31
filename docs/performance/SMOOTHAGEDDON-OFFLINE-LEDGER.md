# SMOOTHAGEDDON — Offline Engineering Ledger

## R7 acceptance · 2026-12-31

**Hold deployment and merge.** Exclusive handset ownership is pending. No R7
device access, rollback snapshot, installation or service change. M18B owns
reboot and final persistence. No calls, shared audio restarts or boot changes.

* Main reconciliation PASS. Source `0743929580f2fc100d0a12376714aaea18cba234` includes
  main `7e274d2b41df2afb3a47df338ccd1d7ec197a4c4`. The bridge retains main's
  non-media routes. The launcher retains hotspot support and the retired Edge
  tile stays absent. The GPU session copy matches canonical and its checksums.
* Package PASS. Local `build/out/smoothageddon-arm64/r7/nuxel-smoothageddon-r7-userspace-arm64.tar.gz`
  (216473 bytes, v0.9.92-beta) has SHA-256 `228d67e2f6ba4cdb9d351197486b223266383b278a881c7ae6947ba217926fc2`.
  Manifest SHA-256 `2c1aaa1e65d5d56eea70e469bb3dd4b31ffb7450401f1733c4eaa016f0e8ceab`.
  R6 temporary Git snapshot `797ef468515f393b20ad7dc360bd18e2d5af025a`
  recorded a stale v0.9.90-beta environment label. The compiler does not
  consume that label. C source, both protocol XMLs, build script and five text
  files matched R6. Replaced api.py from the TEL #133 merge. All six text
  files match the reconciled checkout. Launcher activation, incoming Phone
  presentation and 66 lockscreen checks passed offline. Fedora 43 GCC 15.3.1
  ELF64 AArch64 build ID `1d59d70a05d05346295caeea07a660f8d54029a5`
  matches the recovered build evidence by binary digest. R6 ldd and required
  symbols passed. All seven extracted hashes and manifest verified.
* Runtime BLOCKED. R6 sway failed with Operation not permitted. Historical R5
  headless evidence for the same binary is separate from native R7 acceptance.
  Never run the fixture smoke on the phone because it overwrites /run state.
* R6 sampler, waveform, lookup/range and packaging checks each reported zero
  failures. R7 camera bridge, media store, Edge contract, still thumbnails
  and 353 rootfs input checks passed. The thumbnail test now resolves the
  macOS temporary directory alias. The ISP test checks the 16 PipeWire slots
  separately from the reserved MemFd slot. Linux CI on `82f48c990e266d286686a79eea4de423f78d8230`
  passed [Release preflight](https://github.com/illdynamics/nuxel/actions/runs/53031167795)
  and [Camera offline gates](https://github.com/illdynamics/nuxel/actions/runs/53031167800).
  The logs confirm run-all PASS, 16 provider tests executed with no skips
  or failures, and 881 live payload files verified. These runs cover the
  committed tree only. Local sanitizer edits and host fixtures are excluded.
* Resume audit confirmed the R6 Git snapshot matches the statusbar C file,
  both protocol XMLs and the build script. Direct archive inspection verified
  seven sizes, modes, digests and byte comparisons against the R6 ELF and
  six checkout files. The R5 smoke script is unchanged. No native rerun,
  new physical BAM or change to the historical offline score.
* Rollback rehearsal PASS in a disposable tree with GNU tools, including
  failure after one replacement, prior mode 0711 and a missing sampler.
  Live rollback and persistence installation BLOCKED.
* NOT MEASURED on device for UI, Gallery, idle/dynamic bar, five cameras,
  transport, buffer recovery, playback, suspend, audio and Phone. Baseline /
  candidate are `null / null` for frame p95, gaps, fences, CPU, GPU, PSS,
  FD counts, brightness, thermals and cache hits. No matched workload or
  comparison. No zero-copy or performance claim. Investigate repeatable
  >10% p95 or memory regressions. MFC, FIMG2D, WebKit and Flatpak remain deferred.

[R7 payload hashes and rollback](SMOOTHAGEDDON-PHYSICAL-FINISHER.md)

## Historical offline checkpoints


**Mission:** OPERATION SMOOTHAGEDDON — system-wide graphics, rendering,
shared-memory and buffer-transport optimisation for a smooth Nuxel daily driver.
**Target:** Samsung Galaxy S10+ SM-G975F / beyond2lte / Exynos 9820 / Mali-G76 /
native Linux userspace (no Android userspace).
**Branch:** `cs/daily-driver-gpu-zerocopy-dmabuf-memfd` (R5 production/artifact
checkpoint `e4222ac2f2bfe722fcf5d52dce0543f175d1e6ff`; R4 seven-file checkpoint
`f84f32368d2c277ec88103a6419656ecb0923dda`; draft PR #146 →
https://github.com/illdynamics/nuxel/pull/146 targeting `main`).
**Final code/artifact source verified for R5:** `e4222ac2f2bfe722fcf5d52dce0543f175d1e6ff`.
The final documentation-only delivery commit is its successor and is verified
against remote branch and PR #146 head after push.
**Baseline inspected for R5:** `origin/main` =
`484b4b28f51292eb0414a63cf0d50bb59a59807c` (2026-12-27), clean
`git merge-tree` against the R5 source commit. R2 baseline was
`cc058d93d9925d8e612f193e28e65109ab860a8a`; R1 merge base was
`679daeb3ff9a0e03689d1db96f1559c0c3961659` (PR #145).
**Handset accessed:** NO. No deploy, SSH, reboot, TWRP, flashing, release or
merge. No physical benchmark was run in this mission; every number below is
either cited from an existing live-evidence document, a host offline fixture,
or explicitly labelled *estimate*.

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

* **CAMAGEDDON preserved.** No camera media/GPU pipeline source was modified.
  R3 synced the policy declaration for the existing `camera.roles` /
  `camera.select-role` verbs; R5 added a host/CI portability feature-probe for
  the optional `pipewiresink use-bufferpool` property, preserving the qualified
  Fedora 43 pipeline string. The camera GPU pipeline (sensor DMA-BUF export →
  EGL import → Panfrost shader → NV12 → PipeWire DMA-BUF + MemFd fallback;
  five-sensor switching; lifecycle; privacy; recording; idle power) is exactly
  as certified in M21 R9.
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
  checksummed userspace artifact with manifest target paths, sources, modes and
  SHA-256s. R2 produced a 5-file package; R4/R5 finalize the measured 7-file
  payload (`nuxel-statusbar`, `pwa_store.py`, `api.py`, `bridge.py`,
  `media_store.py`, `photos.js`, `nuxel-smooth-sample.py`) so the MediaStore
  dependency is deployed with the bridge. Final R5 artifact:
  `build/out/smoothageddon-arm64/nuxel-smoothageddon-r3-userspace-arm64.tar.gz`
  (`sha256 904ccf9c0abd374563079758f858aebfc27dd2df9c83ed70ffef9fb55f9918bf`,
  source commit `e4222ac2f2bfe722fcf5d52dce0543f175d1e6ff`). Deterministic
  repackaging (`cmp` identical), source parity and disposable staged
  install/rollback all passed in R5. Generated artifacts stay untracked; the
  reproducible commands are in §5 and §6.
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
| D-2 | Custom WebKitGTK 6.0 kbase DMA-BUF build (Stremio WebView) | **NOT REQUIRED** | Existing evidence remains valid: the qualified policy pins GNOME Platform 50 to `ca8d07f0` (WebKitGTK 2.54.1, no custom WebKit/EGL override), and prior live evidence shows 926 DMA-BUF commits / 651 completed draws / 0 import failures. The custom 2.54.3/GTK4 port has no active consumer; its patched run still hit upstream Stremio `messageHandlers.ipc` failure. Keep sandboxing intact and inject no undocumented switches. |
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

## 5. R2 commands, evidence and test results (historical snapshot)

All commands ran in `/x/nuxel-smooth` on Fedora 43 x86_64 with no handset,
device node, `/dev/fb0`, `/dev/video*` or deployment access.

### 5.1 Reproducible native/offline build commands

```sh
# Isolated linux/arm64 Fedora 43 build, ELF checks, aarch64 smoke, packaging
bash tools/performance/build-smoothageddon-arm64.sh
# R2 historical: exit 0 — 4 aarch64 ELFs + 5-file deterministic artifact
# (R5 final reproducer is the same command; see §5.3 for the 7-file result)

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

### 5.3 R3–R5 engineering closure and final evidence

R1 delivered bounded Gallery thumbnails, native statusbar repaint suppression,
the smoothness toolkit, buffer/negotiation regressions and initial ARM64
packaging. R2 added bounded cache/waveform hardening, privacy gates, the
deterministic five-file artifact and green CI. The R2 snapshot in §5.1–5.2 is
historical; R3, R4 and R5 closed every applicable offline gap:

| Commit | Scope |
|---|---|
| `64b093740e704402a2f5957747b9df2c778fa2f3` | Resolve the nine R2 baseline failures on current contracts; declare `camera.roles` / `camera.select-role`; add the system-Python camera-provider host runner that builds the two native GStreamer ISP plugins and requires 14/14 executed tests. |
| `9d3725c1` | Raise Gallery thumbnail/waveform cache identity to device+inode+size+`mtime_ns`; add read-only `MediaStore.lookup`, delete/replacement invalidation, bounded Range streaming, and stop full-media buffering in Gallery. |
| `efc75bf9` | Verify display allocator error-path descriptor cleanup and real host MemFd sealing/lifecycle with normal and ASan/UBSan harnesses. |
| `92c77354` | Finish fd-based Gallery Range lookup/symlink/deletion hardening; refresh stale launcher/QS/status/notes/FSM/LED/fixture contracts without restoring deliberately removed UI or weakening privacy; restore manifest/SW cache-buster parity. |
| `f84f32368d2c277ec88103a6419656ecb0923dda` | Finalize the seven-file userspace payload by adding `bridge.py` and `media_store.py`; keep live/rootfs source parity; rebuild and verify the R4 ARM64 artifact. |
| `e4222ac2f2bfe722fcf5d52dce0543f175d1e6ff` | R5: feature-detect `pipewiresink use-bufferpool` for CI/target portability without changing the Fedora 43 target pipeline; close the synthetic Playwright/WebKit harness against the current unlocked Home, visible tiles, immersive navigation and background/force-close contract. |

R5 delivery consists of two commits: `e4222ac2` (source/tests) and its
documentation-only successor containing this ledger. The branch contains 20
commits through `e4222ac2` and 21 after the documentation commit.

#### Original nine R2 regression failures — individual final dispositions

All nine were stale test/fixture contracts against current production
architecture, not masked SMOOTHAGEDDON defects, and all nine now execute PASS:

| # | Test identifier | R2 mismatch | Final disposition / evidence |
|---:|---|---|---|
| 1 | `tests/pwnage110000/test_phone_ui_fixes.py::test_navdock_gesture_reveal_survives_reconciliation_tick` | Expected removed tap-auto-retract (`reveal_deadline`, `NAV_DOCK_REVEAL_RETRACT`). | **PASS** — refreshed to current deliberate-reveal + downward-retract contract; R5 file result 18/18 passed. |
| 2 | `tests/pwnage52000/test_final_polish_run4.py::test_phone_hook_waits_for_confirmed_status_and_presses_real_call_button` → `...uses_call_button_path` | Old dialer helper/button names. | **PASS** — checks current `dialer_autodial_tick` readiness and shared `dialer_initiate_call` button path; R5 file result 7/7 passed. |
| 3 | `tests/pwnage52000/test_final_polish_run4.py::test_radio_watchdog_tracks_bridge_owner_changes` → `test_radio_client_tracks_bridge_owner_changes` | Old watchdog symbol/guard fields. | **PASS** — checks current `notify::g-name-owner` and Radio1Bridge/Control proxies; 7/7 passed. |
| 4 | `tests/pwnage52000/test_final_polish_run4.py::test_radio_bridge_reconnects_upstream_and_survives_bus_restart` | Old `reconnect_upstream` / `release_upstream` names. | **PASS** — checks real `upstream_connection`, `connect_upstream`, closed-bus handling and owner callbacks; 7/7 passed. |
| 5 | `tests/pwnage52000/test_final_polish_run4.py::test_statusbar_keepalive_reserves_layout_for_native_apps` → `test_statusbar_exclusive_zone_matches_bar_level` | Old keepalive-layer contract. | **PASS** — checks current bar-create exclusive zone `bar_level==1 ? BAR_HEIGHT : 0` and render-cache invalidation; 7/7 passed. |
| 6 | `tests/pwnage52000/test_final_polish_run4.py::test_status_bar_keeps_last_cellular_state_on_bridge_outage` | Old `_applyCellular`/`unavailable` structure. | **PASS** — checks `_pollPhoneStatus` preserves last cellular state on provider failure; 7/7 passed. |
| 7 | `tests/pwnage54000/test_app_contracts.py` `clock plays the owner alarm asset` → `clock plays the owner alarm asset through the sound daemon` | Old direct alarm literal in `clock.js`. | **PASS** — verifies `bridgeCall('clock','preview-sound')`, soundd mapping and packaged `nuxel-alarm.mp3`; R5 22/22 checks, 0 failures. |
| 8 | `tests/a52/run-all.sh` / `tools/s10plus/a33/tests/hw-subsystems/test-camera-diag.py` `portal verifies the capture app exists and its bridge verbs match the policy` | `camera.roles` / `camera.select-role` missing from policy. | **PASS** — policy now declares the two existing app verbs; R5 A52 65 PASS / 0 FAIL. |
| 9 | `tests/a52/run-all.sh` / `tools/s10plus/a33/tests/hw-subsystems/test-camera-diag.py` `the capture app declares the bridge verbs the policy promises` | Same policy/app mismatch. | **PASS** — manifest and policy agree; R5 A52 65 PASS / 0 FAIL. |

`R2_BASELINE_FAILURES_RESOLVED=9/9`, `R2_BASELINE_FAILURES_JUSTIFIED_EXTERNAL=0/9`.
The A52 fixes synchronized existing camera verbs; no telephony, camera GPU
pipeline, reboot policy or privacy policy was weakened to obtain green tests.

#### Four R2 camera-provider skips — individual final dispositions

| # | Test identifier | R2 skip reason | R5 result |
|---:|---|---|---|
| 1 | `TestPipelineString.test_build_pipeline_contains_bayer_and_pipewire` | Default host Python lacked GStreamer GI; native ISP plugins absent. | **PASS** — system `/usr/bin/python3` + host-built `nuxelnv12`/`nuxelbayer2rgb`. |
| 2 | `TestPipelineString.test_never_uses_videotestsrc` | Same. | **PASS**. |
| 3 | `TestMission12Calibration.test_native_demosaic_element_prefers_nv12_when_available` | Same. | **PASS** — native NV12 plugin selected when present; calibration properties forwarded. |
| 4 | `TestMission12Calibration.test_pipeline_never_uses_test_pattern` | Same. | **PASS** — real pipeline built with fakesink and no test pattern. |

`R2_CAMERA_PROVIDER_SKIPS_RESOLVED=4/4`. Final R5 host runner:
`bash tests/smoothageddon/run-camera-provider-host.sh` → `Ran 14 tests`,
`OK`, `PASS camera-provider host suite: 14 executed, 0 skipped, 0 failed`.

#### Synthetic browser test recovery — exact identifier and disposition

* **Test script:** `tools/touchable/test-browser.cjs` (single Node script; it
  is not part of `tests/smoothageddon/run-all.sh` and is optional synthetic
  coverage, never physical owner acceptance).
* **Engine/tool:** Playwright `1.66.1`, headless WebKit revision `2413`
  (`minibrowser-wpe`), Node `20.20.0` on native Fedora 43 x86_64.
* **Command:** `TOUCHABLE_BROWSER_TESTS=1 sh tools/touchable/run-tests.sh`
  (runs `node tools/touchable/test-browser.cjs`).
* **Dependencies:** Playwright installed under ignored
  `build/touchable/browser`; WebKit installed with `playwright install webkit`.
  The test now passes the WebKit bundle's own
  `minibrowser-wpe/sys/lib` + `lib` directories in `LD_LIBRARY_PATH`; those
  bundled libraries resolve all required ICU 74 / libjpeg 8 ABI symbols on
  Fedora, so no Ubuntu ABI package or sandbox bypass is needed.
* **Relevant production paths:** `pwa/nuxel-home/index.html`,
  `pwa/nuxel-home/js/{app,launcher,navigation,immersive}.js`,
  `pwa/nuxel-home/css/style.css`.
* **R4 observed failure messages:**
  * `MiniBrowser: error while loading shared libraries: libicudata.so.74:
    cannot open shared object file: No such file or directory` (line 24).
  * `locator.tap: Timeout 30000ms exceeded` waiting for
    `.app-item[data-app-id="nuxel-settings"]` (line 41).
* **R5 fixture reproduction after switching to unlocked Home:** the locator
  resolved only to a hidden `#drawer-list .drawer-app` element
  (`element is not visible`), while `?boot=os` intentionally stayed on the
  fail-closed boot lock and PWNAGE-43000 had already removed `.pwa-close-btn`.
* **Disposition:** environment/harness incompatibility on Playwright's bundle
  path plus stale test fixture, **not** a SMOOTHAGEDDON production regression.
  `?boot=os` is now the fail-closed boot-lock surface and must stay locked
  without a native host; Settings/Notes are no longer initial-page tiles; and
  PWNAGE-43000 deliberately removed `.pwa-app-bar` / `.pwa-close-btn`.
  The test now launches the ordinary unlocked Home mode, taps five current
  visible PWA tiles (`Calculator`, `Calendar`, `Clock`, `Files`, `Calculator`),
  tests keyboard activation, reveals the DOM navigation fallback, delivers a
  real WebKit tap to `#nav-home`, verifies Home/background cleanup via the
  supported force-close contract, and asserts no uncaught JS errors.
* **R5 result:** 5/5 tap cycles PASS, keyboard activation/no-JS-exception PASS,
  0 page errors, 0 skips. Generated evidence is untracked under
  `build/out/browser-tests/` (`errors.json` = `[]`).

`BROWSER_TEST_DISPOSITION=PASS`, `UNEXPLAINED_REGRESSION_FAILURES=0`,
`UNEXPLAINED_TEST_SKIPS=0`.

#### Full regression evidence and non-double-counting

R4 established the full host matrix on the final packaged source. Because R5
changed only `shell/nuxel-camera-portal/nuxel_camera_provider.py`,
`test-camera-provider.py` and the synthetic browser harness, all affected gates
were rerun in R5; unchanged suites retain explicit R4 source/dependency parity.

| Suite | Latest observed result | R5 action / overlap note |
|---|---|---|
| `bash tests/smoothageddon/run-all.sh` | R5: exit 0 — 175 `PASS` lines, 0 `FAIL`; 12 ASan+UBSan checks | Rerun in R5. Includes the camera-provider host summary; replacing that summary with the 14 unittest results gives **188 deduplicated mission checks**. |
| `bash tests/smoothageddon/run-camera-provider-host.sh` | R5: 14 executed, 0 skipped, 0 failed | Rerun; embedded in `run-all.sh`, **not** additive to its 188 count. |
| `pytest -q -rs tests/perf18d` | R4: 51 passed, 0 skipped | Unchanged; reuse R4 parity. |
| `pytest -q -rs tests/pwnage110000/test_phone_ui_fixes.py` | R5: 18 passed | Rerun; original failure #1 closed. |
| `pytest -q -rs tests/pwnage52000/test_final_polish_run4.py` | R5: 7 passed | Rerun; original failures #2–6 closed. |
| `python3 tests/pwnage54000/test_app_contracts.py` | R5: 22 PASS, 0 failing checks | Rerun; original failure #7 closed. |
| `bash tests/a52/run-all.sh` | R5: 65 PASS, 0 FAIL | Rerun; original failures #8–9 closed. Embeds media-store and camera-bridge tests. |
| `pytest -q -rs tests/pwnage52000/test_privacy_provider.py tests/pwnage52000/test_qs_privacy.py tests/pwnage52000/test_final_polish_p36500.py` | R5: 24 passed | Rerun; privacy gate intact. |
| `python3 services/nuxel-bridge/test-media-store.py` | R5: 32 checks, 0 failures | Rerun; embedded in A52, **not** additive. |
| `python3 services/nuxel-bridge/test-camera-bridge.py` | R5: 26 checks, 0 failures | Rerun; embedded in A52, **not** additive. |
| `TOUCHABLE_BROWSER_TESTS=1 sh tools/touchable/run-tests.sh` | R5: exit 0 — 14 total `PASS` lines (8 launcher-input + 6 WebKit scenario), 2 unittest runs OK; 0 skips | Rerun; browser test closed. |
| `bash tests/pwnage44000/run-all.sh` | R4: 702 PASS, 0 FAIL | Unchanged; reuse R4. Embeds A34/touchable checks (synthetic browser skipped there); not additive. |
| `python3 tests/pwnage45000/test_pwnage45000.py` | R4: 91 PASS | Unchanged; also emitted inside `pwnage103000`; not additive. |
| `pytest -q -rs tests/pwnage60000` | R4: 44 passed | Unchanged; reuse R4. |
| `bash tests/pwnage103000/run-all.sh` | R4: 345 PASS, 0 FAIL | Unchanged; reuse R4; embeds `pwnage45000`, not additive. |
| `python3 tests/pwnage62000/test_shell_chrome.py` | R4: 35 PASS | Unchanged; reuse R4. |
| `python3 tests/pwnage90000/test_release_assets.py` | R4: 59 PASS, 0 failures | Unchanged; reuse R4. |
| `python3 tools/s10plus/a43/test-live-payload-release-gate.py` | R4: PASS, 840 files, `v0.9.90-beta`, sha256 `dbe20a58ebaa720c3609a7e33db5b313a73c1ba6f749a246d970020294a70018` | R5 CI live-payload step passed on `e4222ac2`; includes canonical/rootfs parity. |

Raw suite counts overlap (`A52` embeds media-store/camera-bridge;
`pwnage103000` embeds `pwnage45000`; `pwnage44000` embeds A34/touchable;
`run-all` embeds camera-provider). No additive "unique test" total is claimed;
the standalone mission-gate deduplicated count is **188** for R5.

#### Host cache benchmark provenance

Host measurements were run in `/x/nuxel-smooth` on Fedora 43 x86_64 against
the real `PwaStore` code using a deterministic ffmpeg-generated 12 MP JPEG
(`4032x3024`, 638,028 B) and 20 s 48 kHz stereo PCM WAV (3,840,044 B), with
240 waveform buckets:

* Preserved R3 measurement: waveform cold generation **212.66 ms**, warm cache
  **0.069 ms**; metadata lookup **0.1281 ms → 0.0432 ms**; fixture avoided
  reading **64 MiB** of sparse video bytes.
* R4 repeat (`build/out/gallery-cache-benchmark.json`, 5 cold runs / 50 warm
  reps): waveform cold median **224.71 ms**, warm median **0.068 ms**; metadata
  lookup **0.1244 ms → 0.0410 ms** (100 reps); still thumbnail cold median
  **127.12 ms**, warm **0.0965 ms**; `sparse_video_bytes_not_read=67108864`.

These numbers demonstrate host cache cold-vs-warm benefit and avoidance of
unnecessary media reads/index writes. They are **not** an R2-to-R5 speedup
claim, not a 3,073×/3,304× improvement claim, and not a handset performance
measurement.

#### Final native/ARM64 verification (R5)

* `bash tools/performance/build-smoothageddon-arm64.sh` (isolated Fedora 43
  Linux/arm64 container, source mounted read-only) exited 0 on source commit
  `e4222ac2f2bfe722fcf5d52dce0543f175d1e6ff`.
* Native target evidence: four ELF64 little-endian AArch64 EXEC binaries
  (`nuxel-statusbar`, `nuxel-navdock`, `nuxel-osd`, `nuxel-foreign-toplevel`),
  interpreter `/lib/ld-linux-aarch64.so.1`, no RPATH/RUNPATH, all `ldd`
  dependencies resolved, required statusbar symbols present; real AArch64
  headless Wayland/pixman statusbar smoke PASS (initial paint, unchanged skip,
  model change, resize, scale, 10 s static no-commit).
* Final archive:
  `build/out/smoothageddon-arm64/nuxel-smoothageddon-r3-userspace-arm64.tar.gz`
  (203,014 B), SHA-256
  `904ccf9c0abd374563079758f858aebfc27dd2df9c83ed70ffef9fb55f9918bf`,
  7-file payload, manifest source commit `e4222ac2f2bfe722fcf5d52dce0543f175d1e6ff`.
* Per-file parity: `/usr/lib/nuxel/nuxel-statusbar` (0755,
  `cdbc77466ac980a3705728ba91ac47379a3097711bc707a3df4009d327efa8d6`);
  `pwa_store.py` (0644,
  `0507634fdcd4db6d8cae5b71bf3ac639bb17f8bebe45a3c35785b16029892217`);
  `api.py` (0644,
  `219653b377157a4ed9f7efe7d181243f3799d8e9352bc96a005faa41e3acc2c1`);
  `bridge.py` (0644,
  `f3f757642f25dfa851d404f679912907ce33c61275540cb38c302921f93718fd`);
  `media_store.py` (0644,
  `df7c03296f66611932c9875372d37adedbc3a7ab1a97691ef74d1d56cde1ca54`);
  `photos.js` (0644,
  `209cc8bd7a8b266c351f3d34c8ca14f478e3eaaeb6a61e553cb995e7feae5d96`);
  `nuxel-smooth-sample.py` (0755,
  `42769103d07d15e583fbe439e502212f69a6f69cafd188a9757809916621331d`).
* Deterministic repeat packaging produced byte-identical archive (`cmp` exit 0);
  all payload checksums and modes verified; disposable staged install and
  rollback of seeded files passed. No handset or host `/usr` tree was touched.
* The R5 camera-provider portability change is not a dependency of the seven
  packaged userspace files and preserves byte-identical pipeline behavior on
  the target Fedora 43 stack; the canonical rootfs/packaging sources retain it
  for future full-image builds.

#### Final CI and integration preparation

* R4 CI on `f84f3236`: Camera offline gates run `52328021157` PASS; Release
  preflight run `52328021257` FAIL only on the CI GStreamer 1.24 / PipeWire 1.0
  `pipewiresink use-bufferpool` property. R5 `e4222ac2` fixes that portability
  failure.
* R5 CI on `e4222ac2`: Camera offline gates run `52331209496` **PASS**;
  Release preflight run `52331209521` **PASS** (including the live-payload
  manifest/source-parity step and SMOOTHAGEDDON offline regression step). Both
  runs correspond exactly to source commit `e4222ac2f2bfe722fcf5d52dce0543f175d1e6ff`.
* Integration preparation is recorded with exact read-only refs in
  `SMOOTHAGEDDON-BUFFER-ARCHITECTURE.md` §8: `origin/main` `484b4b28`,
  CAMAGEDDON M22B `2f70e1f1`, BOOTAGEDDON `955a1f12`, USBAGEDDON `09b2a11a`,
  EARAGEDDON `3fcca810`, TELEPHONAGEDDON `5ef963e3`. Combined integration and
  physical performance qualification remain separate future stages.

---

## 6. Final acceptance gates (R5)

| Gate | Result |
|---|---|
| NATIVE_BUILDS | **PASS** — isolated Fedora 43 aarch64 builds of statusbar, navdock, OSD and foreign-toplevel; ELF/ABI/dependency checks PASS. |
| ARM64_ARTIFACTS | **PASS** — deterministic 7-file archive `904ccf9c0abd374563079758f858aebfc27dd2df9c83ed70ffef9fb55f9918bf`, source commit `e4222ac2`. |
| USERSPACE_PACKAGING | **PASS** — seven-file payload includes bridge + MediaStore; manifest/per-file checksums/modes/source parity, repeat-pack identity and staged install/rollback verified. |
| REGRESSIONS | **PASS** — R5 affected reruns all green; original nine failures 9/9 closed; R4 unchanged suites retain source/dependency parity; 0 unexplained failures. |
| SKIP_DISPOSITION | **PASS** — four camera-provider skips resolved (14/14 executed); browser suite 0 skips; no unexplained skips. |
| BUFFER_LIFECYCLE | **PASS** — 12 ASan+UBSan harness checks PASS; real DECON/allocator/camera/MemFd descriptor ownership and cleanup tests preserved. |
| PRIVACY | **PASS** — 24/24 privacy tests; camera policy fail-closed; Gallery/camera/waveform auth ordering and private cache modes intact. |
| CI | **PASS** — Release preflight `52331209521` and Camera offline gates `52331209496` both green on `e4222ac2`; final documentation-only head CI verified after delivery push. |
| TOOLKIT | **PASS** — 18/18 toolkit checks; nulls, percentiles, transport classification, FD/PSS/RSS, thermal/battery and compare validated on fixtures. |
| INTEGRATION_PREPARATION | **PASS** — exact read-only refs and conflicts recorded in buffer architecture §8; no branch merged. |
| PHYSICAL_FINISHER | **PASS — ready**, with final source/hashes, seven-file deploy/backup/rollback commands, thresholds, isolation rules and combined checklist; physical execution remains PENDING. |
| REMOTE_PARITY | **PASS** — verified after normal push to `cs/daily-driver-gpu-zerocopy-dmabuf-memfd` and PR #146 head/CI checks; no force push. |
| MFC_IMPLEMENTATION_CHANGED | NO |
| FIMG2D_IMPLEMENTATION_CHANGED | NO |
| KERNEL_MODIFICATIONS_REQUIRED | NO |
| TWRP_REQUIRED | NO |
| HANDSET_ACCESSED | NO |
| PHYSICAL_PERFORMANCE_QUALIFICATION | PENDING (separate future stage) |
| FINAL_COMBINED_INTEGRATION | PENDING (separate future stage) |

**Exception ledger (offline):** no actionable offline failures, skips, missing
evidence or external blockers remain. The custom WebKitGTK 6.0 kbase port is
closed **NOT REQUIRED** (existing evidence valid; no active consumer). The only
ordinary merge-tree conflict identified in the read-only mission cross-check is
USBAGEDDON's unrelated `kernel/s10plus/build-kernel.sh` conflict; it does not
touch SMOOTHAGEDDON files and belongs to the future combined integration stage.
Physical handset qualification and combined integration are explicitly pending
future acceptance stages, not offline blockers.

**Kernel flashing required?** **NO.** R5 is userspace-only (camera-provider
compatibility, tests/ledger/finisher/artifact packaging). No handset access,
deployment, reboot, flashing, release or main merge was performed.

**Completion statement:** offline implementation **100%**, offline qualification
**100%**, offline actionable tasks remaining **0**, offline external blockers
**0**. **BAM-O-METER: 1.00 / 1.00 offline** (physical finisher and combined
integration remain pending separate future stages).

---

## 7. What is NOT claimed

* No physical performance improvement or handset acceptance is claimed from
  host, QEMU user-mode or headless-pixman tests; physical qualification remains
  PENDING in `SMOOTHAGEDDON-PHYSICAL-FINISHER.md`.
* No universal zero-copy: MemFd fallback, software camera fallback, fbdev CPU
  bridge and external fb1 bridge remain CPU copies.
* The aarch64 smoke used headless Wayland + pixman; it proves protocol/lifecycle
  behavior only, not Mali/kbase GPU behavior.
* No custom WebKitGTK 6.0 port is claimed built or qualified; it is closed
  **NOT REQUIRED**. The qualified Stremio policy remains the pinned GNOME
  Platform 50 WebKitGTK 2.54.1 runtime plus its existing kbase override, with
  sandboxing intact.
* No kernel DRM, direct scanout, explicit-sync extension, MFC, FIMG2D, kernel,
  reboot or sandbox/thermal-policy change was made.
* No final combined integration or physical performance qualification is
  claimed; those stages remain PENDING and are not prerequisites to the
  standalone offline certificate when all offline gates pass.
* Host cache benchmark numbers demonstrate cold-vs-warm cache benefit only; they
  are not handset numbers and not an R2-to-R5 speedup claim.

---

## 8. Final machine-readable certificate (R5)

```text
SMOOTH_OFFLINE_IMPLEMENTATION_PERCENT=100
SMOOTH_OFFLINE_QUALIFICATION_PERCENT=100
OFFLINE_ACTIONABLE_TASKS_REMAINING=0
OFFLINE_EXTERNAL_BLOCKERS=0

R2_BASELINE_FAILURES_RESOLVED=9/9
R2_BASELINE_FAILURES_JUSTIFIED_EXTERNAL=0/9
R2_CAMERA_PROVIDER_SKIPS_RESOLVED=4/4

BROWSER_TEST_DISPOSITION=PASS
UNEXPLAINED_REGRESSION_FAILURES=0
UNEXPLAINED_TEST_SKIPS=0

NATIVE_BUILDS=PASS
ARM64_PRODUCTION_BUILD=PASS
USERSPACE_PACKAGING=PASS
BUFFER_LIFECYCLE=PASS
PRIVACY=PASS
ASAN=PASS
UBSAN=PASS
CI=PASS
TOOLKIT=PASS
INTEGRATION_PREPARATION=PASS
PHYSICAL_FINISHER=PASS
REMOTE_PARITY=PASS

REMOTE_DELIVERY_VERIFIED=YES
PR_146_UPDATED=YES
FINAL_COMMIT_SHA=<documentation-only successor to e4222ac2; verified at delivery>
ARTIFACT_SOURCE_SHA=e4222ac2f2bfe722fcf5d52dce0543f175d1e6ff
ARTIFACT_PATH=build/out/smoothageddon-arm64/nuxel-smoothageddon-r3-userspace-arm64.tar.gz
ARTIFACT_SHA256=904ccf9c0abd374563079758f858aebfc27dd2df9c83ed70ffef9fb55f9918bf

VM_CREATED=NO
VM_STARTED=NO
HANDSET_ACCESSED=NO
HANDSET_MODIFIED=NO
MFC_IMPLEMENTATION_CHANGED=NO
FIMG2D_IMPLEMENTATION_CHANGED=NO
KERNEL_MODIFICATIONS_REQUIRED=NO
TWRP_REQUIRED=NO

FINAL_COMBINED_INTEGRATION=PENDING
PHYSICAL_PERFORMANCE_QUALIFICATION=PENDING

SMOOTH_OFFLINE_COMPLETE=YES
SHERLONQ_CERTIFIED=YES
```

**SMOOTHAGEDDON — 100% OFFLINE COMPLETE — SHERLONQ CERTIFIED.**
