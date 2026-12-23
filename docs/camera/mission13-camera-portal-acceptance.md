# Mission 13 — camera portal qualification checkpoint

**Status: MISSION_13_BLOCKED — not accepted.** This file records the final
implemented and deployed corrections from the 2026-12-23 continuation and the
remaining physical gates. No synthetic or root-only stream is treated as
application acceptance.

## Session bus / consent root cause (fixed)

`nuxel-portal.service` ran as uid 1000 but its systemd mount namespace showed
`/run/user` as an inaccessible tmpfs shadow. Two independent unit directives
caused the failure on this systemd 258 / 4.14 handset:

1. `ProtectHome=yes` made the user session socket inaccessible even when the
   runtime directory was present; setup failed with
   `org.freedesktop.DBus.Error.AccessDenied`, then the portal denied by default.
2. `ReadWritePaths=/var/lib/nuxel/permissions /run/user` declared the parent
   runtime path rather than the per-user runtime directory.

The production correction is in
`services/nuxel-portal/systemd/nuxel-portal.service`: `ProtectHome=read-only`
(the same hardening level used by `nuxel-consent-agent.service`),
`ReadWritePaths=/run/user/1000 /var/lib/nuxel/permissions`, and bounded restart
limits for controlled recovery tests. The installed unit is the same file.

Evidence from the final deployed unit: in ten controlled restarts, the portal
namespace bus inode matched the host `/run/user/1000/bus` inode
`54658` for 10/10 runs (`PORTAL_SERVICE_RESTART_RECOVERY=10/10`). A live
`RequestMicrophone` from `nuxel-camera` reached `org.nuxel.PhoshAgent` and
returned `granted=true, duration=always`.

## Camera portal architecture (fixed / deployed)

- The camera provider remains the single root native producer:
  `nuxel_camera_provider.py` -> `nuxel-isp` -> PipeWire node
  `org.nuxel.Camera.main`.
- The standard XDG backend is
  `/usr/libexec/nuxel/nuxel-camera-portal-impl`, owning
  `org.freedesktop.impl.portal.desktop.nuxel`, and implements
  `org.freedesktop.impl.portal.Camera` (`AccessCamera`,
  `OpenPipeWireRemote`, `IsCameraPresent`, `version`).
- The old chooser ownership collision at the same bus name was removed from
  the camera path. The installed D-Bus activation descriptor and portal
  descriptor point at the camera backend:
  `/usr/share/dbus-1/services/org.freedesktop.impl.portal.desktop.nuxel-camera.service`
  and
  `/usr/share/xdg-desktop-portal/portals/nuxel-camera.portal`.
- The backend is installed by `shell/nuxel-camera-portal/install-camera-provider.sh`;
  the installer restarts the session portal frontend so a previously cached
  stub cannot survive an upgrade.
- `nuxel-camera-portal-impl` uses the canonical camera permission through
  `org.nuxel.Bridge` and only starts the provider after authorization. It is
  fail-closed on a missing permission service.

## Qualitatively verified in this continuation

- Physical rear-main portal stream through the real xdg-desktop-portal
  interface returned 116 NV12 1920x1080 frames at 30/1 over a 5-second probe
  (23.2 fps measured by GStreamer; `pts_invalid=0`, `pts_dup=0`,
  `pts_backward=0`). The 62-second five-sensor matrix and applications still
  require rerun after the final deployment.
- Source/unit checks and `git diff --check` pass.

## Remaining Mission 13 gates (not complete)

The final artifact set was not physically qualified across all ten
`nuxel-portal` restarts with a consent request after every restart; the five
camera 62-second authorized streams; the three real graphical applications
(20 open/close cycles); service/provider/consumer crash recovery; microphone
sample delivery, denial, revocation, and simultaneous camera + microphone;
privacy indicators, lock/unlock, orphan lease cleanup, or the full system
regression matrix. Mission 12 optical acceptance remains a separate gate.

Do not promote this checkpoint to `MISSION_13_PASS`.
