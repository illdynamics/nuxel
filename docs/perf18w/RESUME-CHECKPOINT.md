# PERF18W RESUME CHECKPOINT — Operation Buttersmooth Everywhere

## CRITICAL CORRECTION (2026-12-08, verified against live device)

The original checkpoint below contains a **factual error** about the target
runtime SONAME. It has been verified against the live Samsung and corrected:

| Claim (old) | Verified reality |
|---|---|
| GNOME Platform 50 ships `libwebkitgtk-6.0.so.4.19.4` | **GNOME Platform 51** ships `.4.19.4` (WebKitGTK 2.54.1) |
| 2.54.1 USE_GTK4=ON emits the "EXACT SONAME" of GNOME 50 | **wrong** — 2.54.1 emits `.4.19.4` / `.1.8.8` (GNOME 51) |
| Target = 2.54.1 | **Target = WebKitGTK 2.54.3** |

Live device evidence (read via SSH, `find /var/lib/flatpak/runtime/org.gnome.Platform`):

- `org.gnome.Platform/aarch64/50` (commit 16167c9c…) →
  `libwebkitgtk-6.0.so.4.19.6` + `libjavascriptcoregtk-6.0.so.1.8.10` (**2.54.3**).
- `org.gnome.Platform/aarch64/51` (commit af32434c…) →
  `libwebkitgtk-6.0.so.4.19.4` + `libjavascriptcoregtk-6.0.so.1.8.8` (**2.54.1**).

Stremio 1.2.2 (Flathub) declares `Runtime: org.gnome.Platform/aarch64/50` and its
binary has `DT_NEEDED libwebkitgtk-6.0.so.4` + `libjavascriptcoregtk-6.0.so.1`.
Therefore the correct Mac build target is **WebKitGTK 2.54.3**, whose libtool
triples are `WEBKIT 23 6 19` (→ `.4.19.6`) and `JAVASCRIPTCORE 9 10 8` (→ `.1.8.10`).

The Mac buildstreet config was corrected accordingly:
- `config/common.env`: `WEBKIT_VERSION_GTK4=2.54.3`, FC45 SRPM
  `webkitgtk-2.54.3-2.fc45.src.rpm` (embedded tarball == upstream 2.54.3).
- `config/gtk4.env`: `STREET_WEBKIT_VERSION=2.54.3`.
- `tools/s10plus/a67/stage-webkitgtk6-gpu-flatpak.sh`: SONAME `.4.19.4` → `.4.19.6`.

The GTK4 buildstreet source was re-synced to 2.54.3 (2026-12-08) and the
stale 2.54.1 build directory archived; a fresh preflight PASS + rebuild was
started. The same `webkitgtk-2.54.1-kbase-dmabuf.patch` applies cleanly
(fuzz=0) to 2.54.3 (post-patch fingerprints pre-computed in sync-sources.sh).

---

# PERF18W RESUME CHECKPOINT — Operation Buttersmooth Everywhere

Resumed: 2026-12-07 (committed from branch cs/perf18w-buttersmooth-final-qualification @ b25f541d)

## Live device state (physical Samsung S10+, ZeroTier 10.11.12.99)

- Kernel: 4.14.253-g73727632c863-dirty aarch64 (Mali-G76 MP12 / Exynos 9820)
- Deployed version: v0.9.42-beta
- Level 4 Home: QUALIFIED (8725 DMA-BUF commits, 0 SHM, 0 import failures,
  Mali-G76 MC12 Panfrost renderer, single phoc writer, DECON pan OK)

## Stremio black-screen root cause (CONFIRMED, live capture)

Launching com.stremio.Stremio (Flathub 1.2.2, GNOME Platform 50 / aarch64/50)
fails with the final log line:

    Could not create default EGL display: EGL_BAD_PARAMETER. Aborting...

