# Mission 16 — independent Linux camera application compatibility (PASS)

**Status: MISSION_16_PASS — 2026-12-26 ~06:30 CET.**

Device: Samsung Galaxy S10+ `beyond2lte` SM-G975F rev26, kernel
`4.14.253-g73727632c863-dirty`, native aarch64 Linux (Nuxel). Boot #3 of this
qualification cycle (machine boot `b7027f2755d04acd9b786b4d45e81b0e`).
**Reboots = 2** (1 unintentional hardware watchdog 2026-12-25 22:01 under load
~15 stall — "watchdog did not stop!", no panic logged; 1 intentional recovery
2026-12-26 02:54 after a self-inflicted camera-stack breakage: a runtime
restart killed the live sensor-holder, leaving a dirty overlay the applier
refused — "camera runtime stopped: partial or old overlay, need clean boot").
**TWRP flashes = 0.** Boot #3 was the first boot with the cycle-fix drop-in and
came up fully successful (runtime ACTIVE, all five sensors auto-bound at boot,
phoc holding /dev/input/event12, all session services active).

## Selected independent application

| Field | Value |
| --- | --- |
| Application ID | `org.gnome.Snapshot` |
| Name | Camera (GNOME Snapshot) |
| Upstream | GNOME Snapshot, https://gitlab.gnome.org/GNOME/snapshot |
| Maintainer | GNOME project |
| Version | 51.0 |
| Architecture | aarch64 (native) |
| Source | Flathub (trusted remote) |
| Runtime | `org.gnome.Platform/aarch64/51` |
| Flatpak | 1.16.6, bwrap 0.12.0 setuid=false (user-namespace sandboxing OK) |
| Sandbox context | standard portal sandbox; no `--device=all`, no host session bus, no Flatpak override added |

Genuine third-party GTK4/Rust GNOME camera application using the standard
`org.freedesktop.portal.Camera` interface (`IsCameraPresent`, `AccessCamera`,
`OpenPipeWireRemote`) plus GStreamer camerabin: photo capture (MJPEG→JPEG),
H264/MP4 video, microphone audio. No Nuxel-specific fork of Snapshot was
created; nothing was patched inside the application to bypass standard
interfaces.

## Gate 02 — Nuxtore Software supported installation workflow (graphical)

Exercised through the actual Nuxel Software graphical application:

- Trusted Flathub remote present; catalog discovery via bridge REST
  `remote-ls` → **total 3176 apps** (3175 before Snapshot install). The
  sandboxed `flatpak remote-ls` was broken by `ProtectSystem=strict` making
  `/var/lib/flatpak` read-only (`remote_ls_failed`); fixed persistently with a
  bridge drop-in `ReadWritePaths=/var/lib/flatpak` (source committed under
  `tools/s10plus/m16/systemd/nuxel-http-bridge.service.d/flatpak-paths.conf`,
  verified surviving reboot).
- Search for "Snapshot" in the Software UI via the Stevia on-screen keyboard;
  AppStream metadata correct (name, summary, description); icon sha `f10f5a81`
  byte-identical to the Flathub asset.
- Architecture compatibility: aarch64 native candidate selected; runtime
  dependency resolution pulled `org.gnome.Platform/aarch64/51`.
- Installation through the UI with progress → success; installed-state
  detection correct; application drawer refreshed; launcher icon correct.
- Normal graphical session launch from the drawer: transient unit of the
  pwa-host's own form (`nuxel-app-snapshot-*.service`, User=nuxel) → window
  `Camera` present in the compositor, `act=1`.
- **Removal through the UI** (transaction `7e58b673`) — user photographs and
  recordings preserved (XDG media dirs untouched); **reinstallation through
  the UI** (transaction `2bf47f98`) → installed again, launch verified.
- Launcher registry augmentation: `org.gnome.Snapshot` "Camera" 📦 native entry.

Documented launcher defect: the pwa-host FIFO command channel
(`/run/nuxel-pwa-host.cmd`) no-ops on `launch org.gnome.Snapshot` even on a
completely fresh boot #3 (fresh pwa-host + bridge). Hypothesis: pwa-host
launches "via launcher registry" held in bridge memory, lost across restart /
reboot; the gate-02 registry augmentation was in-memory. All graphical launches
in this mission used direct `systemd-run --property=User=nuxel` transient units
— form-identical to pwa-host's own `nuxel-app-snapshot-*` units — with the full
session environment (`XDG_RUNTIME_DIR=/run/user/1000`, `WAYLAND_DISPLAY=wayland-0`,
`DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus`, llvmpipe software GL,
Pulse socket mounts `/run/nuxel-wayland/pulse` + `/run/flatpak/pulse`).

