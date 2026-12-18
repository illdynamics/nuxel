# FIRST SIGHT — Owner BAM-A-LAM Ceremony (updated 2026-12-18 ~23:15 CET)

## What is now verified live (no owner needed)

The camera integration is code-complete and live-verified on kernel #16:

1. **Rear-main produces a genuine colour preview + photo.** The root provider
   `nuxel-camera-provider.service` publishes `org.nuxel.Camera.main`
   (`media.class=Video/Source`, `media.role=Camera`) from real S5K2L4 RAW10
   (2016x1512 GRBG) through a software-ISP demosaic. Measured ~28 FPS flowing
   frames, changing frame SHA-256 (proves non-static content), genuine JPEGs.
2. **The bridge truthfully reports it.** `CameraStatus.capture_verified` flips
   true only while the provider is genuinely DQBUFs frames (fresh per-frame
   marker); it flips false and cleans up (node released, sensor suspended) on
   stop. No fabricated readiness.
3. **The portal detects the qualified node.** `--selftest` = present=True,
   `exynos9820-csis capture` (was falsely NO_CAMERA on the stale `fimc-is` match).
4. **Software 401 is dead.** Mechanism deployed + negative cases verified
   (unauth=401, self-bootstrap=403, Security G0 ALL PASS). Flathub has
   `org.gnome.Snapshot` aarch64 51.0 with its `org.gnome.Platform/51` runtime
   already installed.
5. **Stale GNOME Calls removed** from the device registry (v24) + launcher wrapper.
   Nuxel Phone/radiod/oFono untouched.

## What the owner must still do (unlocked phone)

The following require an unlocked graphical session and the owner's hands (they
are permission-gated + optical):

1. Unlock the phone.
2. Open **Software** (Home app grid). It now mints a scoped `native-software`
   bearer automatically. Search "Camera" -> tap **GNOME Camera
   (org.gnome.Snapshot)** -> **Install**. Confirm queued->downloading->installed.
3. Confirm a **Camera (GNOME Camera)** icon appears; no stale **Calls** icon.
4. Open **Nuxel Camera** -> **Preview**. Grant camera permission at the consent
   prompt. Expect a **moving colour preview**. Point the rear lens at a lit,
   moving object. Tell me if the image is rotated the wrong way or colour-cast.
5. Tap **Photo**; confirm it saves and appears in **Gallery** with a thumbnail.
6. Open **GNOME Camera (Snapshot)**; confirm live preview + a photo via its own
   shutter (uses the standard camera portal; the same provider publishes the node).
7. Confirm both photos in **Gallery**.
8. Reboot once; confirm both camera apps + Flathub work with no manual SSH step.

## What I monitor during the ceremony

- `systemctl status nuxel-camera-provider` (node published / clean stop)
- `/run/nuxel-camera/provider-verified.json` (fresh sha256 + seq)
- `systemctl status nuxel-bridge` (CameraStatus capture_verified + Software job)
- `/sys/bus/i2c/devices/0-0010/power/runtime_status` (suspended after close)
- `journalctl -u nuxel-http-bridge` (flatpak install job + auth)

## Success markers still pending owner-visible acceptance

NOT emitted yet (owner/GUI-gated): `GNOME_CAMERA_INSTALLED_VIA_SOFTWARE`,
`NUXEL_CAMERA_REAL_PREVIEW_VERIFIED`, `GNOME_CAMERA_REAL_PREVIEW_VERIFIED`,
`*_PHOTO_GALLERY_VERIFIED`, `GNOME_CAMERA_LAUNCHER_VERIFIED`,
`FIRST_SIGHT_REBOOT_PERSISTENCE_VERIFIED`, `FIRST_SIGHT_BAM_A_LAM`.

Mechanism-level (emitted this session, not owner-visible): rear-main colour
pipeline + honest capture_verified + portal detection + provider service +
stale Calls removal + Software auth negative cases.