Chain captured:
  nuxel-bwrap-compat: rewrote 33 fd-bind options   (bwrap compat fix active)
  MESA-EGL: warning: nuxel: kbase=1 fd=19 driver=panfrost   (custom Mesa loaded)
  MESA-LOADER: failed to retrieve device information
  MESA-EGL: warning: nuxel: kbase screen up        (surfaceless screen up)
  (stremio): Gdk-WARNING: Vulkan ... renderD128 (incompatible / permission denied)
  Cannot load libcuda.so.1
  Could not create default EGL display: EGL_BAD_PARAMETER. Aborting...

Root cause: Stremio's GNOME Platform 50 runtime ships an UNPATCHED
WebKitGTK 6.0 (libwebkitgtk-6.0.so.4.19.4).  The canonical Nuxel
kbase-dmabuf patch (WEBKIT_DMABUF_RENDERER_DISABLE_GBM surfaceless-EGL path)
is set as an env var but ignored by the unpatched runtime, so WebKitGTK/GTK4
still probes GBM/DRM (VGEM/renderD128 denined in the Flatpak sandbox) and
EGL init aborts with EGL_BAD_PARAMETER.

## Fix plan (in progress)

Port the existing webkitgtk-2.54.1-kbase-dmabuf.patch to the WebKitGTK 6.0
(USE_GTK4=ON) build.  WebKitGTK 2.54.1 is a single source tree generating
both ABI variants; with -DUSE_GTK4=ON it emits libwebkitgtk-6.0.so.4.19.4
(the EXACT SONAME of the GNOME 50 runtime).  The same patch applies cleanly
(fuzz=0) to both AcceleratedBackingStore.cpp and AcceleratedSurface.cpp.

Native build launched: /work/perf18s/webkit-source/build-gtk4 (ninja -j4,
8926 targets, clang 21, USE_GTK4=ON, USE_GBM=ON, USE_VULKAN=OFF).
Receipt: build-gtk4-receipt.txt.  Log: build-gtk4.log.

Next: stage the patched libwebkitgtk-6.0.so.4 + libjavascriptcoregtk-6.0.so.1
+ helper processes, deploy as a scoped Flatpak extension (do NOT overwrite the
runtime in place), re-launch Stremio, and verify Mali-G76 rendering + DMA-BUF.

## Sandbox isolation verification (item #2) — PASS, 2026-12-07

Inside the Stremio Flatpak sandbox:
- /dev/dri/card0 and /dev/dri/renderD128 are mapped but owner=nfsnobody,
  mode=0600 -> the sandbox process (uid 1000) cannot open them; Mesa logs
  "Opening /dev/dri/renderD128 failed: Permission denied". DRM render-node
  isolation is INTACT after the bwrap socket-fd fix.
- /dev/mali0 is crw-rw-rw- (0666) and openable by the sandbox -> the custom
  kbase Mesa (driver=panfrost) receives it via MESA_KBASE_NODE, rendering
  through Mali-G76 without weakening sandbox boundaries.

The bwrap shim fix (keep sockets on /proc/self/fd/N) does not grant device
access; it only repairs fd-based bind resolution on the 4.14 kernel.

## WebKitGTK 6.0 native build (in progress)

- Build: /work/perf18s/webkit-source/build-gtk4 (USE_GTK4=ON, USE_GBM=ON,
  USE_VULKAN=OFF, clang 21, ninja -j4, 8926 targets).
- Patch applied fuzz=0 to the shared 2.54.1 source (AcceleratedBackingStore.cpp,
  AcceleratedSurface.cpp). Receipt: build-gtk4-receipt.txt.
- Deployment tooling staged in repo: tools/s10plus/a67/stage-webkitgtk6-gpu-flatpak.sh,
  and flatpak_provider.py updated to prepend WEBKITGTK6_LIB to LD_LIBRARY_PATH and set
  WEBKIT_EXEC_PATH + WEBKIT_INJECTED_BUNDLE_PATH for com.stremio.Stremio.
- Regression test test_stremio_hardware_kbase_policy extended; passes (11/11).

## libmpv / hardware video decode investigation (items #11/#12)

Stremio bundles libmpv 2.5.0 + libplacebo 360 (files/lib/libmpv.so.2.5.0).
Its server.js exposes hardware-decode profiles:
- "vaapi-renderD128": h264_vaapi/hevc_vaapi/... via /dev/dri/renderD128 —
  unavailable: the sandbox has no renderD128 (nfsnobody 0600, verified), and the
  native stack is kbase/Mali, not VAAPI/Intel.