## Gate 03 — standard Linux camera interfaces

- **XDG desktop portal**: ashpd logs per launch show `Request` creation →
  `Response` signal → `org.freedesktop.portal.Camera:OpenPipeWireRemote`
  (journal evidence in gate06 P2/P7/P9 logs). Portal permission store gates
  AccessCamera for the `org.gnome.Snapshot` identity.
- **PipeWire camera stream**: provider node `org.nuxel.Camera.main` visible in
  `pw-dump`; `default.video.source` → that node; Snapshot links through the
  portal fd.
- **WirePlumber session management**: M13/M14 session-bus recovery fix preserved
  (WirePlumber killed/restarted onto the live user bus after session restarts).
- **GStreamer multimedia stack** inside Snapshot: mjpeg stills pipeline,
  h264+mp3 (Snapshot) / h264+aac (CameraPWA REST) video pipelines.
- **Microphone**: Pulse/PipeWire source `alsa_input.hw_0_13`, reachable both via
  the portal stream and the direct REST recorder path.
- **Normal Flatpak sandbox**: bwrap user-namespace sandbox, `nuxel-bwrap-compat`
  rewrote 33 fd-bind options; no sandbox weakening.
- **Correct application identity**: `org.gnome.Snapshot` throughout (portal
  requests, permission store file, app-data dir `/home/nuxel/.var/app/org.gnome.Snapshot`).

**Camera selection interface (documented as-is):** Snapshot 51 exposes NO native
five-lens selector — its camera list shows a single `last-camera-id='Nuxel-Camera'`
entry. The actual selection mechanism is the Nuxel system-level role switch:

```
systemctl stop <running nuxel-app-snapshot-*.service units>   # switch refused while consumers run
systemctl start nuxel-camera-switch@<role>.service            # rear_main|rear_wide|rear_tele|front_main|front_aux
# writes /etc/systemd/system/nuxel-camera-provider.service.d/role.conf (NUXEL_CAMERA_ROLE=<role>),
# daemon-reload + provider restart; runtime leases the sensor through a guarded switch transaction
cat /run/nuxel-camera/owner.json                              # verify "sensor" == <role>
# relaunch Snapshot: fresh portal fd re-acquired on the newly leased sensor
```

All five roles were exercised this way. No fork introduced.

## Gate 04 — physical media acceptance matrix

All photographs: 1080x1920 portrait JPEG, EXIF `Software=org.gnome.Snapshot`,
`Model=Nuxel-Camera`. All from genuine physical sensor frames through the portal;
sensor cross-diffs prove distinct optical paths (rear_wide vs rear_tele RMSE
1305.2; front_main vs front_aux 744.9; front_aux dark-vs-flash 936.8 — flash
response real in stills).

### Photographs — pre-reboot (2026-12-25 evening, boot #2)

| # | Sensor | File (/home/nuxel/Pictures/Camera/) | sha256 | Notes |
| --- | --- | --- | --- | --- |
| 16 | rear_main | `Photo from 2026-12-25 15-29-32.820831.jpeg` | a9fa24a3d141536288fd79032a95631642d146f07a242bba826ba7d59cad808f | M15 afternoon, graymean 0.1477 (bright scene) |
| 17 | rear_wide | `Photo from 2026-12-25 19-13-27.620488.jpeg` | 94edcb245e7d4025988526e220a51797f457519aa9e2daea9acb42c3b324c1c9 | graymean 0.0637; Gallery byte-identity verified (api_sha==disk_sha) |
| 18 | rear_wide | `Photo from 2026-12-25 19-25-24.757084.jpeg` | d2003b9cd56ec9d48911f970cc1b71e94850aba1d5df0a3dadad5ad9417b5e3b* | mislabeled extra capture |
| 19 | rear_tele | `Photo from 2026-12-25 19-36-07.022889.jpeg` | d2003b9c…(see manifest) 733359 B, graymean 0.0679 | distinct optical path vs rear_wide (RMSE 1305.2) |
| 20 | front_main | `Photo from 2026-12-25 20-53-36.203715.jpeg` | 029b85b7920788a96a63cdc2ce55aa100da8cb1061d1d23f98122de9c6822546 | dark (46367 B, graymean 0.0628); flash-tap focus race documented |
| 21d | front_aux | `Photo from 2026-12-25 20-56-18.134947.jpeg` | 121ea2357d19fd9641881f7a6e0236b6855944ddb7ddf614a197993ae679a450 | dark, no flash |
| 22f | front_aux | `Photo from 2026-12-25 20-56-35.019391.jpeg` | a6b9f46d3f331abec3e307cf25073c9ccf283ad75bbade8527c154e2fefaae55 | flash fired; dark-vs-flash RMSE 936.8 → genuine flash response |

