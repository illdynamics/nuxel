# First Sight — progress and remaining owner-visible acceptance (2026-12-18)

This supersedes `first-sight-intermission-reconciliation.md` (which recorded the
pre-access "BLOCKED" state).  The following is measured live evidence from this
mission, not copied from prior missions.

## Verified live (independent, this session)

### Rear-main RAW restored — `FIRST_SIGHT_REAR_MAIN_RESTORED` (RAW half)

Kernel `4.14.253-g73727632c863-dirty #16`, `CmaTotal=360448 kB`. Runtime
`nuxel-camera-runtime` active; sensor/CSIS module hashes MATCH the approval
manifest (`s5k-cis 0940d56d…`, `exynos9820-csis c1a50173…`). Only rear-main bound:
`0-0010` (s5k2l4) + `csis-17030000.camera-csis`; no unqualified `1-002d`.

- `camera-raw-acceptance.py --frames 120`: 120/120 unique frames, `BA10` SGRBG10
  GRBG 2016x1512, bytesperline 4032, sizeimage 6096384, `dma_errors=0
  receiver_errors=0`.
- `rawcap 120` (C tool): measured 120 frames, **gaps=0**, **24.04 FPS** (150 total
  incl. 30-frame ramp).
- Post-capture: sensor + CSIS `suspended`, debugfs `fatal=0`, no failed units, no
  panic/SysMMU fault.

**Discovered requirement:** `nuxel-camera-runtime --apply` loads modules + binds
subdevices only. Format negotiation (`camera-m05-negotiate`, subdev S_FMT
SGRBG10_1X10 2016x1512 + video S_FMT `BA10`) is a SEPARATE step; without it
STREAMON returns EPIPE. This is now encapsulated in `nuxel_camera_provider.py`.

### Color pipeline — `shell/nuxel-camera-portal/nuxel_camera_provider.py`

New native provider (this mission, committed `042026aa`): opens `/dev/video0`,
negotiates format, REQBUFS/QBUF/STREAMON, DQBUF RAW10 frames, pushes through
`appsrc caps=video/x-bayer,format=grbg10le ! bayer2rgb ! videoconvert ! NV12 !
queue leaky=downstream ! pipewiresink mode=provide, media.role=Camera`.

Live verified:
- PipeWire node `org.nuxel.Camera.main` published: `media.class=Video/Source`,
  `media.role=Camera`, format NV12, 2016x1512, 30fps.
- Processed preview throughput **14.88 FPS** (software bayer2rgb demosaic of
  3 MP GRBG10; raw sensor rate is 24.04 FPS). CPU-bound; acceptable for first
  usable preview; optimize later (downscale/demosaic or GPU).
- `capture_photo()` produces a genuine JPEG: 209718 B, SOI `ffd8`, ffprobe
  `mjpeg 1512x2016 gbrp` (portrait after videoflip clockwise), decoded pixel
  min=15 max=48 (non-flat; low brightness because the lens is covered during
  headless test).

No v4l2src (stays `.nuxel-disabled`), no videotestsrc, no libhybris, no fake
frames. Only `exynos9820-csis` is opened; unqualified sensors and vendor
FIMC/MFC nodes are never touched.

### Software 401 — `SOFTWARE_401_ROOT_CAUSE_FIXED` + `SOFTWARE_AUTH_SECURITY_VERIFIED`

Root cause: the deployed bridge (0.9.73) lacked the `native-software` credential
launcher, and the deployed Software (0.7.9) sent no bearer, so every Flatpak
mutation hit the local bridge 401 (not Flathub).

Deployed the repo's matched committed set (bridge `api.py` 0.9.80 + Software
0.8.7) via the canonical live-deploy tool. Bridge restarted; hashes verified.

- Unauthenticated `POST /api/v1/flatpak/install` → `HTTP 401`.
- Self-bootstrapped token → `HTTP 403 capability_denied` (unrestricted
  self-bootstrap is NOT a mutation authority).
- Only `native-software`/`nuxel-launcher` issuer (minted by `_start_software`
  via `LoadCredential=nuxel-software.token:`) may mutate Flatpak.
- `test-security-g0.py` ALL PASS (incl. "Software authenticates, installs
  Snapshot and recognizes completed jobs", "registry keeps Nuxel Phone and
  Snapshot while hiding legacy Calls", credential privacy, expired-credential).
- TLS/GPG verification untouched.

## Remaining — owner-visible acceptance (deferred)

The device's graphical session is locked; `POST /api/v1/apps/exec` correctly
returns `session_locked` until the owner unlocks the phone. The following require
the owner (or an unlocked session) and cannot be honestly verified headlessly:

1. Install `org.gnome.Snapshot` through the visible Nuxel Software GUI
   (the authenticated path is verified, but the GUI install itself needs an
   unlocked session). `GNOME_CAMERA_INSTALLED_VIA_SOFTWARE`.
2. Wire the provider into the portal/broker + Nuxel Camera shutter so the apps
   consume the real node + save photos (code pending; see below).
3. Fix `nuxel-camera-portal-impl` node-name match (`"fimc-is"` → `"exynos9820-csis"`)
   so GNOME Camera discovers the qualified node.
4. Launcher icons for both apps; remove stale GNOME Calls entries.
5. Gallery indexing of photos from both apps (canonical `pwa/nuxel-apps/photos` +
   `org.nuxel.Bridge` `camera.capture` / `media_store`).
6. Reboot persistence (runtime auto-activate + provider on demand).
7. Orientation/color optical verification by the owner (headless test shows the
   pixels are non-flat but cannot confirm the scene/white balance).

## Mission 12–16 boundaries (do not mark PASS)

This mission satisfies substantial portions of these missions early (RAW capture,
native ISP, PipeWire provider, portal, Software auth), but none are fully passed:
five-sensor support, full video+mic qualification, and the endurance campaign
remain separate gates. Mission 07 stays paused.

## BAM-O-METER (subjective)

7/10 — the two hardest blockers (working color pipeline + 401) are solved and
verified; remaining work is integration + owner-visible ceremony.