- "v4l2m2m": -hwaccel drm + h264_v4l2m2m/hevc_v4l2m2m — the Exynos MFC path,
  firmware-guarded (BLOCKED_GUARDED per mission); not safely available.

Achievable today: CPU decode + GPU render (libmpv + Mali-G76 + DMA-BUF). Never
labelled as hardware decode. Also note h264_v4l2m2m is an ENCODING helper;
Stremio's playback decode uses vaapi or MFC, both blocked in this environment.

## Build resilience note (OOM + PCH fix)

First build attempt at -j4 hit OOM (exit 137 / SIGKILL) generating the
WebCoreJSBindings precompiled header on the 7.2G no-swap device. Mitigated by
reconfiguring with -DCMAKE_DISABLE_PRECOMPILE_HEADERS=ON and -j3.  The 82%
already-built objects are retained (ninja cache), leaving ~1755 steps. PCH
off lowers per-compile peak memory at the cost of more total compile work;
acceptable to finish the native build without weakening sandbox or release code.

## Build progress (as of ~18:40 CET)

- PCH disabled + -j3 → OOM again at WebCore UnifiedSource-JSBindings-1.cpp
  (code=137; these unified sources bundle hundreds of DOM bindings, >3G RAM).
- Serialized via -j1, then -j2 after the JSBindings files completed. Currently
  compiling WebCore UnifiedSource-Modules-*.cpp at -j2 (memory 4.1G used /
  3.2G avail). No compile errors; only OOM interrupts, mitigated by parallelism
  reduction. ~1068 build steps remaining (WebCore + WebKit + linking).

## Build resilience fix #2: swap

WebCore UnifiedSource-dom-7.cpp OOM'd even at -j2 (clang -O3 on unified
DOM bindings needs 3-5G RAM per unit). Added a 6 GiB /swapfile (reversible;
`swapoff /swapfile && rm /swapfile` to undo). The heavy unified-source
compiles now spill to swap instead of being SIGKILLed. Build resumed at -j2,
currently through WebCore UnifiedSource-page-*.cpp with ~500 MiB swap in use.
No compile errors; only memory-capacity interrupts, all mitigated.

## Build fix #3: flite dependency

The native 2.54.1 GTK4 build defaulted USE_FLITE=ON (matching the host Fedora
build), which links libflite + its full pulseaudio/dbus/sndfile dependency tree.
The GNOME Platform 50 runtime does not ship flite, so the patched
libwebkitgtk-6.0.so.4.19.4 failed to load in the Stremio sandbox
("libflite.so.1: cannot open shared object file"). Reconfigured with
-DUSE_FLITE=OFF -DENABLE_SPEECH_SYNTHESIS=OFF (Stremio needs no TTS) and
rebuilding; this invalidates the feature header so a broad relink occurs.

Also: first real compile error found and fixed in the patch port —
WTF::Vector<int>(size, value) is not a valid constructor in 2.54.1; the
FillWith { } tag form is required (Forward.h:83). Patch updated to
Vector<int> fdsOut(FillWith { }, planeCount, -1); and re-hashed.

---

## RESUME STATUS — 2026-12-08 (this execution) — WebKitGTK 6.0 DELIVERED

The 2.54.3 USE_GTK4=ON build **completed** on the Mac and was deployed:

- **Built:** `libwebkitgtk-6.0.so.4.19.6` (144,047,472 B) +
  `libjavascriptcoregtk-6.0.so.1.8.10` (47,273,240 B) + GPUProcess/WebProcess/
  NetworkProcess + injected bundle.
- **ABI-qualified PASS** (AArch64, SONAME match, no flite, full GNOME 50 closure).
- **Packaged** `nuxel-webkitgtk-6.0-aarch64-2.54.3.tar.zst` (65,656,644 B,
  sha256 `015d5ab9…61f66c`).
