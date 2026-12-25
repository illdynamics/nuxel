# Mission 15 — real video + microphone recording (2026-12-25)

**MISSION_15_BLOCKED** — one functional blocker remains (Gallery in-app `<video>`
playback stalls in the long-lived WebKitGTK WebProcess); all other functional
gates of Mission 15 are implemented and verified in this run.  Mission 13 PASS
and Mission 14 functional qualification are retained; Mission 12 daylight optics
remains a separate deferred gate.  The owner-authorized qualification deferrals
are recorded below as `DEFERRED_OWNER_AUTHORIZED`.

## What was wrong and what was fixed (all deployed, source == device)

| # | defect | fix (source) |
|---|--------|--------------|
| 1 | `/api/v1/camera/record/{start,stop,status}` routed only in `do_GET` (generic 403) | `api.py` POST dispatch + identity from the bearer session (`_camera_rec_identity`) |
| 2 | HTTP bridge sandbox rejected `/run/nuxel-camera-record` (EROFS) | control FIFO/MJPEG under `/run/nuxel/camera-record` |
| 3 | recorder helper refused the bridge's `<final>.part` staging path | `camera_preview_stream.py` accepts the absolute `.part` path; bounded preview file |
| 4 | WebKitGTK kept the old multipart `<img>` load → orphaned preview helpers | http-bridge retires the previous viewfinder helper on a new `/api/v1/camera/live` |
| 5 | GTK `CameraCaptureMeta` passed ints to a `sssssss` D-Bus method; geometry from the role table | `nuxel_camera_native.py` stringifies + parses the real JPEG SOF; bridge `ffprobe` metadata |
| 6 | Camera Web immutable JS cache | asset version bumped in `index.html` |
| 7 | Camera Web policy timer killed sessions on a transient hiccup; resume did not reopen | `camera.js` offline retry, preview re-attach, `nuxel:resume` reopen |
| **8** | **GTK long-recording blocker (60 s+):** the finalized MP4 travelled as a base64 `CameraCapture` D-Bus string; `/etc/dbus-1/system.d/org.nuxel.Bridge.conf` sets `max_message_size=10000000`, so beyond ~28 s the bus closed the client connection (`g-io-error-quark: connection is closed (18)`) and the temp clip was discarded | **staged file publication**: the app's GStreamer `filesink` writes straight into the shared same-filesystem staging dir `/var/lib/nuxel/media/.staging` (root:nuxel 0770, provisioned by `nuxel_camera_provider.py` + tmpfiles.d); on EOS the muxed file is renamed `<nonce>.mp4` and the bridge publishes it by NAME via the new D-Bus method `CameraCaptureFile` (`bridge.py`) → `MediaStore.save_staged()` (`media_store.py`): bare-name validation, O_NOFOLLOW + regular-file fstat, owner must be the session user, bounded size, streaming sha256, atomic `os.replace` (no copy, no in-memory buffer). App: `_staged_recording_target`, chmod 0640, orphan sweep >1 h; bridge: startup `sweep_staging`.  The legacy ≤32 MiB base64 path remains only as a fallback when the staging dir is absent. |
| **9** | GTK auto-stop 75 s counted from *preview* start, not recording start | recording start tracked in `_rec_started`; staged recordings auto-stop at 90 s |
| **10** | Permission-store ACL: a bridge grant persist atomically replaced the file as `nuxel-bridge:nuxel-bridge 0640`; portal.py (uid nuxel) then could not read/revoke (`nuxel-portal: Failed to read permissions for nuxel-camera: [Errno 13] Permission denied`), so the portal and bridge disagreed | `bridge.py` `_persist_grant` always `setfacl -m u:nuxel:rw- -m u:nuxel-bridge:rw-` after the replace (the bridge owns the file) |
| **11** | Live revocation ignored: `_check_capability` merged the pre-reload in-memory snapshot back over the reloaded store, resurrecting a grant the portal had just revoked on disk | `bridge.py` `_check_capability`: the on-disk store is authoritative; in-memory grants are merged only for apps with no permission file |
| **12** | Gallery video viewer used `blob:` URLs; WebKitGTK 2.54 stalls a blob `<video>` (readyState 0, NETWORK_LOADING, no error) although it plays the same bytes from HTTP | `photos.js` `directVideoUrl()`: video streams from the same-origin bridge proxy `/api/v1/gallery/camera-media?...&t=<page token>` (or `/api/v1/storage/file?...&t=`); `api.py`: `?t=` accepted for the gallery media routes (`_verify_auth` allow-list + `_query_session_token` + identity check in `_authorize_gallery_media`) — same one-purpose app-bound credential the Camera Web viewfinder uses, Photos identity + launcher issuer still enforced |
| **13** | `/gallery/camera-media` answered with a full 200 buffer and no Range support; the WebKit GStreamer player errored partway | `api.py` `_stream_media_file()`: file streamed from disk with HTTP Range (206 / Content-Range / Accept-Ranges / 416); `_send_gallery_camera_media` uses it |
| 14 | Photos PWA cache | `photos.js?v=mission15-video-direct-1`, SW cache `nuxel-photos-v9-m15-video` |

