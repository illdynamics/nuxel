# Mission 15 — real video + microphone recording (2026-12-25)

**MISSION_15_BLOCKED** (substantial engineering + recording evidence landed; the
mandatory synchronization, Gallery-playback, permission/recovery gates and the
GTK 60 s / 300 s endurance gates remain open). Mission 13 PASS and Mission 14
functional qualification are prerequisites and are retained; Mission 12
daylight optical calibration remains a separate, deferred gate.

## What was wrong and what was fixed (all deployed, source == device)

| # | defect | fix (source) |
|---|--------|--------------|
| 1 | `/api/v1/camera/record/{start,stop,status}` were routed only in `do_GET`; the Camera Web POST hit the generic `identity_required` 403 and no recording could start | `services/nuxel-bridge/src/api.py` — POST dispatch before the body/app_id identity binding; the app identity comes from the bearer session (`_camera_rec_identity`) |
| 2 | the HTTP bridge sandbox (`ProtectSystem=strict`, `ReadWritePaths=/run/nuxel`) rejected `/run/nuxel-camera-record` (EROFS) | control FIFO/MJPEG moved to `/run/nuxel/camera-record` |
| 3 | the recorder helper refused the bridge's `<final>.part` staging path (SystemExit → 0-byte recorder) | `camera_preview_stream.py` accepts the absolute `.part` path; the bridge `os.replace()`s after EOS/moov; the helper's preview stream is bounded (2 MiB) and `--max-seconds` now bounds preview-only helpers too |
| 4 | WebKitGTK does not abort a multipart `<img>` load when `src` is replaced → one orphaned `nuxel-camera-preview-stream.py` per reconnect | http-bridge tracks the live viewfinder helper: a new `/api/v1/camera/live` retires the previous one (6 leaked helpers × 50 % CPU observed and cleared) |
| 5 | GTK `CameraCaptureMeta` passed int width/height to a `sssssss` D-Bus method → silently skipped metadata; geometry came from the role table and claimed 1920x1080 for rear roles | `nuxel_camera_native.py` stringifies + parses the real JPEG SOF geometry; the bridge recorder reads width/height/duration from the finalized MP4 (`ffprobe`, bounded) and computes the orientation |
| 6 | Camera Web cache: `js/camera.js?v=…` is served `immutable` 1 year, so deployed JS never reached the WebView | version bumped in `index.html` (`mission15-1/2`) on every JS change |
| 7 | Camera Web policy timer killed the session on any transient bridge hiccup / provider idle wake; app resume did not reopen the camera | `camera.js`: offline answers are retried (no false permission loss), `!captureVerified` re-attaches the preview for up to 12 ticks before declaring unavailable; `nuxel:resume` re-opens the camera |

## Pipeline / codec decision