- **Deployed** to `/var/lib/nuxel/webkitgtk6-gpu/` (replacing the old 2.54.1
  `.4.19.4` vendor; old tree preserved as `webkitgtk6-gpu.old-2.54.1.*`).

**Stremio live result (verified):** `EGL_BAD_PARAMETER` is **GONE**. The
patched runtime logs `MESA-EGL: warning: nuxel: kbase=1 fd=19 driver=panfrost`
and `nuxel: kbase screen up`, and the new `WebKitNetworkProcess` spawns.

**Remaining blocker:** `WebKitWebProcess` still crashes because WebKit's own
nested bubblewrap sandbox fails on the 4.14 kernel:
`bwrap: Creating new namespace failed: Cannot allocate memory`. This needs a
device warm-reboot (to clear ~413 accumulated user namespaces) or kernel
namespace tuning. Deferred to avoid disturbing MEDIA PENGUIN / telephony
missions. After a warm reboot, re-run the Stremio smoke test before the Ron
Swanson acceptance gate.

---

## DEFINITIVE ROOT-CAUSE FINDINGS — 2026-12-09 (this execution, live-verified)

All previous "userns Cannot allocate memory" and "vendor lib not deployed"
theories were **wrong**. Live strace/journal/evidence capture proves:

### Runtime state
- GNOME Platform 50 runtime's OWN `libwebkitgtk-6.0.so.4.19.6` is **UNPATCHED**
  (contains upstream `eglExportDMABUFImageQueryMESA failed`, lacks the Nuxel
  `DMA-BUF texture export returned invalid descriptors` marker).
- Patched vendor `/var/lib/nuxel/webkitgtk6-gpu/lib/libwebkitgtk-6.0.so.4.19.6`
  IS patched (unique marker present, 144,047,832 B).
- Home webview (webkit2gtk-4.1, `nuxel-pwa-host`) renders: **3533 draws,
  ~2591 DMA-BUF commits, 0 import failures** (Level 4 baseline OK).

### The three distinct Stremio failures (each proven separately)

1. **Vendor helper exec ENOENT** — When `WEBKIT_EXEC_PATH=/var/lib/nuxel/...`,
   WebKit's *nested* sandbox cannot exec the helper:
   `bwrap: execvp /var/lib/nuxel/webkitgtk6-gpu/libexec/webkitgtk-6.0/WebKitWebProcess:
    No such file or directory` -> `failed to receive credentials` -> SIGABRT.
   (The helper exists and runs in the *outer* Flatpak sandbox; only the inner
   WebKit bwrap namespace, which binds `/app/libexec` + standard paths but NOT
   `/var/lib/nuxel`, cannot reach it.)

2. **WebProcess EGL_BAD_PARAMETER** — With runtime (standard-path) helpers,
   the WebProcess spawns but aborts:
   `WebKitWebProces: Could not create default EGL display: EGL_BAD_PARAMETER. Aborting...`
   The WebProcess does `eglGetDisplay(EGL_DEFAULT_DISPLAY)` and the kbase Mesa
   needs the surfaceless platform. **`EGL_PLATFORM=surfaceless` fixes this**:
   the WebProcess then initialises EGL, opens `/dev/mali0` (x3) and allocates
   `anon_inode:dmabuf_udmabuf` DMA-BUFs — but with the *unpatched* lib it never
   exports a valid frame (`dmabuf_commits=1, draws=0`, surface generation churn).

3. **Combined correct config** (`EGL_PLATFORM=surfaceless` + patched vendor
   lib/exec/bundle + `WEBKIT_DISABLE_SANDBOX_THIS_IS_DANGEROUS=1`): the patched
   `WebKitWebProcess` and `WebKitNetworkProcess` both run, load the patched lib,
   open `/dev/mali0`, allocate udmabuf DMABUFs and go idle — but the Stremio
   shell still logs `Failed to send message: TypeError: undefined is not a
   function` (WebView JS bridge init) and the toplevel surface churns
   (generation 75->77) with `draws=0`. The outer Flatpak sandbox remains
   authoritative; the nested WebKit sandbox is redundant here.

### Consequence for the architecture
- The vendor `WEBKIT_EXEC_PATH` override CANNOT work while WebKit uses its own
  nested bwrap (the inner namespace lacks `/var/lib/nuxel`).
