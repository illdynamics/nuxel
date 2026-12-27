# PERF18W — Application Graphics Matrix (v0.9.42-beta)

Distinguishes **available** (library/driver present), **configured** (policy/env
set), and **observed** (measured on-device). Never labels an app "accelerated"
from an env var or installed library alone. Device: physical S10+ (Exynos 9820,
Mali-G76 MP12, Panfrost via custom kbase Mesa; Native DECON; patched Phoc/wlroots).

Legend: PASS = verified GPU render + DMA-BUF present; PARTIAL = GPU render but no
DMA-BUF qualification; SW = software fallback (truthful); UNTESTED = not yet
measured; OWNER = needs physical credential/content; UNSUPPORTED = genuine runtime
limitation.

| Application | Toolkit/engine | GPU renderer | HW accel | DMA-BUF | SHM | Zero-copy qual | Result |
|---|---|---|---|---|---|---|---|
| Nuxel Home (PWA host) | GTK3 + WebKitGTK 4.1 (custom) | Mali-G76 MC12 (Panfrost) | PASS (Level 4) | PASS (8129 commits) | 0 | PASS (Home surface) | PASS |
| Stremio (com.stremio.Stremio) | GTK4 + WebKitGTK 6.0 + libmpv | Mali-G76 MC12 (Panfrost) | PARTIAL (shell GPU; WebView EGL_BAD_PARAMETER) | PARTIAL (shell dmabuf) | n/a | PARTIAL | PARTIAL |
| Text Editor (org.gnome.TextEditor) | GTK4/libadwaita | UNTESTED (gl) | configured | UNTESTED | n/a | UNTESTED | UNTESTED |
| Firefox (org.mozilla.firefox) | Gecko/WebRender | SW (llvmpipe, no DRM node) | SW | no | yes | no | SW |
| VLC (org.videolan.VLC) | KDE/Qt 5.15 | SW | SW | no | yes | no | SW |
| mpv (io.mpv.Mpv) | mpv Wayland | SW (untested runtime EGL) | SW | no | yes | no | SW |
| Telegram (org.telegram.desktop) | Qt 6 / Wayland | SW | SW | no | yes | no | SW |
| Signal (org.signal.Signal) | Qt (QtWebEngine-era) | SW | SW | no | yes | no | SW |
| Vesktop (dev.vencord.Vesktop) | Electron/Chromium | SW (GPU proc blocks window) | SW | no | yes | no | SW |
| Ferdium (org.ferdium.Ferdium) | Electron/Chromium | SW | SW | no | yes | no | SW |
| Teams (com.github.IsmaelMartinez.teams_for_linux) | Electron/Chromium | SW (no DRM node) | SW | no | yes | no | SW |
| ZapZap (com.rtosta.zapzap) | QtWebEngine | SW | SW | no | yes | no | SW |
| native Contacts/Dialer/Messages | GTK3 | UNTESTED | configured (fully-accelerated) | UNTESTED | n/a | UNTESTED | UNTESTED |
| Book Player (org.nuxel.BookPlayer) | GTK3 | UNTESTED | configured | UNTESTED | n/a | UNTESTED | UNTESTED |
| Performance Center | GTK | UNTESTED | configured | UNTESTED | n/a | UNTESTED | UNTESTED |
| GTK3 demos (gtk3-demo, widget-factory) | GTK3 | UNTESTED | configured | UNTESTED | n/a | UNTESTED | UNTESTED |
| GNOME Software / SystemMonitor / others | GTK3/4 native | UNTESTED | configured | UNTESTED | n/a | UNTESTED | UNTESTED |
| Chromium (com.google.Chrome) | Chromium | UNTESTED (no DRM node) | UNTESTED | UNTESTED | n/a | UNTESTED | UNTESTED |
| mpv native / Chocolate Doom / Freedoom | native | UNTESTED | configured | UNTESTED | n/a | UNTESTED | UNTESTED |

## Notes

- **PASS** requires both a GPU renderer (Mali-G76 MC12, not llvmpipe) AND a
  DMA-BUF-qualified presentation (or a truthful zero-copy path). Home is the only
  fully qualified app today.
- **Flatpak** apps (Firefox/VLC/mpv/Telegram/Signal/Electron/QtWebEngine) remain on
  truthful `software-fallback` because the custom kbase Mesa (GBM-disabled) is not
  ABI-compatible with their runtimes, and the 4.14 kernel exposes no DRM render
  node (only `/dev/mali0`). Promoting them requires runtime-compatible graphics
  extensions (see `FINAL-QUALIFICATION.md`), never a flag flip.
- **Stremio** is the sole `hardware-kbase` Flatpak policy today; its GTK4 shell
  renders on Mali but its stock WebKitGTK 6.0 WebView needs the kbase DMA-BUF
  patch ported to 6.0 (see `STREMIO-1080P-QUALIFICATION.md`).
- `gtk3_accelerated` / `gtk4_gsk` remain UNTESTED in `nuxel-gpu-status` because no
  native GTK3/GTK4 app has been measured end-to-end on-device yet; this is tracked
  as remaining qualification work.