## Pipeline / codec decision

H.264 + AAC in MP4 (fragmented, `fragment-duration=2000`):
`pipewiresrc (org.nuxel.Camera.main NV12) → videoconvert I420 → tee → openh264enc
(2 Mbit/s, complexity low, GOP 30) → h264parse (avc/au) → queue → mp4mux ← queue ←
fdkaacenc 128 kbit/s ← audio/x-raw 48 kHz S16LE stereo ← audioresample ←
audioconvert ← queue ← pulsesrc (real `alsa_input.hw_0_13`).  OpenH264/FDK-AAC are
software encoders (no hardware acceleration claimed).  GTK records via this tee'd
GStreamer pipeline in the app process; Camera Web records through the same helper
owned by the root HTTP bridge (permission-bound, `.part` → atomic `os.replace`).

## New evidence in this run (2026-12-25, after the fixes above)

All in `/var/lib/nuxel/media/videos/Nuxel Camera/` (H.264 1080x1920, AAC 48 kHz
stereo, mp4, portrait, metadata in `media-index.json`).

| frontend | camera role | file | duration | size | audio (volumedetect) | frame-diff / block-max |
|---|---|---|---|---|---|---|
| GTK | front_main (S5K3J1) — **long_recording regression** | `nuxel-20261225T124316Z-7cb0f47649.mp4` | **69.71 s** | 18.5 MB | mean −39.7 dB, max −1.8 dB | mean 0.081 (static room) |
| GTK | **rear_main (S5K2L4)** | `nuxel-20261225T124529Z-9e21df0e17.mp4` | 18.61 s | 4.86 MB | mean −37.2 dB, max −10.5 dB | mean 0.535, p90 1.42, max 3.55; 106/553 pairs > 1.0; block-max mean 36.3 |
| GTK | **rear_wide (S5K3P9)** | `nuxel-20261225T124745Z-7dda99a2f0.mp4` | 19.17 s | 5.08 MB | mean −36.0 dB, max −15.7 dB | block-max mean 11.5 (localised motion; frame-mean 0.05) |
| GTK | rear_wide retry (bounded retry) | `nuxel-20261225T124927Z-1e0714b849.mp4` | 33.74 s | 8.92 MB | mean −39.0 dB, max −17.1 dB | block-max mean 11.5, max 33.3 |
| GTK | **rear_tele (S5K3M3)** | `nuxel-20261225T125139Z-871dce20d7.mp4` | 36.84 s | 9.62 MB | mean −37.7 dB, max −16.9 dB | mean 0.286, max 2.54; 38/1097 pairs > 1.0; block-max mean 17.0 |
| GTK | rear_tele (post-cancel-recovery recording) | `nuxel-20261225T132020Z-c53198e321.mp4` | 26.99 s | 7.12 MB | mean −38.0 dB, max −16.8 dB | — |

Every file above: `ffprobe` h264 1080x1920 + aac 48000 stereo, MP4; `ffmpeg
-v error -i … -f null -` exit 0; video/audio packet PTS monotonic (0
non-monotonic); metadata written (`camera`, `duration`, `width`, `height`,
`orientation`); mode 0640.  The three rear recordings were taken with the
handset turned around facing the owner (owner moving naturally in front of the
cameras); movement was quantified per 12x12 block (frame-mean alone understates
it in the dark scene — the owner occupies a small part of the frame).

The GTK **69.71 s** clip is the mandatory long-recording regression: recorded in
the GTK app (14:42:50 → 14:43:16), stopped with a tap, the app stayed alive,
`Saved nuxel-20261225T124316Z-7cb0f47649.mp4` shown, file in the canonical store,
independent decode OK.  Before fix #8 three GTK ~60 s attempts died at stop with
the D-Bus connection closed and no file.  (A standalone GStreamer run of the
same pipeline confirmed EOS/mp4mux finalisation itself takes ~50 ms at 62 s.)

## Gallery (Mission 15 §04)

Verified: recordings from both frontends appear automatically in the Gallery
(`org.nuxel.Photos`): 43 camera videos listed (`/gallery/camera-list`), grid
cells `camera:<id>` present; camera video thumbnails (`/gallery/camera-thumbnail`)
return a real JPEG (11 215 B, FF D8); metadata (duration/width/height/orientation);
authenticated media bytes (`/gallery/camera-media`) = 200 video/mp4 with the
Photos bearer, 401 anonymous, 403 for another app; `?t=` page-token path:
Photos 200, other app 403, anonymous 401.

Graphical playback: after fix #12/#13 the viewer creates a `<video>` with the
same-origin URL, `readyState 4`, `duration 18.597 s`, 1080x1920, `muted=false`;
`play()` advances currentTime (0 → 4.3 s … 11.8 s), pause/resume works, and a
muted standalone WebKitGTK test plays the same file to the end (18.597 s).
**In the long-lived launcher WebProcess the pipeline stalls partway** (currentTime
frozen at 7.6 s with `buffered.end = duration`, readyState 2; a subsequent seek
errors).  Four evidence-backed approaches were tried (blob URL → stalls at
readyState 0; HTTP URL without Range → errors ~11 s; HTTP URL with Range → plays
then stalls ~7.6 s; muted / preload=auto → still stalls in that process) while a
fresh standalone WebKit process plays the same HTTP URL to the end.  This is
recorded as the remaining functional blocker (WebKitGTK GStreamer media state in
the long-lived launcher process), not deferred.

## Privacy / recovery (Mission 15 §05) — verified with short targeted recordings

| test | result |
|---|---|
| camera permission denied (portal `RevokePermission nuxel-camera camera`) | GTK app: "Permission denied for camera:capture"; no preview, no staging file, no recording |
| permission restoration (grant restored) | Preview → "Live preview" (real frames) |
| microphone permission denied (portal revoke) | Record tap → "Permission denied for microphone"; no staging file, no media published |
| live revocation during recording | recording started (staged `.part`), portal camera revoke → "Camera unavailable or permission revoked", staged `.part` removed, nothing published, no new media |
| recording cancellation | in-app/system-bar close during recording → app exits, staged file removed, nothing published, 0 PipeWire links to the camera node |
| application termination (SIGKILL during recording) | app gone, 0 PipeWire links to the camera node, no orphan encoder (in-process GStreamer), orphan staged `.part` (never published; swept after 1 h by app/bridge) ; cleaned in this run |
| recording failure recovery + subsequent successful recording | new GTK recording after the kill: `nuxel-20261225T132020Z-c53198e321.mp4` 26.99 s, decode OK, mode 0640, audio mean −38 dB |
| privacy indicator | GTK app shows "● Camera active" only while its stream is open; after close, camera node has 0 links; provider idles (STREAMOFF after 5 s) |
| existing user media | unchanged (44 mp4 in the index at hand-off; no deletes) |
| camera release / reacquisition | after each close/revoke the provider re-acquires on the next Preview (verified repeatedly in the sequence above) |

## Security fixes that came out of the permission tests

* `bridge.py _persist_grant`: ACL for `nuxel`/`nuxel-bridge` after the atomic
  replace (fix #10).
* `bridge.py _check_capability`: the disk store is authoritative — a portal-side
  revoke is no longer undone by the in-memory snapshot (fix #11).
* `CameraCaptureFile`: bare staged name, O_NOFOLLOW, regular-file check, owner
  must be the session user (uid nuxel), size cap, capability + privacy +
  microphone gates, Photos identity/launcher for `?t=` media.  Negative tests:
  traversal (`../x.mp4`), slash, missing, symlink, root-owned staged file, other
  app identity → all refused with the expected error codes.

## Owner-authorized deferrals (Mission 15 §06)

| gate | state |
|---|---|
| precise physical A/V offset measurement | **DEFERRED_OWNER_AUTHORIZED** (Mission 17) |
| A/V drift qualification over 60 s | **DEFERRED_OWNER_AUTHORIZED** (Mission 17) |
| full repeated ten-combination recording matrix | **DEFERRED_OWNER_AUTHORIZED** (Mission 17) |
| exhaustive extended recording acceptance | **DEFERRED_OWNER_AUTHORIZED** (Mission 17) |
| 300 s sustained recording qualification | **DEFERRED_OWNER_AUTHORIZED** (Mission 17) |
| final comprehensive performance qualification | **DEFERRED_OWNER_AUTHORIZED** (Mission 17) |
| final optical quality acceptance (Mission 12 daylight) | **DEFERRED_OWNER_AUTHORIZED** / pending physical light |

No synchronization number is inferred from matching stream durations.

## Remaining functional blocker

* **Gallery in-app `<video>` playback stalls in the long-lived launcher
  WebKitGTK WebProcess** (see §Gallery).  Loading, duration, thumbnails,
  metadata, auth, play/pause/resume start are verified; playback completion and
  seek are not.  A standalone WebKitGTK process plays the same HTTP URL to the
  end, so the defect is in the launcher WebProcess media pipeline state.

## Security / integrity notes

* No permission bypass, no weakened auth: the `?t=` path is the same app-bound
  per-session token the Camera Web viewfinder already used (Photos identity +
  launcher issuer required), anon → 401, other app → 403.
* `nuxel-portal` reads/revokes the permission store again (ACL restored); the
  bridge's in-memory grants no longer override a portal revoke.

## Source / device hashes (sha256 prefix, identical source == device)

api.py `a12ee0b4f1048bed` · bridge.py `7549ec1a444c01b4` · media_store.py
`efe9fc03ea0a29d5` · nuxel_camera_native.py `92f88f5273268f87` ·
nuxel_camera_provider.py `32a651e2672b4676` · photos.js `8b7222a0437e3d8d` ·
photos/index.html `9cec7f8cb30fdabe` · photos/sw.js `1550aa473d4f2330` ·
tmpfiles-nuxel-portal-doc.conf `974d8f588209fd25`.

## Rollback

Pre-Mission-15 copies: `/root/nuxel-camera-rollback/mission15-20261225T102926Z/`
and the pre-this-run snapshot `/root/nuxel-camera-rollback/mission15b-20261225/`
(bridge.py, media_store.py, nuxel_camera_native.py, nuxel-portal-doc.conf,
org.nuxel.Bridge.conf).  Restore to `/usr/lib/…` / `/usr/share/…` / `/etc/…`
and `systemctl try-restart nuxel-http-bridge.service nuxel-bridge.service`
(+ `nuxel-camera-provider.service`).

## Reboots / flashes

0 reboots, 0 flashes (kernel `4.14.253-g73727632c863-dirty #18`, boot
`1f103c82-cf2d-4737-b675-cbc9b9342752`).