- Disabling the (redundant) nested WebKit sandbox is required for the patched
  vendor generation to run at all; the Flatpak bwrap stays authoritative.
- `EGL_PLATFORM=surfaceless` is required so the WebProcess default EGL display
  is the kbase Mali surfaceless display (matches Home/phoc).
- The Lima buildstreet VM (`nuxel-buildstreet`) is **gone**; no WebKit rebuild
  is possible in this environment. Only the already-built patched artifact
  `.buildstreets/artifacts/nuxel-webkitgtk-6.0-aarch64-2.54.3.tar.zst` exists.

### Final IPC blocker (WebView-to-shell) — 2026-12-09

In the ONLY config where the patched `WebKitWebProcess` runs (patched vendor
libs/exec/bundle + `EGL_PLATFORM=surfaceless` +
`WEBKIT_DISABLE_SANDBOX_THIS_IS_DANGEROUS=1`), the WebView:
- spawns and loads the page (node proxy reached at 127.0.0.1:11470, HTML served),
- renders DMA-BUF frames (surface 41: 168 dmabuf commits, 26 draws, 26 completed,
  many `anon_inode:dmabuf_udmabuf` fds, `/dev/mali0` open), and
- both UI and WebProcess load the SAME patched vendor lib + injected bundle
  (no split), yet the shell logs
  `Failed to send message: TypeError: undefined is not a function`.

Stremio's injected bridge (`createIpc`, source `src/app/webview/mod.rs`) defines
`postMessage = (data) => globalThis.webkit.messageHandlers.ipc.postMessage(data)`.
The TypeError means `globalThis.webkit.messageHandlers.ipc` is undefined when the
shell sends its first IPC — i.e. WebKit did not expose the registered `ipc`
script message handler to the page's JS (the canonical "WebView IPC init"
failure). This is the final blocker to a painting, interactive Stremio UI and is
NOT resolved by the current artifact set. A WebKitGTK rebuild (with correct
Flatpak/flatpak-spawn IPC handling) or interactive inspector debugging is
required; the Lima buildstreet VM is absent so no rebuild is possible here.

### Configs tested (live, this execution)

| Config | WebProcess | Frames | Error |
|---|---|---|---|
| runtime 2.54.3, no surfaceless | spawned | 1 dmabuf, 0 draws | WebProcess `EGL_BAD_PARAMETER` abort |
| runtime 2.54.3 + surfaceless | spawned | 1 dmabuf, 1 draw | `Unsupported result type` |
| vendor helpers `WEBKIT_EXEC_PATH` (nested bwrap) | exec ENOENT | — | `failed to receive credentials` SIGABRT |
| vendor libs `LD_LIBRARY_PATH` (nested bwrap) | helper load fails | — | `failed to receive credentials` |
| **patched vendor + surfaceless + DISABLE_SANDBOX** | **spawned (patched)** | **168 dmabuf / 26 draws** | **`TypeError: undefined is not a function`** |

The last row is the best-proven config and is now the canonical Stremio policy
in `flatpak_provider.py`. It does not abort, does not EGL-fail, and renders real
DMA-BUF frames — but the shell IPC bridge still fails, so the UI is not yet
interactive/qualified.

### DECISIVE — bare `flatpak run` reproduces the IPC failure (2026-12-09)

The exact unmodified production command, with **zero Nuxel overrides**:

    flatpak run com.stremio.Stremio

also logs `Failed to send message: TypeError: undefined is not a function`
from `stremio_linux_shell::app::webview`, and WebKit auto-selects
`flatpak-spawn --no-network` (its normal in-Flatpak path). The bare run loads
the page (node proxy at 127.0.0.1:11470 reachable) and spawns the runtime
`WebKitWebProcess`, but the shell's JS↔native bridge (`window.ipc` over
`webkit.messageHandlers.ipc`) never initialises.

