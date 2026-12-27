# SMOOTHAGEDDON — Buffer & Transport Architecture (S10+ / beyond2lte)

**Evaluated revision:** R1 merge base `origin/main` @
`679daeb3ff9a0e03689d1db96f1559c0c3961659`; R2 revalidated against current
`origin/main` @ `cc058d93d9925d8e612f193e28e65109ab860a8a` (2026-12-27, PR #150).
R2 code checkpoint: `3936463531678f7deb39f998a09e8e75149c955c`; branch
`cs/daily-driver-gpu-zerocopy-dmabuf-memfd`, draft PR #146.
**Target:** Samsung Galaxy S10+ SM-G975F / beyond2lte / Exynos 9820 / Mali-G76 MP12 /
native Linux (no Android userspace).
**Handset accessed:** NO. Everything here is derived from source + existing live
evidence documents; no new device measurement was made in this mission.

This is the single reference for how buffers move through the Nuxel daily
driver. It records the actual installed stack capabilities, the real
DMA-BUF / MemFd interop points, where the CPU still copies, and what was
changed. It deliberately does **not** claim universal zero-copy: the vendor
kernel has no DRM render node and the camera driver still exposes VB2 MMAP only.

---

## 1. Actual graphics stack (versions & capabilities)

| Layer | Component | Version / capability (from source + prior live evidence) |
|---|---|---|
| Kernel GPU | ARM Mali kbase (Exynos 9820), `drivers/gpu/arm` on the 4.14.253 downstream tree | `/dev/mali0` only; **no `/dev/dri`** (`CONFIG_DRM` unset); `CONFIG_UDMABUF` backported → `/dev/udmabuf` |
| Mesa | Panfrost on kbase, `libgallium_dri.so` + `libEGL_mesa.so` | Mesa 26.3.0-devel (git a5010bb447), GLES 3.2, renderer `Mali-G76 MC12 (Panfrost)`; `EGL_EXT_image_dma_buf_import` + `_modifiers`; `EGL_MESA_image_dma_buf_export` enabled by the kbase WSI patch (`caps->dmabuf = IMPORT|EXPORT`) — export-backed by linear udmabuf |
| EGL WSI | `tools/s10plus/a67/mesa-kbase-wayland-wsi.patch` | kbase WSI exports linear udmabuf DMA-BUFs via `kbase_kmod_bo_export_fd`; GBM is disabled for kbase (`WEBKIT_DMABUF_RENDERER_DISABLE_GBM=1`) |
| GBM | none on kbase | no DRM render node → no GBM device; `libgbm` is present for DRM hosts but unused; surfaceless EGL (`EGL_PLATFORM_SURFACELESS_MESA`) opens `MESA_KBASE_NODE=/dev/mali0` |
| DMA-BUF heaps / udmabuf | `/dev/udmabuf` + `memfd_create(MFD_ALLOW_SEALING)` | linear page-backed DMA-BUFs only; modifiers other than `DRM_FORMAT_MOD_LINEAR` are never advertised by wlroots on kbase |
| Wayland compositor | Phoc 0.54 + wlroots 0.19.3 (patched) | `zwp_linux_dmabuf_v1` **v3** (explicit LINEAR format table, no v4 feedback — kbase has no DRM feedback device); `zwp_linux_dmabuf_feedback_v1` absent; output = native DECON (`WLR_BACKENDS=nuxel-decon,libinput`) |
| Renderer (compositor) | wlroots GLES2 on kbase (`WLR_RENDERER=gles2`) | 69 LINEAR formats advertised; gles2-only; pixman is the recovery fallback (`/run/nuxel-gpu-fallback`) |
| Compositor→panel | native DECON output (`tools/s10plus/a69-nuxel-zc-present/native/nuxel-decon.c`) | phoc composes into a persistent udmabuf swapchain; the buffer is handed to vendor DPU20 via `S3CFB_WIN_CONFIG` (`fd_idma[0]`, `IDMA_VGF1` DPP 2× scale 720×1520 → 1440×3040, `DECON_PIXEL_FORMAT_BGRX_8888`), retire/release fences, no CPU pixel access, no screencopy |
| GTK | GTK 3 + GTK 4 (GSK GL `gl` / `cairo` fallback) | GTK3 GL paint on panic: `GDK_GL=gles,always` for a qualified profile; GTK4 `GSK_RENDERER=gl` validated (`nuxel-gtk4-gsk-probe`) |
| WebKitGTK | 4.1 (GTK3, custom kbase build, 2.54.1) for Home / PWA host; 6.0 (GTK4) Flatpak runtime pinned to GNOME Platform 50 commit `ca8d07f0` (WebKitGTK 2.54.1) | 4.1 `WebKitWebProcess` renders on Mali and submits **DMA-BUF** to the compositor (Home `8129 DMA-BUF commits / 0 SHM / cpu_readbacks 0` in PERF18W evidence); pinned 6.0 runtime + persistent `/app/share/stremio-gpu` override delivered prior live evidence `926 DMA-BUF commits / 651 completed draws / 0 import failures`. No custom 2.54.3 vendor override is active. |
| PWA runtime | `nuxel-pwa-host` (GTK3 + WebKitGTK 4.1 WebView) | Home is the only fully-qualified Level-4 surface; `GDK_GL` / WebKit env are chosen by `nuxel-graphics-profile` |
| PipeWire | PipeWire + WirePlumber (nuxel-s10 config, 48 kHz, quantum 1024) | `SPA_DATA_DmaBuf`, `SPA_DATA_MemFd`, `SPA_DATA_MemPtr`; camera node `org.nuxel.Camera.main` |
| GStreamer | GStreamer 1.x (software), GStreamer guard for MFC | software decode (`videoconvert`, `openh264enc`, `fdkaacenc`, `jpegenc`); MFC HW codec is **BLOCKED_GUARDED** (absent `mfc_fw.bin`) — out of scope |
| Camera ISP | `nuxel-isp` (CAMAGEDDON M21, `--gpu`, `--dmabuf`) | CSIS V4L2 VB2 MMAP **+ EXPBUF DMA-BUF**; EGL import `DRM_FORMAT_GR88`; Panfrost shader-ISP → linear udmabuf R8 Y/UV targets; real `SPA_DATA_DmaBuf` + `SPA_DATA_MemFd` fallback |
| Camera provider / portal | `nuxel_camera_provider.py`, `xdg-desktop-portal` camera backend | per-app consent, `OpenPipeWireRemote`, `org.nuxel.Camera.main` |
| Portal services | `xdg-desktop-portal`, `-gtk`, `nuxel-portal-chooser`, `nuxel-portal` | file chooser / document / screenshot / screencast (screencast unavailable: no DMABUF-capable screencopy backend) |
| Display media | `nuxel-screenshot` / `nuxel-wl-snapshot` (`wlr-screencopy`, never `/dev/fb0`), `nuxel-wl-fb-ext` (fb1) | external fb1 path converts on CPU (not the panel path) |

Reference documents: `GRAPHICS_AND_OPERATION_REPORT.md`,
`docs/perf18w/FINAL-QUALIFICATION.md`, `docs/perf18w/APPLICATION-GRAPHICS-MATRIX.md`,
`docs/perf18s/perf18w-final-qualification.md`, `docs/camera/CAMAGEDDON-CURRENT-STATE.md`,
`docs/camera/mission21-r9-acceptance-ledger.md`,
`docs/camera/mission21-buffer-copy-ledger.md`.

---

## 2. The two independent zero-copy hops

Nuxel's presentation is two hops. They are qualified separately and must never be
conflated (the `runtime_graphics_level` gate in `nuxel-gpu-status` enforces this).

### Hop A — application → compositor (client buffer transport)

Accepted transports: `wl_shm` (CPU memory) and `zwp_linux_dmabuf_v1` v3 (DMA-BUF).
Format table: LINEAR only, 69 RGB formats, no tiling/compression modifiers.

```
PWA host / native GTK / Flatpak WebKit
   └─ EGL renders on Mali (Panfrost /dev/mali0)
       └─ buffer: linear udmabuf DMA-BUF (EGL_MESA_image_dma_buf_export)
           └─ wl_surface.commit
               └─ phoc: zwp_linux_dmabuf_v1 import (wlr_texture_from_dmabuf, kbase check)
                   └─ GPU texture (no CPU readback; cpu_readbacks == 0)
```

* The kbase `linux-dmabuf` v3 global is created by
  `wlr_linux_dmabuf_v1_create_with_formats()` (wlroots-kbase-linear-dmabuf.patch)
  and validated by `check_kbase_dmabuf()` (phoc-server.c-kbase-dmabuf.diff): the
  actual renderer must accept the format/modifier and create a real texture
  (a temporary texture at params-create, not per commit).
* Only `DRM_FORMAT_MOD_LINEAR` is advertised: kbase BO export is linear/page-backed.
* Fallback: `wl_shm` (software-safe profile). This is the same path used by
  Flatpak apps whose runtime is not kbase-ABI-compatible.
* Per-surface evidence (`nuxel-surface-evidence.h`, schema 2) counts DMA-BUF vs
  SHM commits, import failures, draws/completions, and buffer releases, bound to
  the exact compositor + client start ticks and the fixed `nuxel-pwa-host`
  identity bit. **Level 4 requires** `imported_commits == dmabuf_commits`, zero
  SHM/unknown/import-failures, `current_imported_dmabuf == true`.

### Hop B — compositor → panel (compositor output scanout)

```
phoc GLES2 render pass → swapchain buffer (linear udmabuf DMA-BUF, GL render target)
   └─ wlr_nuxel_decon_prepare_buffer() / buffer_ready(acquire fence)
       └─ wlr_nuxel_decon_authorize() (compositor-only, generation/policy gate)
           └─ wlr_output_commit_state → output_commit → S3CFB_WIN_CONFIG
               └─ vendor DPU20 DECON: dma_buf_attach + ion_iovmm_map → DPP VGF1 2× scale
                   └─ DSIM → AMOLED 1440×3040
               ← retire fence (+ release fence) observed on the wl_event_loop
```

* `nuxel-decon.c` validates every buffer in `layout()`: single plane,
  `DRM_FORMAT_MOD_LINEAR`, `offset[0] == 0`, `stride[0] % 4 == 0`,
  `stride[0]/4 ≤ 65535`, `stride[0] ≥ width*4`, `width/height` within the panel,
  and only `XRGB/ARGB/XBGR/ABGR8888` (mapped to the UAPI BGRX/RGBX names).
* The front buffer is held until the next successful replacement; a rejected
  commit is retried with a bounded backoff (`4 << skipped`, ≤ 256 ms) and never
  fabricates a presentation.
* Screen-off is a hardware black commit then `FBIOBLANK POWERDOWN`; wake is
  unblank + brightness restore with bounded, generation-aware recovery.
* `S3CFB_WIN_CONFIG`'s update worker starts DECON; `FBIOPAN_DISPLAY` is never
  issued while native output owns the panel (it would undo the DPP state).

**Fallback / recovery:** a GPU boot-probe failure (or `/run/nuxel-gpu-fallback`,
or the persistent `/var/lib/nuxel/graphics-safe` latch) forces the proven
headless/pixman compositor and `nuxel-wl-fb` (screencopy → NEON 2× → `/dev/fb0`)
— a CPU bridge, explicitly a fallback. Level drops accordingly in
`nuxel-gpu-status`.

---

## 3. DMA-BUF interoperability matrix

| Producer → Consumer | Format / modifier | Planes | Sync | Status |
|---|---|---|---|---|
| WebKitGTK 4.1 PWA host → phoc `linux-dmabuf v3` | LINEAR XRGB/ARGB/XBGR/ABGR8888 (69 LINEAR formats advertised) | 1 | implicit via wl_surface commit; producer completes GL before unlock (`render/gles2/pass.c` kbase fence: `EGL_SYNC_FENCE` + 200 ms `eglClientWaitSync`) | **ACTIVE** (Home, Level 4) |
| GTK3/GTK4 native apps → phoc | same | 1 | same | configured; DMA-BUF qualification per-app **UNTESTED** (matrix) |
| Flatpak WebKit/GTK (Stremio shell) → phoc | same | 1 | same | **ACTIVE under pinned GNOME Platform 50 WebKitGTK 2.54.1** (`ca8d07f0`) with persistent kbase EGL override; prior live evidence 926 DMA-BUF / 651 draws / 0 import failures. The 2.54.3 runtime update broke Stremio WebView IPC; custom 6.0 patch port is not active |
| phoc (gl `swapchain`) → DECON `S3CFB_WIN_CONFIG` | LINEAR XRGB/ARGB/XBGR/ABGR8888 → UAPI BGRX/RGBX | 1 | acquire fence (`wlr_nuxel_decon_buffer_ready`) + retire/release fences | **ACTIVE** (native-decon) |
| Camera ISP `nuxel-isp` → PipeWire (DmaBuf) | NV12, LINEAR, 2 plane chunks (`mapoffset` Y=0, UV=pitch*H; pitch 64-B aligned) | 2 (one fd, two chunks) | producer renders only after `pw_stream_dequeue_buffer`; a fielding slot is not reused until the consumer returns it | **ACTIVE** with `--gpu --dmabuf` (M21 R9 18/18) |
| Camera ISP → PipeWire (MemFd fallback) | NV12 CPU-accessible single block | 1 | same ownership contract | **ACTIVE** fallback (GStreamer/videotools/GTK) — CPU demosaic, **not** zero-copy |
| Camera CSIS V4L2 → GPU (RAW) | `VIDIOC_EXPBUF` DMA-BUF → EGL import `DRM_FORMAT_GR88` | 1 | exported buffer leased to GPU until its render fence signals; `STREAMOFF` drains/requeues | **ACTIVE** (`--dmabuf`) |
| phoc `wlr-screencopy` (dmabuf) → `nuxel-zc-present` | LINEAR XRGB8888 | 1 | acquire fence | diagnostic/opt-in only; superseded by native-decon |
| `nuxel-wl-fb-ext` → fb1 (external DP) | `dext` framebuffer; ION DMA-BUF allocated and passed to `decon2` | 1 | CPU framing | external display path; not the panel |

### Explicit vs implicit sync

* **kbase** has no DRM implicit-sync contract. wlroots' kbase GLES2 pass
  therefore completes producer work with an explicit `EGL_SYNC_FENCE` wait
  before the buffer is unlocked / `screencopy` ready (`render/gles2/pass.c`
  hunk in `wlroots-kbase-linear-dmabuf.patch`). A finite timeout **fails the
  pass** rather than publishing unfinished pixels.
* The native-decon output uses **acquire** fences (`producer_sync.fd`) handed
  to `S3CFB_WIN_CONFIG` (`acq_fence`) and consumes `retire` (+ optional
  `release`) fences via `wl_event_loop` `add_fd`, with a 250 ms deadline. A
  fence reported ready at the deadline counts as completion; a genuinely
  late/failed fence is a fatal stop (never a silent stale frame).
* `DMA_BUF_IOCTL_SYNC` is used only where a CPU really maps a DMA-BUF: the
  camera RAW path caches an `mmap` of the exported RAW buffer **read-only**
  for the integrity hash / AE grid (not a full-frame copy); the copy ledger
  counts these separately. MemFd fallback is `mmap`ed read/write under the
  same producer-owned lifecycle.

### Format / modifier negotiation rules (do not violate)

* Advertise `zwp_linux_dmabuf_v1` only when a real renderer texture import
  succeeds — `check_kbase_dmabuf()` proves it before accepting a buffer.
* Never advertise a modifier the allocator cannot actually produce
  (only `DRM_FORMAT_MOD_LINEAR` on kbase).
* Advertise `SPA_DATA_DmaBuf` only when the descriptor list is real; the ISP
  does this only when the consumer's selected format carries a modifier
  (`spa_pod_find_prop(param, SPA_FORMAT_VIDEO_modifier)`). No modifier →
  plain `SPA_DATA_MemFd` fallback (this is not labelled zero-copy).
* Multi-plane: DECON accepts **single-plane** only; PipeWire camera DMA-BUF is
  a single fd with two chunk/plane views. Never pass a multi-plane buffer to
  the DECON path; `layout()` rejects `n_planes != 1`.

---

## 4. MemFd shared-memory transport (where it is, and its limits)

MemFd is shared **CPU-accessible** memory — never GPU zero-copy, never
labelled DMA-BUF.

| Location | Usage | Sealing | Ownership / lifecycle |
|---|---|---|---|
| `nuxel-isp.c` GPU DMA-BUF targets (`gpu_alloc_dmabuf`) | `memfd_create("nuxel-camera-gpu", CLOEXEC|ALLOW_SEALING)` → `ftruncate` → seal `SHRINK|GROW|SEAL` → `UDMABUF_CREATE` | sealed before use | fd owned by the `gpub[]` slot; released to slot on `pw_stream_queue` return or `pw_on_remove_buffer`; `gpu_release_slot` |
| `nuxel-isp.c` MemFd fallback (`pw_on_add_buffer`) | `memfd_create("nuxel-camera-fallback", CLOEXEC)` + `ftruncate` + `mmap`; bounded to 8 slots | not sealed (mmap RW by producer) | `gpu_memfd[]` array; `munmap`+`close` on `pw_on_remove_buffer` / stop |
| `dmabuf-alloc.h` (display) | `memfd_create("nuxel-display", CLOEXEC|ALLOW_SEALING)` + seal + `UDMABUF_CREATE` | sealed | fd returned to caller; udmabuf fd handed to DECON/wlroots |
| `nuxel-statusbar.c` / `nuxel-navdock.c` / `nuxel-osd.c` | wayland `wl_shm` backing pool via `create_shm` (anonymous memfd) | not sealed (wl_shm pool) | created per paint; see §6 for the statusbar repaint fix |
| `nuxel-wl-fb.c` / `nuxel-zc-present*.c` | shm/dma-buf pools | — | fallback/opt-in |

**Rules kept:** shared memory is never presented as DMA-BUF; a MemFd fallback
is used only when a consumer cannot import DMA-BUF; permissions/isolation are
unchanged (descriptors are passed only through the authenticated
PipeWire/Wayland protocols, never by an unrestricted device-node grant).

---

## 5. CPU-copy hotspot map (high-bandwidth, recurring paths)

Copy counts below are from the measured M21 ledger and the PERF18 evidence; no
new device measurement was made this mission.

| # | Producer → consumer | Format | Ownership / sync | CPU copy count | Disposition |
|---|---|---|---|---|---|
| H1 | CSIS V4L2 MMAP → GPU | RAW10 | VB2 MMAP ring | **0** on `--dmabuf` (EGL GR88 import of EXPBUF); 1 staging copy + 1 upload on the copied path | already optimal for DmaBuf consumers (M21) — preserved, **not changed** |
| H2 | Camera ISP → PipeWire (DmaBuf) | NV12 linear 2-plane | producer-render-after-dequeue; release on return | **0 CPU NV12 copies** | preserved (M21) |
| H3 | Camera ISP → PipeWire (MemFd fallback) | NV12 CPU | producer-owned MemFd slots | 2 CPU copies (MMAP→cached, CPU demosaic→MemFd) + consumer copy | fallback by design; documented, never zero-copy |
| H4 | Camera PWA preview | JPEG (MJPEG over HTTP, base64 on capture) | per-request helper | GStreamer `videoconvert` + `jpegenc` per delivered frame; base64 for one capture | CAMAGEDDON compatibility path; **preserved, not changed** (replacing it risks the working preview) |
| H5 | Gallery grid stills | **was** full-res original JPEG/PNG per cell | bridge file read | `N_cells` × full decode + compositor downscale | **IMPLEMENTED**: cached 320px still thumbnail (`/storage/thumbnail`, `/gallery/camera-thumbnail`), with honest full-file fallback |
| H6 | Gallery grid videos | JPEG poster | cached | 0 after first | already implemented |
| H7 | Audio waveform (Gallery audio cells) | WAV PCM → peak/RMS buckets | bounded in-process cache keyed by path/inode/size/mtime/buckets | 0 on cache hit; coalesced one decode on miss | **IMPLEMENTED**: bounded 64-entry LRU, concurrent coalescing, Gallery-auth HTTP route, no disk cache |
| H8 | Native top bar (`nuxel-statusbar`) | cairo → wl_shm | fresh shm pool per paint | re-allocated + repainted + recomposited the **static** bar every 10 s and on every level set | **IMPLEMENTED**: signature skip when nothing changed |
| H9 | Native nav dock / OSD | cairo → wl_shm | per-state paint | on configure only (OSD already skips unchanged) | no change needed |
| H10 | Compositor GL pass (native-decon) | GLES2 render to udmabuf | GPU; producer fence wait | 0 CPU pixel copies; `cpu_readbacks == 0` on Home | already optimal; no change |
| H11 | External fb1 bridge (`nuxel-wl-fb-ext`) | screencopy → CPU scale/rotate → fb1 | per frame | CPU scale/convert per external frame | external-only; flagged (not panel path) |
| H12 | Legacy `nuxel-wl-fb` CPU bridge | screencopy → NEON 2× → `/dev/fb0` | per frame | CPU copy + NEON 2× | **fallback only** (GPU failure); not in the qualified path |
| H13 | `nuxel-pwa-host` screenshot | PPM assembly | on demand | small `memcpy` per row on explicit user capture | insignificant (on-demand) |
| H14 | Control messages (IPC/rpc, small structs, labels) | various | — | small control-message `memcpy` | insignificant, not a target |

The high-value recurring paths that remain CPU copies are all *fallback or
compatibility* paths (H3, H4, H12) or out-of-scope hardware codecs (MFC,
FIMG2D). The three avoidable paths that could be improved without touching a
working transport (H5 Gallery stills, H7 audio waveforms, H8 static top bar)
are implemented and regression-tested.

---

## 6. Changes made by SMOOTHAGEDDON (source-backed)

### 6.1 Gallery still-image bounded thumbnails (H5)

* **Original architecture:** `pwa/nuxel-apps/photos/js/photos.js` grid cell did
  `loadImage(photo, item, false)` → `GET /api/v1/storage/file?path=…` (the
  full-resolution photo). `PwaStore.thumbnail_file()` returned the original for
  images (`if target.suffix.lower() in IMAGE_EXTS: return target, mime`).
  Camera-store stills (`item.source === 'camera'`) loaded full `camera-media`.
  A 12 MP JPEG ≈ 48 MiB RGBA decoded on every cell, then scaled by the
  compositor.
* **New architecture:** `PwaStore.still_thumbnail_file(path, allow_source=…)`
  generates a cached 320px JPEG (`<key>.still.jpg`) with the first installed
  decoder (ffmpeg still path without `-ss`; GStreamer `videoscale ! jpegenc`),
  keyed by path+size+mtime+tag `still` so it never collides with the video
  poster key. `_send_storage_thumbnail` routes image paths to it (falling back
  to the verified original only when no decoder is installed → honest tile).
  `_send_gallery_camera_thumbnail` now serves both photo and video records
  (photo path skips the `-ss 1` seek). The grid requests the thumbnail and
  keeps a one-shot full-file fallback listener. `storage_thumbnail()` still
  reports `thumbnail: False` for stills (video-helper contract unchanged).
* **Expected benefit:** grid decode + texture upload per cell drops from
  full-resolution to 320px (estimated 10–50× less decode/memory per still,
  measured on device in the physical finisher).
* **Source evidence:** `services/nuxel-bridge/src/pwa_store.py`
  (`still_thumbnail_file`, `_generate_still_thumbnail`, `_thumbnail_key` tag),
  `services/nuxel-bridge/src/api.py` (`_send_storage_thumbnail`,
  `_send_gallery_camera_thumbnail`), `pwa/nuxel-apps/photos/js/photos.js`.
* **R2 cache hardening:** atomic temp names keep `.jpg` so ffmpeg remains the
  first decoder and honors EXIF orientation; cached files require SOI+EOI;
  striped locks coalesce identical decodes; caches are bounded by 64 MiB/2048
  entries; directories are `0700` and files `0600`; corrupt/truncated cache
  entries are discarded and regenerated. Camera thumbnails now use the same
  private modes and bounded pruning.
* **Compatibility:** needs an installed still decoder (ffmpeg is shipped) or
  falls back to the original; path traversal/symlink rejection is the existing
  `_thumbnail_input()` check; cache lives under `NUXEL_THUMBNAIL_DIR`
  (default `/var/cache/nuxel/thumbnails`), `0700` dirs / `0600` files.
* **Test evidence:** `tests/pwnage44000/test_still_thumbnails.py` (35 checks:
  real ffmpeg downscale, cache hit/invalidation, corrupt-cache repair,
  concurrency coalescing, size/entry bounds, EXIF orientation, malformed media,
  fallback, symlink/traversal refusal, modes, JS/API privacy contract) and
  `test_media_thumbnails.py` (15 checks) — PASS.
* **Remaining physical qualification:** Gallery grid scroll smoothness and
  first-paint on the device (see finisher).
* **Rollback:** revert the three source hunks + the test; no schema/format
  change (cache files are disposable).

### 6.2 Native top-bar unchanged-repaint skip (H8)

* **Original architecture:** `tools/s10plus/a45/nuxel-statusbar.c` `render()`
  always allocated a fresh `wl_shm` pool (memfd + mmap), painted the full bar
  with cairo, destroyed the old buffer and committed. Invoked from
  `layer_configure`, `bar_set_level()` (including the "already at this level"
  branch) and every 10 s in the main loop — so a static 720×72 strip was
  re-uploaded and recomposited on a timer.
* **New architecture:** `render_signature()` captures the complete raw model
  (so future model/theme keys cannot be missed) plus HH:MM, sysfs fallbacks,
  `bar_level`, width/height/scale and landscape; the `iw` fallback is skipped
  when the model supplies `wifi_quality`. `render()` skips allocation/paint/
  commit only when the signature matches the last **completed** paint. The
  cache is invalidated on hide, new-surface creation and layer-close recovery;
  output mode/scale callbacks trigger a signature-checked render. A failed
  paint leaves `last_render_ok = 0`, so the next call retries.
* **Expected benefit:** removes a periodic full-bar shm alloc + cairo paint +
  compositor recomposite while the bar is static (idle power, GPU wakeups).
* **Source evidence:** `nuxel-statusbar.c` (`render_signature`,
  `invalidate_render_cache`, `last_render_sig`, `last_render_ok`, `render()`,
  `bar_hide()`, `bar_create()`, `layer_closed()`, output callbacks).
* **Test evidence:** `tests/smoothageddon/test_statusbar_idle_redraw.py`
  compiles and executes the real C signature helper in normal and ASan/UBSan
  builds; `tests/smoothageddon/smoke_statusbar_arm64.sh` passes against the
  real aarch64 binary under headless Wayland/pixman (initial paint, static 10 s
  skip, model change, resize, scale) — protocol/lifecycle evidence only, not a
  GPU performance claim.
* **Remaining physical qualification:** visual parity of the bar after a
  minute rollover / state change; idle power check.
* **Rollback:** revert the single file + test.

### 6.3 Gallery audio waveform cache + authorization (H7)

* **Original architecture:** every Gallery audio cell requested
  `/api/v1/storage/waveform`; the bridge streamed and decoded PCM samples in
  Python on every request, and the HTTP route lacked the Gallery identity gate
  used by media byte endpoints. The frontend issued a bare localhost `fetch`.
* **New architecture:** successful waveform models are cached only in process
  memory in a bounded LRU (64 entries by default), keyed by resolved path,
  device, inode, size, `mtime_ns` and bucket count. Concurrent requests for the
  same key coalesce to one decode. Results are copied on return; failures and
  files changed during decode are not cached. The HTTP route now authorizes
  with `_authorize_gallery_media()` before decoding, and the Gallery UI calls
  `bridgeFetch('/storage/waveform…')`.
* **Evidence:** `tests/smoothageddon/test_gallery_waveform_cache.py` (13 checks)
  exercises a real WAV, hit/miss behavior, mutation isolation, 8-way
  concurrency, size invalidation, entry bound, malformed input and route/JS
  authorization. No waveform data is written to disk.

### 6.4 Isolated aarch64 build, smoke and packaging

* `tools/performance/build-smoothageddon-arm64.sh` + inside script execute the
  canonical Fedora 43 build recipe in an isolated `linux/arm64` container with
  the source tree mounted read-only. QEMU user emulation runs the real aarch64
  binary; it is not a device or GPU benchmark.
* Targets built: `nuxel-statusbar`, `nuxel-navdock`, `nuxel-osd`,
  `nuxel-foreign-toplevel`. The build verifies ELF64 AArch64, ABI interpreter,
  NEEDED libraries, absence of RPATH/RUNPATH, resolved `ldd`, dynamic symbols
  and the statusbar signature marker.
* The real aarch64 statusbar then runs under headless Wayland with
  `WLR_RENDERER=pixman`; the smoke verifies initial shm buffer creation,
  unchanged-repaint skip, model change repaint, portrait→landscape resize,
  scale change and the 10 s static timer producing zero new commits/pools.
* `tools/performance/package-smoothageddon-userspace.py` emits the deterministic
  5-file artifact (`nuxel-statusbar`, `pwa_store.py`, `api.py`, `photos.js`,
  `nuxel-smooth-sample.py`) with manifest paths/sources/modes/SHA-256s and a
  detached `.sha256`. Final R2 checksum is recorded in the offline ledger §5–6.

---

## 7. Non-goals kept out (explicit)

* **MFC hardware video encode/decode** — `MFC_IMPLEMENTATION_CHANGED=NO`
  (absent qualified `mfc_fw.bin`; GStreamer guard stays).
* **FIMG2D** — `FIMG2D_IMPLEMENTATION_CHANGED=NO` (its DMA-BUF IOMMU path
  panicked the kernel on rev26; not built/deployed).
* **Direct scanout** is not claimed: the compositor renders (GLES2) into a
  udmabuf and the DPP scans that out; there is no DRM/KMS overlay plane
  (no `/dev/dri`). Direct scanout is never forced where overlays/lockscreen/
  privacy require composition.
* **Universal zero-copy** is not claimed: MemFd fallback, the software camera
  path, the fbdev CPU bridge and the external fb1 bridge remain CPU copies.
* **Custom WebKitGTK 6.0 port** is not active or claimed: the current policy
  pins GNOME Platform 50 to WebKitGTK 2.54.1 and injects no vendor WebKit
  override.

---

## 8. Integration constraints with the other daily-driver missions

Read-only cross-check against fetched remote refs on 2026-12-27; no other
branch was merged, checked out, edited or pushed.

| Mission / branch | Exact revision | Packaging/service overlap | Merge-test vs R2 branch |
|---|---|---|---|
| CAMAGEDDON current main | camera source `2acd3c8f4444f3cb79b2ae0f9b561b4368da30e7`; consolidated PR merged in main | no camera file changed by SMOOTHAGEDDON | n/a |
| CAMAGEDDON M22B continuation (`origin/cs/camageddon-m22b-final`) | `a208eb370e119929a8138caf6a7d6c14cd7b01cb` | camera drivers/docs only; no overlap | clean (`git merge-tree` exit 0) |
| BOOTAGEDDON (`origin/cs/daily-driver-boot-optimize`) | `b1774a430ab179e77ebf2db6ce64df8b35645257` | touches `nuxel-bridge.service`, NFC units/daemon and runtime; no file overlap with R2; no new boot unit from R2 | clean (exit 0) |
| USB-C / USBAGEDDON (`origin/cs/pwn-usbc-final`) | `09b2a11af93097bfb10318f8f7bde5d1449d794b` | touches `api.py` (auto-merges), audio route/output, kernel build; kernel `build-kernel.sh` has an independent main-vs-branch conflict | exit 1 only at `kernel/s10plus/build-kernel.sh`; no conflict with R2 files |
| Earpiece / EARAGEDDON (`origin/cs/pwn-ear-final`) | `3fcca810a065a11da081596de963395184e1606c` | overlaps `api.py` and rootfs builder in different hunks; touches radio/audio services; R2 does not restart PipeWire/WirePlumber or change telephony | clean (exit 0); review service ordering when combining |
| Mobile Stage 06/07 (`origin/cs/mobile-stage06-speaker-endgame`) | `394f58322f3eb515e9e9471dd2f5e149d73b110e` | already merged into main; no overlap | clean (exit 0) |
| Telephony audio (`origin/cs/telephony-audio`) | `3aa3defcc5b9acc26b873a94a8f702623f78a786` | already merged into main; no overlap | clean (exit 0) |
| PERF18W graphics stack | `d499292b` (in main) | profile/Phoc/wlroots/Mesa unchanged by R2 | no R2 conflict |

**Combined regression checklist** (future consolidated main): see
`SMOOTHAGEDDON-PHYSICAL-FINISHER.md` §5.