## SCP (private media, not in git)

```
scp nuxel-s10:"/var/lib/nuxel/media/videos/Nuxel Camera/nuxel-20261225T124529Z-9e21df0e17.mp4" .   # rear_main 18.61 s
scp nuxel-s10:"/var/lib/nuxel/media/videos/Nuxel Camera/nuxel-20261225T124745Z-7dda99a2f0.mp4" .   # rear_wide 19.17 s
scp nuxel-s10:"/var/lib/nuxel/media/videos/Nuxel Camera/nuxel-20261225T125139Z-871dce20d7.mp4" .   # rear_tele 36.84 s
scp nuxel-s10:"/var/lib/nuxel/media/videos/Nuxel Camera/nuxel-20261225T124316Z-7cb0f47649.mp4" .   # GTK 69.71 s long recording
```

## Mission 21 deployment reconciliation (2026-12-25 23:04 CET)

`nuxel_camera_provider.py` was updated during Mission 21 with opt-in
`NUXEL_CAMERA_GPU` / `NUXEL_CAMERA_FULL_FPS` forwarding only; default CPU
arguments and behavior are unchanged.  Deployed SHA-256 is
`36636a916f0e97b4f34cc227d5ba81c227da4bdf4e385244af901fb5a6e49596`
(rollback copy in `/root/nuxel-camera-rollback/mission21-20261225/`).
Mission 15's Gallery playback blocker is unchanged and still recorded above;
Mission 21 is `MISSION_21_BLOCKED` pending the gates in
`docs/camera/mission21-accelerated-pipeline-acceptance.md`.