H.264 + AAC in MP4: `pipewiresrc (org.nuxel.Camera.main NV12) → videoconvert I420
→ tee → openh264enc (bitrate 2 Mbit/s, complexity low, GOP 30) → h264parse
(avc/au) → queue → mp4mux ← queue ← fdkaacenc 128 kbit/s ← audio/x-raw 48 kHz
S16LE stereo ← audioresample ← audioconvert ← queue ← pulsesrc (real
`alsa_input.hw_0_13`).  OpenH264/FDK-AAC are software encoders (no x264/AAC
plugin in the image); no hardware acceleration is claimed.  GTK records via this
tee'd GStreamer pipeline in the app process; Camera Web records through the
same helper owned by the root HTTP bridge (permission-bound, `.part` → atomic
`os.replace`).  Both are the SAME processed PipeWire camera + physical mic.

## Evidence collected (final deployed sources)

All files are in `/var/lib/nuxel/media/videos/Nuxel Camera/` (h264 1080x1920,
AAC 48 kHz stereo, `mp4mux`; orientation portrait — the calibrated provider
rotates every role upright).

| frontend | role | file | duration | notes |
|---|---|---|---|---|
| Camera Web | front_aux | `…104804Z-3e0da0efe9.mp4` | 18.50 s | first complete PWA recording (camera-path fixes) |
| GTK | front_main | `…105948Z-48115a5a6d.mp4` | 27.84 s | |
| GTK | rear_main | `…110100Z-e89ebbcf95.mp4` | 21.82 s | |
| GTK | rear_wide | `…110209Z-cb28ab36b1.mp4` | 23.04 s | |
| GTK | rear_tele | `…110310Z-9868eb2b74.mp4` | 22.72 s | |
| GTK | front_aux | `…110411Z-d765f7eb6c.mp4` | 22.34 s | |
| Camera Web | rear_main | `…115455Z-242b313ca4.mp4` | 19.36 s | |
| Camera Web | rear_wide | `…115553Z-0941c67337.mp4` | 19.41 s | |
| Camera Web | rear_tele | `…115648Z-476a97d4bc.mp4` | 19.35 s | |
| Camera Web | front_main | `…115742Z-cf8183ffe8.mp4` | 19.58 s | |
| Camera Web | rear_main (60 s+) | `…111123Z-94fe41ce48.mp4` | 67.99 s | |
| Camera Web | rear_main (60 s+) | `…114930Z-a04fdbe31f.mp4` | 66.90 s | sync-stimulus attempt |
| Camera Web | rear_main | `…111404Z-a448f0ee87.mp4` | 69.90 s | |
| Camera Web | rear_main | `…114636Z-fbd5c48a1f.mp4` | 80.47 s | |

Verified on the three initial files and spot checks: `ffprobe` video=h264
1080x1920, audio=aac 48000 stereo; full FFmpeg decode `-v error -f null -`
exit 0; `astats` Peak ≈ −33…−42 dB RMS ≈ −41…−48 dB (real room mic, not
silence); video packet pts monotonic (255 packets 0 non-monotonic), audio 867 /
0; frame-difference (64x36 gray) mean 0.03–0.72 (non-frozen, but the room has
little motion — see limitations); media index metadata: camera, 1080x1920,
portrait, real duration (ffprobe).

## Open / blocked gates (not PASS)

- **A/V synchronization measurement** — a real correlated stimulus was built
  and played (Mac full-screen white flash produced by a pre-mapped Tk window +
  a 1 kHz burst via `afplay`; and an MP4 stimulus via `ffplay -fs`).  The flash
  is detectable in the recording only when the Mac display is in the camera's
  view; the beep is only detectable at high playback volume
  (`afplay -v 200`).  In the last attempt (`a04fdbe31f`) two clean audio bursts
  were found at 8.9 s and 51.4 s (gap 42.5 s ≡ the 42 s stimulus gap) but the
  corresponding flash was only a +0.2/65 luminance step, too weak to time
  reliably; an earlier attempt (`f32fc48222`) had the flash step at 5.63 s
  (end 8.60 s) but the beep was below the noise floor.  No measured offset or
  drift is claimed.  A physically coincident reference (e.g. an owner clap in
  front of the camera) or moving the display fully into frame is still needed.
- **GTK 60 s recording** — the app's own recording cap is 75 s counted from
  stream start (`now - self._started > 75`), and three ~60 s GTK attempts ended
  with the app unit deactivating and the temp clip discarded (OpenH264
  `cmInitParaError` at stop, the same benign line that appears on successful
  short recordings).  All GTK recordings 20–28 s work.  Root cause of the long
  GTK stop failure not isolated.
- **300 s sustained recording** — not run (Camera Web bridge recorder supports
  `--max-seconds 300`, Camera Web auto-stops at 300 s, helper/bytes bounds in
  place; the GTK 75 s cap blocks a GTK 300 s).
- **Gallery video playback** — gallery camera-video thumbnail / media / list
  endpoints deployed (`api.py`), video thumbnail via ffmpeg, `photos.js` camera
  video viewer; the graphical playback with audible audio and persistence after
  restart were not verified in this run.
- **Permission / recovery matrix** — per-app camera and mic grants were
  exercised (CameraPWA microphone granted via permd; camera/mic denial paths
  exist in bridge and both apps); the full deny/restore/revoke-mid-record,
  forced-termination, encoder-failure and reopen matrix was not run.
- **Regression** — Mission 13 portal / Mission 14 photo-Gallery regressions not
  re-run after these changes; CPU/memory/thermal/dropped-frame measurements not
  taken (frame cadence observation: ~20 fps delivered vs 30 fps nominal in the
  Camera Web long recordings — openh264enc software; a dropped-frame budget).
- **Deployment parity**: verified for api.py, camera_preview_stream.py,
  nuxel_camera_native.py, camera.js, index.html (mirrors below).
- A network outage (~4 min twice) interrupted the run; the handset's wall
  clock jumped back ~20 s (NTP) mid-run.

## Source / device hashes (sha256 prefix)

api.py `96643224cc83590f` · camera_preview_stream.py `2975275a1967f34f` ·
nuxel_camera_native.py `d713f91869f39aec` · camera.js `49d5efbc4b907520` ·
index.html `a6b753ca038286a2` — identical on device.

## Rollback

Pre-Mission-15 copies are under
`/root/nuxel-camera-rollback/mission15-20261225T102926Z/` (the deployed set
before the first install) and `/root/nuxel-camera-rollback/mission15-…`
snapshots.  Restore the file to its `/usr/lib/…` / `/usr/share/…` path and
`systemctl try-restart nuxel-http-bridge.service nuxel-bridge.service`.

## SCP (private media, not in git)

```
scp nuxel-s10:"/var/lib/nuxel/media/videos/Nuxel Camera/nuxel-20261225T115742Z-cf8183ffe8.mp4" .
scp nuxel-s10:"/var/lib/nuxel/media/videos/Nuxel Camera/nuxel-20261225T115553Z-0941c67337.mp4" .
scp nuxel-s10:"/var/lib/nuxel/media/videos/Nuxel Camera/nuxel-20261225T114930Z-a04fdbe31f.mp4" .
```
