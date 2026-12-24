# Mission 16 — independent Linux camera application compatibility (PARTIAL)

**Status: MISSION_16_BLOCKED — partial engineering pass (2026-12-24).**

The independent application path now works end to end for the core capture
gates on the physical Samsung Galaxy S10+ (`beyond2lte`, kernel
`4.14.253-g73727632c863-dirty #18`, boot `1bef27f4-7082-432f-bf22-0ccf4bd46220`,
reboots 0, flashes 0). The full acceptance matrix is **not** complete.

## Selected independent application

| Field | Value |
| --- | --- |
| Application ID | `org.gnome.Snapshot` |
| Name | Camera (GNOME Snapshot) |
| Upstream | GNOME Snapshot, https://gitlab.gnome.org/GNOME/snapshot |
| Maintainer | GNOME project |
| Version | 51.0 |
| Architecture | aarch64 (native) |
| Source | Flathub |
| Runtime | `org.gnome.Platform/aarch64/51` |
| Sandbox context | `shared=ipc; sockets=fallback-x11;pulseaudio;wayland; devices=dri; filesystems=xdg-videos/Camera:create;xdg-pictures/Camera:create` |

Rationale: genuine third-party GTK4/GNOME camera application, native aarch64,
uses the standard `org.freedesktop.portal.Camera` interface
(`IsCameraPresent`, `AccessCamera`, `OpenPipeWireRemote`) plus GStreamer
camerabin; supports photo capture, H264/MP4 (and VP8/WebM) video and
microphone audio. No `--device=all`, no host session bus, no Flatpak override
was added.

## Verified on the physical handset

- Launch through the normal Nuxel path (`Bridge /apps/exec` → `/usr/bin/flatpak
  run … org.gnome.Snapshot`); window `Camera` appears in the compositor.
- `IsCameraPresent=true`; AccessCamera granted from the portal permission
  store; `OpenPipeWireRemote` fd linked; Snapshot's PipeWire node
  `org.gnome.Snapshot` runs and is linked to the provider node
  `org.nuxel.Camera.main`.
- Live, moving Snapshots preview through the portal (dark room scene).
- **Photograph through Snapshot's own shutter**: 1920x1080 JPEG, Exif
  `software=org.gnome.Snapshot`, `model=Nuxel-Camera`, `orientation=upper-left`,
  `ffprobe mjpeg 1920x1080`, sha256 `fe014507…`.
- **Video + microphone through Snapshot's Recording mode**: 1920x1080 H264
  (7.86 s) + 44.1 kHz mono MP3 (8.10 s) MP4; audio astats Peak −37.5 dB,
  RMS −52.8 dB (real room microphone, not digital silence).

Evidence: `evidence/mission16/snapshot-capture-probe.txt`.

## Nuxel compatibility corrections (deployed, rollback-able)

1. `tools/s10plus/a29/nuxel-home-layout.sh` — the unquoted heredoc expanded the
   root session's `$HOME`, writing `/root/Pictures` into the nuxel user's
   `~/.config/user-dirs.dirs`. GLib/Flatpak therefore had no Pictures/Videos
   directory for the session user and Snapshot's GStreamer FileSink had an
   empty path. Fixed: quote the delimiter and repair a file naming another
   user's home (backup kept).
2. `services/nuxel-bridge/src/api.py` — `/apps/exec` now exports the session
   user's `XDG_PICTURES_DIR`, `XDG_VIDEOS_DIR` (and the other standard XDG
   user dirs) in the `systemd-run` launch environment; Flatpak propagates them
   into the sandbox.
3. `tools/s10plus/a45/nuxel-session.sh` — after a session restart the
   user session bus inode changes; WirePlumber's `support.dbus` connection is
   stale and its portal-permissionstore logs
   `wp_portal_permissionstore_plugin_lookup: assertion 'conn' failed`, hiding
   the camera from portal clients ("No Camera Found"). The session script now
   checks `busctl --user list` for the WirePlumber PID on the current bus and
   terminates it (the audio-session supervisor relaunches it with the live
   bus address).

Test harness: `tools/s10plus/a67/nuxel-touch-inject-persist.c`, a long-lived
INPUT_PROP_DIRECT uinput touch device. (The one-shot `nuxel-touch-inject`
destroy causes `evdev_release -> synchronize_rcu` in phoc, which wedges the
whole compositor on this kernel; the persistent device is never unplugged
during the test session.)

## Remaining gates (blocked)

- Five-role Snapshot photo+video matrix via `nuxel-camera-switch`, and the
  ≥60 s / ≥30 s / ≥15 s recording durations with A/V synchronisation
  measurement (≤100 ms offset, ≤50 ms drift).
- Permission denial/revocation as the `org.gnome.Snapshot` portal identity;
  microphone denial/revocation and privacy toggles.
- Application lifecycle: 20 launch/close cycles, 10 forced-termination
  recoveries, closure-during-recording, role transitions, arbiter with Nuxel
  Camera.
- Software centre discovery → install → drawer → launch → remove → reinstall
  for Snapshot (Flathub catalog search works; the install lifecycle through
  Software was not exercised).
- Gallery import, system regression sweep, final commit and push.

## Handover

The core independent-application compatibility is now demonstrably working:
portal camera → preview → photo → audiovisual recording with microphone,
through a sandboxed Flathub app launched by the normal Nuxel path. The next
session should drive Snapshot's camera-selector through the system role
mechanism (`nuxel-camera-switch`), run the 5-role matrix and the remaining
security/lifecycle/Software gates.