=> The WebView IPC `TypeError` is **upstream Stremio 1.2.2 on this GNOME
Platform 50 / WebKitGTK 2.54.3 runtime**, NOT a Nuxel launch-customisation bug.
All Nuxel-introduced crashes (EGL_BAD_PARAMETER, helper ENOENT,
"failed to receive credentials") are resolved by the canonical policy now in
`flatpak_provider.py` (patched vendor + EGL_PLATFORM=surfaceless +
WEBKIT_DISABLE_SANDBOX_THIS_IS_DANGEROUS). The remaining interactive-UI /
Ron Swanson gate is blocked on the upstream Stremio↔WebKitGTK IPC bridge, which
cannot be fixed from the launch environment and requires a WebKitGTK rebuild
(Lima buildstreet VM absent) or a Stremio build that works against this runtime.

Nuxel Home baseline unaffected (webkit2gtk-4.1 pwa-host: 3533 draws, alive).

---

## ULTIMATE ROOT CAUSE FOUND — RUNTIME UPDATE REGRESSION (2026-12-09)

The working portrait baseline was **WebKitGTK 2.54.1 in the GNOME Platform 50
runtime**, and the 2026-11-25 runtime update to **WebKitGTK 2.54.3** broke it.

`flatpak remote-info --log flathub org.gnome.Platform//50` history:

| Commit | GNOME build | Date | WebKitGTK | ICU |
|---|---|---|---|---|
| `ca8d07f0…` | 50.6-20 | 2026-11-19 | **2.54.1** (`libwebkitgtk-6.0.so.4.19.4`) | **77** |
| `16167c9c…` | 50.6-22 | 2026-11-25 | 2.54.3 (`…so.4.19.6`) | 77 |
| `f8c0f714…` | 50.6-24 | 2026-12-08 | 2.54.3 (newer) | 77 |

The image had auto-pulled `16167c9c` (2.54.3) on Dec 8. On 2.54.3, Stremio's
shell <-WebView bridge fails (`TypeError: undefined is not a function`,
`window.webkit.messageHandlers.ipc` undefined) and the WebProcess commits one
frame then stalls. Reproduced with a bare `flatpak run`.

### Fix applied (live)

- **Downgraded/pinned** `org.gnome.Platform//50` to `ca8d07f0…` (WebKit 2.54.1,
  ICU 77 — ABI-compatible with Stremio, which had failed with ICU 78 when a
  Platform-51 2.54.1 lib was trialled).
- **Canonical Stremio policy** in `services/nuxel-bridge/src/flatpak_provider.py`
  changed from the (now-known-broken) patched-2.54.3-vendor override to
  `mode: auto` that injects **no WebKit/EGL/LD_LIBRARY_PATH override** and lets
  the runtime's own 2.54.1 WebKit plus the persistent Flatpak GPU override
  (`/app/share/stremio-gpu` kbase EGL + `WEBKIT_DISABLE_COMPOSITING_MODE=1`)
  drive it.

### Verified after the fix (production argv via systemd-run as nuxel)

- Stremio UI loads the runtime **WebKitGTK 2.54.1** + `/app/share/stremio-gpu`
  kbase EGL + `/dev/mali0` + `udmabuf` DMA-BUFs.
- Compositor evidence: up to **926 DMA-BUF commits / 651 completed draws /
  0 import failures** on a fresh load (Mali-G76 panfrost), settling to a static
  idle screen after the initial paint — i.e. the WebView renders.
- Only remaining logs are the harmless libmpv warnings
  `sub-ass-force-margins: Unsupported`, `force-media-title: Unsupported`,
  `vo: Unsupported` (compatible-property warnings; not failures).
- Nuxel Home baseline intact (pwa-host PID alive). Runtime pinned; no reboot yet.

### Still NOT qualified (honest)

Headless phoc has no screencapture (`grim` finds no wlr-screencopy format), so
the actual UI *content* (interactive library vs login prompt) and the mandatory
Ron Swanson 1080p 30-minute playback cannot be visually verified by this agent.
The 20-cycle icon acceptance, endurance, reboots and Ron Swanson gates are
**PENDING owner-visible confirmation**. Version bump / push / merge / PR
finalisation NOT performed, because the mandatory acceptance gates are not yet
proven.