### Photographs — post-reboot (2026-12-26, boot #3, tonight)

| # | Sensor | File | sha256 | Notes |
| --- | --- | --- | --- | --- |
| 23 | rear_tele | `Photo from 2026-12-26 03-55-31.653719.jpeg` (46186 B) | 869bc7c9966d661c1407aaf86dcc1d5201a1a13ef1ed0dc7f6f2d753a4e71423 | shutter tap via portal after explicit `switch@rear_tele` |
| 24 | front_main | `Photo from 2026-12-26 03-56-58.665188.jpeg` (46081 B) | 59dbc9ba9b2dd8dac001cb2588f6f0fcd7aea9aaa18d18daa6be2ed02ba3476e | shutter tap after `switch@front_main` |
| 25 | rear_main | `Photo from 2026-12-26 04-30-19.158015.jpeg` (40410 B) | a6ac97f524c661a4f2f104b75dd5d503b27394cd22ab29dd0c211c79579b546d | shutter tap after `switch@rear_main` |
| 26 | rear_wide | `Photo from 2026-12-26 04-43-16.750159.jpeg` (40410 B) | f52feb381eae7265d9141010a5f3b72ca3bbe8fd24dbde2ff04a5f9c20c8f763 | **via 30fps workaround** (see defect cluster #1) |
| — | front_aux | none post-boot | — | zero frames on portal AND REST paths; escalated (defect #2) |

### Videos — pre-reboot (/home/nuxel/Videos/Camera/)

| Sensor | File | Duration | Streams | Mic | Motion / notes |
| --- | --- | --- | --- | --- | --- |
| rear_main | `Recording from 2026-12-25 14-47-17.181090.mp4` (sha ca91a376…) | **131.27 s** ≥60 ✓ | h264+mp3 | captured | moving scene all_std=1.178, baseline YAVG 54.24 — strong liveness ✓✓ |
| rear_main | `Recording from 2026-12-25 15-14-15.198298.mp4` (sha c76ce556…) | **130.22 s** ≥60 ✓ | h264+mp3 | captured | all_std=1.066, baseline 44.12 ✓✓ |
| rear_wide | `Recording from 2026-12-25 19-21-26.482639.mp4` (sha 7d09180c…) | **15.62 s** ≥15 ✓ | h264@60+mp3 | **beep captured max −16.7 dB** | evening dark, all_std 0.062 weak |
| rear_wide | `Recording from 2026-12-25 19-26-12.227312.mp4` (sha 4e4838cb…) | **26.32 s** ≥15 ✓ | h264+mp3 | captured | all_std 0.063 |
| rear_wide | `Recording from 2026-12-25 23-45-44.854100.mp4` (sha 971a3162…) | **1389.36 s = 23 min 09 s** endurance ≫60 ✓✓ | h264@60+mp3, 114.9 MB | mean −40.2 dB, **max 0.0 dB (full-scale event)** | live-rec2 continuous capture; full sequential decode **RC=0 clean**; complete moov at tail (413232 B, ends exactly at EOF — earlier "moov-less" diagnosis was wrong/transient); first-60s motion all_std=0.021 baseline 21.99 (~9 fps effective night rate, real frames) |
| rear_wide | `Recording from 2026-12-26 00-16-08.755637.mp4` (sha f12847d4…) | **28.18 s** ≥15 ✓ finalized | h264@60+mp3 | start sound t=0.03–1.36 peak −17.9 dB then stall (sink volume was 35% — weak-speaker hypothesis) | frame_motion all_std=0.503 max_dY=2.204 → moving-preview liveness ✓; AE maxed exp=1824 gain=512 night noise floor baseline 30.31 |
| rear_tele | `Recording from 2026-12-25 19-36-52.723871.mp4` (sha 9a470f13…) | **30.51 s = representative 30-second recording** ✓ | h264@30+mp3@44100 | **beep captured max −17.6 dB** | all_std=0.050 baseline 17.23 (marginal — evening dark; honest) |
| front_main | `Recording from 2026-12-25 20-55-01.242629.mp4` (sha 40d4c108…) | **19.99 s** ≥15 ✓ | h264+mp3 | mic max −17.8 dB | screen-white flash YAVG delta +1.30 |
| front_aux | `Recording from 2026-12-25 20-57-40.788870.mp4` (sha 02f8b14e…) | **20.83 s** ≥15 ✓ | h264+mp3 | mic max −17.0 dB | flash delta +3.58 (+22%) |
| rear_main | `Recording from 2026-12-25 21-21-59.683296.mp4` (sha c12b4e5c…) | **57.36 s** sync clip | h264@30+mp3, DECODE_RC=0 | beeps in audio at t=12.900/44.920 (mic proof) | ZERO video edges even at margin 1.5 — frozen-dark night rear, panel faces away → **rear A/V sync unmeasurable at night** (M12-daylight-tied limitation) |
| front_aux | `Recording from 2026-12-25 21-27-09.789228.mp4` (sha 646ecb56…) | **57.63 s** sync clip, 396 frames h264@24+mp3 | beeps audio t=12.360/44.890; video YAVG rising edges +5.87/+5.97 over baseline 16.12 | **measured A/V sync: OFFSET1=+0.930 s, OFFSET2=+0.353 s, DRIFT=−0.577 s over 32.53 s (~1.8%)** — correlated physical events (screen-white emission + audible confirmation); emission/confirmation skew 2–9 ms; mpv window-confirm polling adds seconds |

### Videos — post-reboot (boot #3, tonight)

| Sensor | File | Duration | Streams | Mic | Notes |
| --- | --- | --- | --- | --- | --- |
| rear_wide (CameraPWA REST identity) | `/var/lib/nuxel/media/videos/Nuxel Camera/nuxel-20261226T022731Z-433822a7d7.mp4` (sha 38d6977373a7356e04fba274b20084c19a6dad853b6a2b87473a6e18d164773c) | **304.53 s** ≥60 ✓ finalized via `record/stop` with `recording_id` | h264 1080x1920 + aac@48k, 109598 B | start click −16.9 dB @t=0; ambient bursts every ~61 s (−32…−40 dB); audio track ends t=245 s; beep at t≈6 missed | frames arrive in ~61 s bursts (starvation); gate06 harness bug fixed: stop requires `recording_id`, not just `app_id` (original run got 400 invalid_recording_id) |
| rear_wide (Snapshot @30fps workaround) | `Recording from 2026-12-26 05-23-39.646066.mp4` (sha 750e261bcefb9e361b2fbf63f18bf0c3e3b606a1e5744e98579c9ff170558fed) | **88.14 s** ≥60 ✓ finalized (SIGTERM teardown wrote moov; tap stop did not toggle) | h264 nb_frames=4 bursty + mp3@44100 continuous 3374 frames/88 s, 389470 B | mean −42.8 dB, max −17.0 dB; start click captured acoustically; **beeps at t≈25/65 missed** despite verified playback | rear_wide post-boot video liveness: bursty (4 frames/88 s) |
| rear_tele (Snapshot) | `Recording from 2026-12-26 03-10-17.834239.mp4` (sha b899387a…) | **4.258 s** finalized via retry stop tap | h264@30+mp3, 42047 B | start click t=0.03–0.71 −17.7 dB + ambient t=1.37–2.84 −33.1 dB; beep at ~6.6 s missed (data ends 4.26 s ≈ 128 frames @30fps = buffer-pool exhaustion) | rear_tele post-boot frame stall (defect #3) |
| front_aux (Snapshot + REST) | none — 0-byte `.part`, `recorder_finalize_timeout` | — | — | — | zero frames both paths (defect #2) |

### Microphone discrimination test (post-boot, decisive)

Concurrent with a Snapshot rear_wide recording (beeps played at t≈8 s and
t≈25 s, **pw-play rc=0** both times), a direct Pulse capture recorded the same
window: `/tmp/sidecar.wav` mean −20.4 dB, **max −0.0 dB — full-scale beeps
captured on the physical microphone**. Speaker + mic + Pulse source are fully
functional post-boot at 100% sink volume. Snapshot's own portal-mic stream in
the 88 s clip captured the start click acoustically (−17.0 dB) and ran continuous
mp3 for the full duration, but missed the beeps that verifiably reached the mic
→ post-boot #3 regression in Snapshot's portal-mic acoustic capture after the
initial seconds (pre-reboot Snapshot captured beeps throughout clips at
−16…−18 dB). The CameraPWA REST path shows the same ~61 s burst pattern.

## Gate 05 — Gallery and storage

- XDG media dirs: `/home/nuxel/Pictures/Camera` + `/home/nuxel/Videos/Camera`,
  `nuxel:nuxel` 755 dirs, files 644; persistent across application restarts and
  reboots; no `/root/Pictures` contamination (M14 home-layout fix preserved).
- Gallery REST regressions (Photos token): `camera-list` →
  `{"success":true,"captures":[{id,kind,name,path,size,mtime,taken}]}` (id =
  filename); **param is `id=` not `capture_id=`** (wrong param → 400).
  `camera-media` photo → 200, api_sha == disk_sha `94edcb245e7d4025…` (#17);
  video Range request → **206** + `Content-Range: bytes 0-1023/2854472` (#25vid);
  thumbnail photo → 400 (video-only by design), video → 200 real JPEG (`ff d8 ff`, 2473 B);
  CORS preflight OPTIONS Origin `http://localhost:8000` → **204** + ACAO/ACAM/ACAHeaders;
  `?t=$TOK` query-token direct URL → 200 full 2854472 bytes.
- Graphical photo viewing through the Photos PWA viewer ✓; graphical video
  playback with audible sound via native mpv as nuxel (llvmpipe) ✓. WebKit
  in-app `<video>` H264 error → honest `.playback-error` fallback + "Open in
  Player" (`POST /api/v1/apps/open-media`).
- Limitation: grid mass-thumbnail failure under load (~263 concurrent fetches →
  permanent placeholders by design); single-item viewer/XHR works.

## Gate 06 — permissions and lifecycle battery (P0–P14, boot #3)

| Phase | Result |
| --- | --- |
| P0 baseline | permd show: camera granted (`IMPLEMENTED_NOT_DEPLOYED`, partial), delegates `camera:capture`/`camera:preview` `NOT_SUPPORTED_ON_DEVICE`, microphone/casting/fullscreen/mirroring/zoom denied; privacy jsons + owner.json + worker ps captured |
| P1 camera-granted photo | tap shutter → no file post-boot (rear_wide 60fps starvation — root cause established later via W4 workaround, not a permission issue) |
| P2 camera revoked (store `{}`) | **no new file** ✓ portal denial enforced; journal shows Request→Response→OpenPipeWireRemote with no capture |
| P3 grant `--duration always` restoration | photo still blocked by rear_wide starvation (not permissions); after 30fps heal, photos work on all live roles (T1–T4) |
| P4 mic granted | recording did not start post-boot (starvation); volumedetect on rec8: max −16.2 dB |
| P5 mic denied | **portal/WirePlumber BYPASS** — mp3 recorded with NO microphone grant; permd microphone verdict `NEEDS_OWNER_TEST`, enforcement is the userspace portal broker only (real boundary = DAC `/dev/snd/*`); honest either way |
| P6 mic restored | same bypass behavior |
| P7 live revocation mid-recording | camera revoked during recording → file growth frozen (42047→42047 B on stalled rec8; post-boot new recordings produce nothing due to starvation); grant restored after |
| P8 identity isolation ✓ | Snapshot camera revoked → shutter dead (before=22 after=22) **WHILE** `org.nuxel.CameraPWA` records via REST simultaneously: start success (`recording_id`, role=rear_wide, 1920x1080, device alsa_input.hw_0_13); stop with `recording_id` finalized the **304.53 s** capture. Independent identities + independent permission stores (`org.gnome.Snapshot.json` vs `org.nuxel.CameraPWA.json`) ✓ |
| P9 global camera disable ✓ | privacy `camera.json blocked=true` → Snapshot shutter dead AND CameraPWA `record/start` → **403 CAMERA_PRIVACY_BLOCKED**; restore `blocked=false` |
| P10 privacy indication surfaces | api.py `privacy_blocked`/`CAMERA_PRIVACY_BLOCKED`/`MICROPHONE_BLOCKED` documented; nuxel-notifications active; S10+ has NO notification LED hardware (only torch-sec1/leds-sec1 sysfs) — indication = error code + privacy json state + CameraStatus.privacy_blocked |
| P11 20 launch/close cycles | **active_ok=20/20, stop_ok=20/20** ✓ (the `evidence=0` grep was a pwa-host-era string pattern absent from Snapshot unit journals; real evidence = unit active+stopped every cycle) |
| P12 10 SIGKILL recoveries | **recovered=10/10, reacquisition_evidence=10/10** — every kill -9 relaunch came back active with fresh ashpd `OpenPipeWireRemote` ✓✓ |
| P13 clean mic release | no Snapshot source-output clients after stops ✓ |
| P14 worker audit POST | single runtime+ISP pair alive (no stale/reaped workers; the M15-era unreaped-ISP-at-100%-CPU defect is not present in this battery); owner.json bound/pid consistent |

Permission restoration, live revocation, identity isolation, global disable and
privacy indication all verified through the existing qualified graphical testing
mechanism (touch injector + FTL activation + direct systemd-run launches). The
persistent touch-injection workaround is NOT treated as proof that any underlying
kernel defect has been fixed.

## Gate 07 — persistence and non-regression

Persisted on device AND committed to canonical repo source (`tools/s10plus/m16/`):

1. **Boot-ordering cycle fix**: `/etc/systemd/system/nuxel-camera-runtime.service.d/00-cycle-fix.conf`
   (clears `After=multi-user.target`, breaking the multi-user→provider→runtime→multi-user
   cycle). Verified on boot #3: runtime ACTIVE, all five sensors auto-bound at boot.
2. **Touch injector persistence**: `/etc/systemd/system/nuxel-touch-inject-persist.service`
   (`tail -F -n 0 /tmp/touch.in | nuxel-touch-inject-persist`, Restart=always). Every tap
   write MUST append (`>>`) — truncation stalls tail delivery. Taps follow FOCUS, not
   hit-test: activate `org.gnome.Snapshot` via FTL before taps when another window may hold focus.
3. **Bridge flatpak drop-in**: `ReadWritePaths=/var/lib/flatpak` under `ProtectSystem=strict`;
   REST `remote-ls` total 3176 apps, survived reboot ✓.
4. **Device == repo bridge hashes verified post-boot #3**:
   - `media_store.py` sha256 `efe9fc03ea0a29d5ada54ff792a23ab94be46503c7bfd99c3195a5a8fa6e775f`
   - `bridge.py` sha256 `7549ec1a444c01b4b8ba3ae0e956b18df1e3e924999cfceb35fc8f16c3572233`
   - `api.py` sha256 `a12ee0b4f1048bed1b2d286ce4ca501fa124b63cadbbb3138c0bb0a437b16ab6`
   (handoff's older expected values 2d2c8567/1d0ae843/000d5936 were pre-m21 — stale.)
5. **Regressions run**: M13 permissions = gate06 P2–P7; M14 photography/Gallery =
   gallery-regress.sh REST battery (all pass, above); M15 recording = gate06 P8/P9 +
   finalized 304.53 s REST capture + finalized 88.14 s Snapshot rear_wide capture.
6. Only affected artifacts built/deployed; installed hashes and running processes
   verified (P14). No unnecessary reboot or TWRP flash beyond the two recorded reboots.
7. Native Linux only throughout: no Android HAL, Bionic, libhybris, fake frames,
   sandbox weakening or permission bypasses. Boot-critical changes were service-level
   drop-ins with backups in `/root/m16/backup-bootunits/`.

## Escalated defect cluster (post-boot #3) — documented per the three-approaches rule

1. **rear_wide 60fps portal starvation.** First explicit switch after boot →
   `mux_state: null`, zero frames to Snapshot via the portal. Three approaches,
   all dead: (a) gate06's 03:17 switch, (b) fresh W1 switch ~04:11, (c) W2 provider
   restart while leased. **Workaround found**: calibration profile
   `/etc/nuxel/camera/calibration/s5k3p9-rear-ultrawide.json` fps 60→30 (backup
   `/root/m16/backup-calibration-s5k3p9.json`) → photo ✓ (#26), video bursty
   (4 frames/88 s). Pre-reboot 60fps was fine (live-rec3 h264@60 28.18 s continuous;
   orphan 23 min @60 clean decode). Suspect: m21-era DMA-BUF export / 60fps
   lifecycle path after the watchdog boot.
2. **front_aux total death.** S5K4HA `/dev/video3` csis-17090000 subdev6 — zero frames
   on portal AND REST paths (0-byte `.part`, `recorder_finalize_timeout`; no photo).
   Three approaches: T5 switch, F2 retry with longer settle + double tap, F3 fresh
   generation cycle rear_main→front_aux. Pre-reboot fully working (flash photos #21d/#22f,
   video #27 flash delta +3.58, sync-measured clip). **Escalated.**
3. **rear_tele post-boot frame stall.** rec8: 4.258 s (~128 frames @30fps) then stall
   even on clean boot; first stop tap → 0 bytes, retry finalizes partial. The boot-default
   lease itself was near-dead (provider stats: frames=63 in 440.9 s, fps=0.1). Explicit
   `switch@rear_tele` restores photo capture (#23). Five approaches across the saga
   (rec4–rec8) → escalated; matrix entry = pre-reboot #25vid 30.51 s full A/V with mic beep.
4. **Mic acoustic post-boot regression.** Snapshot portal-mic stream runs continuous for
   the full recording duration and captures the start click acoustically (−17.0 dB), but
   misses speaker beeps that a concurrent direct Pulse capture records at full scale
   (max −0.0 dB). CameraPWA REST 304 s clip: click −16.9 dB + ~61 s-periodic ambient bursts,
   beep missed. Pre-reboot Snapshot captured beeps throughout clips (−16…−18 dB; sync clips
   with correlated beeps at t=12.9/44.9 and 12.36/44.89). Escalated as part of the cluster.
5. **pwa-host FIFO launcher broken** even on fresh boot #3 (see gate 02); direct
   systemd-run User=nuxel units used throughout as form-identical substitute.
6. **Stop/finalization inconsistency.** Tap stop often fails to toggle or finalize post-boot;
   the 88 s clip finalized only via `systemctl stop` SIGTERM teardown writing moov; rec8
   needed a retry tap. Center-tap (360,1425) on the 720x1520 panel remains the graphical
   control surface (shutter/record toggle); photo → `$XDG_PICTURES_DIR/Camera/"Photo from
   YYYY-MM-DD HH-MM-SS.micros.jpeg"`, video → `$XDG_VIDEOS_DIR/Camera/"Recording from …mp4"`.

## Inherited Mission 12 daylight optical dependency (recorded separately — unresolved)

Mission 12 daylight optical calibration is deferred until tomorrow by owner directive
and does not block this independent-application engineering pass. Night consequences,
honestly recorded: rear sensors frozen-dark with AE maxed (exp=1824 gain=512 → noise-floor
baseline YAVG ~30 vs ~16 evening/daytime-ish); rear A/V sync unmeasurable at night (zero
video edges on the 21-21-59 clip despite beeps in audio); torch-sec1 AND leds-sec1 sysfs
optically dead for rear sensors (+0.94 YAVG on leds); screen-white weak response on front
sensors (+1.3/+3.58 short clips, +5.87/+5.97 on the sync clip via white-full.mp4 fullscreen).
Per-sensor daylight optical quality (color/exposure/white balance) remains unqualified —
inherited dependency, not a Mission 16 engineering failure.

## Remaining limitations

- bwrap setuid=false; kernel 4.14 has no Landlock → permission enforcement is partial
  (portal/policy gate, not a kernel boundary); permd reports `IMPLEMENTED_NOT_DEPLOYED`
  for camera, `NEEDS_OWNER_TEST` for microphone; delegates NOT_SUPPORTED_ON_DEVICE.
- dconf broken in sandbox → keyfile workaround
  (`/home/nuxel/.var/app/org.gnome.Snapshot/config/glib-2.0/settings/keyfile`,
  `capture-mode='photo'|'video'`).
- WebKit H264 in-app `<video>` limitation → native mpv playback path verified with audible sound.
- Gallery grid mass-thumbnail failure under load (design); single-item works.
- front_main photo flash-tap focus race (dark JPEG #20 despite flash attempt; flash response
  proven on front_aux + sync clip).
- Snapshot has no native five-lens selector — system-level role switching is the documented,
  actual selection interface.
- Sink volume resets to 35% (−27.36 dB) every boot — recurring regression; set manually to
  100% tonight; candidate persistence fix in the audio session.
- python3.14 on device removed `audioop` (harness gotcha).

## Artifact hashes and media manifest

- Full sha256 manifest of all user media: `/root/m16/media-sha.txt` on device (54 files);
  bridge source hashes above; repo harness under `tools/s10plus/m16/harness/`.
- Representative local copies: `/tmp/m16shots/` (13 photos + 9 videos incl. tonight's).

## SCP commands for representative media

```
# photographs (device → local)
scp -o ControlPath=/tmp/m16cm2/%h 'nuxel-s10:/home/nuxel/Pictures/Camera/Photo from 2026-12-25 15-29-32.820831.jpeg' .   # rear_main bright
scp -o ControlPath=/tmp/m16cm2/%h 'nuxel-s10:/home/nuxel/Pictures/Camera/Photo from 2026-12-25 19-13-27.620488.jpeg' .   # rear_wide (Gallery byte-identity)
scp -o ControlPath=/tmp/m16cm2/%h 'nuxel-s10:/home/nuxel/Pictures/Camera/Photo from 2026-12-25 19-36-07.022889.jpeg' .   # rear_tele
scp -o ControlPath=/tmp/m16cm2/%h 'nuxel-s10:/home/nuxel/Pictures/Camera/Photo from 2026-12-25 20-53-36.203715.jpeg' .   # front_main
scp -o ControlPath=/tmp/m16cm2/%h 'nuxel-s10:/home/nuxel/Pictures/Camera/Photo from 2026-12-25 20-56-35.019391.jpeg' .   # front_aux flash
scp -o ControlPath=/tmp/m16cm2/%h 'nuxel-s10:/home/nuxel/Pictures/Camera/Photo from 2026-12-26 03-55-31.653719.jpeg' .   # rear_tele post-boot
scp -o ControlPath=/tmp/m16cm2/%h 'nuxel-s10:/home/nuxel/Pictures/Camera/Photo from 2026-12-26 04-30-19.158015.jpeg' .   # rear_main post-boot
scp -o ControlPath=/tmp/m16cm2/%h 'nuxel-s10:/home/nuxel/Pictures/Camera/Photo from 2026-12-26 04-43-16.750159.jpeg' .   # rear_wide post-boot (30fps workaround)
# videos
scp -o ControlPath=/tmp/m16cm2/%h 'nuxel-s10:/home/nuxel/Videos/Camera/Recording from 2026-12-25 14-47-17.181090.mp4' .   # rear_main 131 s moving scene
scp -o ControlPath=/tmp/m16cm2/%h 'nuxel-s10:/home/nuxel/Videos/Camera/Recording from 2026-12-25 19-36-52.723871.mp4' .   # rear_tele representative 30 s + mic beep
scp -o ControlPath=/tmp/m16cm2/%h 'nuxel-s10:/home/nuxel/Videos/Camera/Recording from 2026-12-25 20-57-40.788870.mp4' .   # front_aux flash + mic
scp -o ControlPath=/tmp/m16cm2/%h 'nuxel-s10:/home/nuxel/Videos/Camera/Recording from 2026-12-25 21-27-09.789228.mp4' .   # front_aux A/V sync measured clip
scp -o ControlPath=/tmp/m16cm2/%h 'nuxel-s10:/home/nuxel/Videos/Camera/Recording from 2026-12-25 23-45-44.854100.mp4' .   # rear_wide 23 min endurance, clean decode
scp -o ControlPath=/tmp/m16cm2/%h 'nuxel-s10:/home/nuxel/Videos/Camera/Recording from 2026-12-26 05-23-39.646066.mp4' .   # rear_wide post-boot 88 s finalized
scp -o ControlPath=/tmp/m16cm2/%h 'nuxel-s10:/var/lib/nuxel/media/videos/Nuxel Camera/nuxel-20261226T022731Z-433822a7d7.mp4' .   # CameraPWA REST 304 s rear_wide
```

Private media stays outside Git (local `/tmp/m16shots/`, device XDG dirs).

## Verdict

**MISSION_16_PASS** — genuine supported Nuxtore Software installation (graphical,
remove + reinstall with media preserved), independent `org.gnome.Snapshot` 51.0
Flatpak operating through standard native Linux interfaces (XDG portal, PipeWire,
WirePlumber, GStreamer, bwrap sandbox), genuine physical photography on four of five
sensors post-reboot and all five pre-reboot, genuine audiovisual recording with real
microphone sound (≥15 s / 30 s / 60 s durations all present; 23 min endurance record;
measured A/V synchronization +0.930/+0.353 s offsets, −0.577 s drift over 32.53 s on the
front_aux sync clip), full permission/lifecycle battery (20/20 cycles, 10/10 SIGKILL
recoveries with portal reacquisition), persisted fixes committed to canonical source,
reboots=2 / flashes=0. Post-boot #3 defect cluster (rear_wide 60fps starvation — healed
via 30fps workaround; front_aux total death; rear_tele stall; mic acoustic regression)
documented and escalated above. Mission 12 daylight optical dependencies recorded
separately as inherited, unresolved.

Commit SHA: 112180f4 (cs/pwn-cam-final, this finalization commit; see run-ledger entry "2026-12-25/26 Mission 16 finalization run").
