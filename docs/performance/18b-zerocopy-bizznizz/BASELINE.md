# BASELINE.md — PERF18B (Stage 01 live capture)

**Captured:** 2026-12-04T18:45Z (local CET)
**Device:** Galaxy S10+ (beyond2lte, Exynos 9820), serial R58M75KDB2X
**Kernel:** `4.14.253-gf7194c1d15ed-dirty #1 SMP PREEMPT aarch64`
**Boot ID:** `4c2d1993-3c75-4029-9aa6-b8ff346422c9`
**Repo:** origin/main = `47a2e855c1f8c6bf4e975eb9fb11875bbb893a01` (v0.9.38-beta)

## Boot time
`systemd-analyze`: **28.908s** total (4.638s kernel + 24.270s userspace).
Within the historical ButterSmooth 27.7–29.2s band. Preserved.

## Graphics stack (verified live)
| Component | Value |
|---|---|
| `/dev/dri` | **absent** (no render node) |
| `/dev/fb0` | present (29,0), virtual_size `1440,6080` (2×3040 double buffer) |
| `/dev/mali0` | present (10,121), mode 0o666 |
| `/dev/ion` | present |
| `/dev/udmabuf` | present |
| `CONFIG_DRM` | =y |
| `CONFIG_DRM_EXYNOS` | **=n** (correctly off; would break panel) |
| `CONFIG_DRM_VGEM` | **=n** |
| `CONFIG_DMA_SHARED_BUFFER` | =y |
| `CONFIG_DMA_BUF_CONTAINER` | =y |
| `CONFIG_SYNC_FILE` | =y |
| `CONFIG_UDMABUF` | =y |
| `CONFIG_EXYNOS_DPU20` | =y (panel owner, fbdev) |
| `CONFIG_EXYNOS_MIPI_DSIM` | =y |
| `CONFIG_MALI_BIFROST_R26P0` | =y (kbase GPU) |
| `CONFIG_MALI_DMA_BUF_LEGACY_COMPAT` | =y |

## Presentation path (active)
`gpu-rendered-shm-presented`:
- Phoc (wlroots HEADLESS backend, `HEADLESS-1` 720x1520 scale=2)
- Mali-G76 MC12 (Panfrost) EGL renderer, 3 mali fds, 0 llvmpipe threads
- `nuxel-wl-fb` (pid 6587): wlr-screencopy SHM → CPU NEON 2× scale
  (720×1520→1440×3040) → XRGB→ABGR swap → FBIOPAN_DISPLAY /dev/fb0
- Live state: `decon_pan_ok=223 decon_pan_failed=0 owner=nuxel-wl-fb`
  `src_format=0x34324258 colour=R@0,G@8,B@16_abgr8888_override=1`
- single fb0 writer confirmed (`/var/lib/nuxel/fb-owner` owner=nuxel-wl-fb)

## EGL/GLES
- `libEGL_mesa.so.0` → `libEGL_mesa.so.0.0.0` (kbase build, not stock)
- `nuxel-gpu-status`: `EGL renderer: Mali-G76 MC12 (Panfrost)`,
  `stock backup selected: False`, `fallback active: False`
- active glvnd link verified correct (PERF18 repair intact)

## systemd
- `nuxel-wayland` active, `nuxel-wl-fb` active, `nuxel-egl-guard` active
- `systemctl --failed`: **0 failed units**

## Networking / audio (health)
- LTE: rmnet0/rmnet1 UP; CLAT `192.0.0.2`
- WiFi: wlan0 `192.168.178.167/24`
- usb0 `10.100.10.1`, ZeroTier `10.11.12.99` (management channel)
- No audio/telephony regression observed (not re-tested in-depth pre-change)

## Thermals / battery
- Battery 100%, Full (charging via USB)
- Thermal zones: 45/42/42/40/40/34.9/32.1 °C (idle, normal)

## Boot image (backed up)
- BOOT=sda14, 57,671,680 bytes, sha256 `da02faee…d920`
- DTB=sda12, 8,388,608 bytes, sha256 `abc9d45d…4780`
- DTBO=sda13, 8,388,608 bytes, sha256 `de3bc025…95c23`
- boot.img header v2, kernel_size=0x250000, cmdline `... root=/dev/block/
  platform/13d60000.ufs/by-name/userdata rootfstype=ext4 rootwait rw`
