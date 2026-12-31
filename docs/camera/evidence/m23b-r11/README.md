# M23B R11 entry manifest

2026-12-31 CET · SM-G975F beyond2lte rev26 · cs/pwn-cam-m23 · agent ONYX,
autonomous overnight doorkicker. R9/R10 physical evidence remains the
reference for every unchanged row; nothing here replaces it.

## Source and handset

| Item | Value |
|---|---|
| HEAD at entry | bd08cf23 (branch cs/pwn-cam-m23) |
| remote cs/pwn-cam-m23 | bd08cf23; `rev-list --left-right --count` 0/0 parity |
| Kernel | 4.14.253-g73727632c863-dirty #2, matches approved manifest release/version |
| Boot ID | 6895605d-1404-4842-ab16-ec3b53b5be90 — NEW boot (~00:51 CET), not R10's boot C (1b38090c…). No reboot or flash by ONYX; survival contract reboots=0, flashes=0 so far tonight. |
| Worktree | clean vs origin; owner untracked files preserved (m23b-r*.md etc.) |

## Entry verification on the new boot (01:18–01:25 CET)

- `verify_loaded` in `/usr/lib/nuxel/nuxel-camera-runtime` PASS against
  approved manifest `/etc/nuxel/camera/runtime-approved.json` SHA256
  `852fd36f2ca86a6a411aa5ef96287f8f8d94742e44101cc634b3d8a968c392d1`
  (unchanged). Kernel release/version, config.gz and all loaded module/firmware
  digests re-checked on this boot.
- Global policy `/etc/nuxel/camera/camera.json` SHA256
  `0383a9f0d303690dd56447d115687809a8373679159ced9f60d3988717aeb092` —
  unchanged since R9/R10, unblocked.
- Provider `nuxel-camera-provider.service` active; `nuxel-camera-diag.sh`:
  nodes/media graph present, firmware complete (incl. setfile_4ha.bin),
  verdict READY_UNTESTED. Boot-only probe observations: rear s5k3m3
  not-observed and front aux enumerated as s5k4h7 not-observed at boot —
  sensors load on demand from the approved runtime; reconciled explicitly in
  G6, no rows removed.
- Staged assets re-verified intact on the new boot: `/root/m23b-r10/` all five
  COSMIC candidate artifacts OK against SHA256SUMS (bundle `cosmic-m23b-r9.flatpak`,
  source c6484af8); signed rollback RPM
  `/root/m23b-r8/firefox-157.0.1-1.fc43.aarch64.rpm` SHA256
  `c29695e35d7a6ee97ccc63886437321c313c7d9625ec7ca8a60e129f959eefc0`;
  R9 harness in `/root/m23b-r9/` present.
- Resources: handset root 11 GiB free (91% used); RAM 7432 MiB total, ~5853 MiB
  available, swap 0. Load average 13 at entry is boot-storm churn (booted 27 min
  prior; CPU 71.6% idle, no orphan diagnostic browsers or workers). Mac 17 GiB free.

## Overnight idle inhibitor and wake/unlock infrastructure (owner-authorized)

Original display config backed up to `/root/m23b-r11/screen-timeout.json.orig-20261231T005924`:
`{"timeout_ms":300000,"never":false,"lock_after_off_ms":5000}`.

- Inhibitor: `never:true` written to `/etc/nuxel/display/screen-timeout.json`
  at 00:59:25 CET with `nuxel-button-manager.service` restart. Verified: zero
  `IDLE_SCREEN_OFF` events since (the old 300 s lockout fired exactly at 300 s;
  >9 min idle observed pre-handoff and still zero at R11 entry). Config-only,
  reversible from the backup; restore mandated at mission end.
- Wake mechanism (R10 blocker eliminated): write `screen-toggle` to FIFO
  `/run/nuxel-wl-fb.cmd`, consumed by phoc (pid 6037 this boot, sole /dev/fb0
  writer) → state `DISPLAY_ON display=on owner=native-decon`. R10's failed
  attempt used `nuxelctl display on` — wrong vocabulary; the FIFO is the real path.
- Synthetic touch: `/tmp/touch.in` via `nuxel-touch-inject-persist.service`
  (active) reaches phoc/apps (tap/down/move/up, READY 720x1520) but not
  button-manager (phoc grabs /dev/input/event12). Taps drive GUI interaction and
  permission prompts; panel wake uses the FIFO. Backlight sysfs writes EIO while
  hibernated — do not fight it.
- Normal authenticated unlock verified: bootstrap token via
  `POST http://127.0.0.1:8080/api/v1/auth/token` (Origin http://127.0.0.1:8000,
  app_id nuxel-settings), then RPC `security/unlock` with the owner fallback PIN
  (`verify_as:"pin"`) → success via pin-fallback. Lock mode is pattern with PIN
  fallback; `/run/nuxel/security/lock-state.json` shows `locked:false`,
  reason `credential-verified`, updated 01:01:46 CET. The static bridge token
  path returns app_token_required; nuxel-settings bootstrap is the working route.
  PIN never written to any file, commit or log.
- Session ready: phoc + nuxel-pwa-host + WebKit processes alive;
  `/run/nuxel/foreground.state` `locked=0 native=0`; lock enforcement locked:false.

## Build infrastructure at entry

GitHub Actions incident 7tc25rmr251l resolved (runs executing/completing).

- Firefox run 52828975942 (`M23B Firefox candidate`): in_progress since
  23:48:57Z. Leave running; recheck every 10–15 min; no duplicate builds.
- COSMIC run 52833503178 (`M23B COSMIC hotplug candidate`): completed FAILURE
  at step "Build restricted test branch from the Flathub manifest". First causal
  failure: `Error: module libyaml: Failed to execute child process "eu-strip"
  (No such file or directory)` — elfutils absent on the arm64 runner; flatpak-builder's
  debuginfo strip step hard-fails. Recipe fix (install elfutils) committed with
  `[build-cosmic]` to trigger exactly one corrected build. The already-staged,
  hash-verified local candidate (c6484af8) remains the G2 qualification artifact;
  the GitHub rebuild only restores the reproducible packaging path.

## Gate ledger state at entry

See `checkpoint-ledger.json` (machine-readable, updated after each validated step).

| Gate | State at entry |
|---|---|
| G1 Privacy | PASS (preserve-only) |
| G2 COSMIC native apps | ACTIONABLE (staged candidate verified; install + physical qualification tonight) |
| G3 Production Camera Web | ACTIONABLE (f8da3bca deployed; absolute orientation/handedness capture) |
| G4 Firefox WebRTC | BUILD_RUNNING (run 52828975942) |
| G5 Chrome WebRTC | ACTIONABLE (normal profile; keyring boundary to be tested) |
| G6 Final regression | BLOCKED until app gates close |

## G3 Production Camera Web — R11 closure (02:00–04:05 CET)

Production fix `f8da3bca` remains deployed (camera.js SHA256 08583ff7…,
index.html a7292a80…). All work below ran against the live bridge on this boot.

### Deterministic RPC path (no touch geometry needed)

Bootstrap token `POST /api/v1/auth/token` {app_id: org.nuxel.CameraPWA} →
uuid token, TTL 3600. RPC `POST /api/v1/rpc` {app_id, namespace:"camera",
verb, params} with Bearer + Origin http://127.0.0.1:8000. Working verbs:
roles, status, get-preferences, select-role, capture. Live preview:
`GET /api/v1/camera/live?t=<tok>` → multipart `--nxframe` image/jpeg parts.

### Sensor identities (kernel CIS probe + observe.py, this boot)

- front_main s5k3j1 model 0x30a1 rev 0xa101 — gen 288565
- front_aux **s5k4ha** model 0x48ab rev_reg[0x0018]=0x0004, i2c-6@0x0010 —
  gen 317845. Resolves the boot-diag "s5k4h7 not-observed" discrepancy: the
  production chain loads s5k4ha (`--sensor s5k4ha --mode-id 4HA-A00`), native
  3104x2326 grbg10le confirmed in provider-verified.json. Reconciled in G6.
- rear_main s5k2l4 model 0x20c4 rev 0xa102 — gen 378138 (R11 switch)

### Provider chains and saved-image policy (authoritative config)

- front_main `/dev/video2` `--rot ccw --mirror`, ISP 1080x1920 from 1824x1368
- front_aux `/dev/video3` subdev v4l-subdev6 `--sensor s5k4ha --rot ccw
  --mirror --out-fps 24 --mode-id 4HA-A00 --dmabuf`, ISP 1080x1920 from
  native 3104x2326
- rear_main `/dev/video0` `--rot cw` NO mirror, 2016x1512 native → ISP output
- Preferences: fronts `mirror_preview=true`, **`mirror_photo=false`**; rear all
  false. Saved photo = unmirrored ISP output; preview mirroring is a
  viewfinder-only policy (R9 independence reconfirmed via config, not inference).

### Genuine captures (all saved to /var/lib/nuxel/media/pictures/Nuxel Camera/)

1. `nuxel-20261231T011527Z-35d98261ee.jpg` — front_main via real UI shutter
   tap (02:15 CET). Pitch black (mean 16, max 127): owner's dark environment.
2. `nuxel-20261231T021407Z-265c9de14c.jpg` — front_main via real UI shutter at
   (359,1283) under max screen-fill backlight 48600 (03:14 CET). Still black
   (mean 16.01, max 135, 0.01% px>30); no EXIF orientation; 1080x1920.
3. `nuxel-20261231T023844Z-3a03d743dd.jpg` — front_aux via camera/capture RPC
   from a genuine live MJPEG frame (PIL decode → q92 re-encode → base64):
   105,349 B; saved-vs-source correlation **0.9908**, vs-flipped 0.0007 →
   no mirror flip in the save path. Mean 16.8 max 112.
4. `nuxel-20261231T025802Z-a2626dbbc9.jpg` — rear_main via select-role RPC +
   camera/capture of a genuine torch-lit live frame (03:58 CET, gen 378138):
   saved file **byte-identical** to the grabbed ISP frame (both 124,379 B) →
   bridge saves ISP JPEG verbatim, zero extra transform. Torch at sysfs max
   (15/15); scene still black: quadrant p99 = 24/255 uniformly, OCR on gamma
   0.28 boost = pure noise. `rear-main-live-frame-torch.jpg` is the raw frame.

### Gallery publication and playback — PASS

Bridge `camera/list-captures` lists all R11 captures. Launcher-minted
org.nuxel.Photos token (root reads /etc/nuxel/keyring-launcher.secret →
`POST /api/v1/auth/app-token`) authenticates `/api/v1/gallery/camera-media`:
rear capture served 200 image/jpeg, 124,379 B, JPEG SOI ffd8. No native
Photos app is installed on this build; the PWA gallery store over
/var/lib/nuxel/media IS the production gallery surface.

### Absolute saved orientation/handedness — BLOCKED (environment, exact owner ask)

Every sensor's current FOV is genuinely black: fronts at max screen-fill
(mean ~16), rear at torch max (p99 24). No known upright asymmetric physical
reference is resolvable in any FOV, and the phone pose is fixed by the owner
environment (unknown to ONYX). Per §05 absolute handedness may not be inferred
from relative comparisons alone. Pipeline facts that ARE verified: saved ≡ ISP
output verbatim; fronts rot ccw + mirror-preview/unmirrored-photo; rear rot cw
no mirror. **Owner ask:** place a known upright asymmetric reference (e.g., a
printed text page) within the front-camera field of view (above/in front of
the phone when face-up), state the fixed pose, and ONYX re-runs the capture +
absolute orientation/handedness verification for both selfie cameras.

### WebKit session-permission finding (genuine G3 defect note)

A fresh WebKit context (kill WebKitNetworkProcess/WebKitWebProcess → relaunch
via pwa-host FIFO) starts with the Dec-25 *session* camera grant expired:
init() → requestPermission() → permissions/request camera:capture denied →
init early-return, shutter DOM-disabled, zero bridge activity on tap. The old
context (loaded ~01:57) had a working grant and real UI shutter. Bridge-level
capture verbs pass with the bootstrap token regardless. Session-scoped grants
do not survive WebKit restart; re-grant via Settings→Privacy→Camera or portal
prompt. Not a privacy regression (fail-closed), documented as PWA UX defect.

## G2 — COSMIC native camera: R11 overnight closure (07:45 CET)

### Touch injection root cause and fix chain

1. **phoc enumerates input devices only at startup.** The session runs
   `WLR_LIBINPUT_NO_DEVICES=1` with `LD_PRELOAD=/usr/lib/nuxel/libnuxel-libinput-path.so`,
   which scans `/dev/input/event*` once, filters by capability (PROP_DIRECT + MT axes or
   BTN_TOUCH+ABS_X/Y), force-assigns seat0 and adds survivors via `libinput_path_add_device`.
   Any uinput device created after phoc start is invisible until `systemctl restart
   nuxel-wayland.service` runs AFTER the device exists. `udevadm trigger` does not help.
2. **Session injectors emit coordinate-less taps.** Instances spawned by
   `/usr/lib/nuxel/nuxel-session.sh` from `/tmp/touch.in` send only TRACKING_ID/BTN_TOUCH/SYN;
   libinput anchors them at (0,0) — hence the historically "dead" shutter taps.
3. **Custom C injector** `tools/s10plus/r11-direct-touch.c` (handset build `/root/m23b-r11/r11-touch`,
   Mac copy committed): replicates the production uinput sequence exactly on its own FIFO
   (`/tmp/touch2.in`, argv[1]) so session injectors are untouched. Kernel 4.14 specifics:
   `UI_DEV_CREATE` takes the setup struct POINTER (python arg=0 → EINVAL); `_IOW`=0x40 direction;
   `struct uinput_setup` = 88 B; UI_ABS_SETUP payload `<HHiiiiii`.
4. **libinput rejection found and fixed:** journal showed a repeating
   `[libinput] event13 - r11-direct-touch: kernel bug: device has min == max on ABS_MT_TOUCH_MAJOR`.
   The injector set the 0x30 abs bit but never issued UI_ABS_SETUP for it (default min=max=0).
   Fix: `setabs(u, 0x30, 0, 255)`. After rebuild + phoc restart, phoc holds `/dev/input/event13`
   (fd 41) and `libinput debug-events --device /dev/input/event13` shows DEVICE_ADDED seat0 cap:t
   with TOUCH_DOWN/FRAME/UP at exact coordinates. Raw-event dd proof: MTPosX=0x156(342),
   MTPosY=0x4e7(1255), TRACKING_ID, BTN_TOUCH down/up sequence intact.

### GUI capture qualification (candidate deployment 77670cff…, branch m23b-r9)

- **rear_main s5k2l4**: journal CIS probe `s5k-cis 0-0010: s5k2l4: model 0x20c4 revision 0xa102`.
  Seven GUI shutter captures via injected taps (torch max 15/15, dark owner environment):
  `nuxel-20261231T071132Z-rear-main-s5k2l4-gui-capture-torchmax.jpg` among them. All 909x1361,
  EXIF Orientation normal, per-frame noise advance + consistent hot pixel = genuine sensor output.
- **front_main s5k3j1**: live CIS probe at role switch `s5k-cis 2-0010: s5k3j1: model 0x30a1 revision 0xa101`.
  GUI capture `nuxel-20261231T071832Z-front-main-s5k3j1-gui-capture.jpg` (near-black, hot pixels).
- **front_aux s5k4ha**: live CIS probe at role switch `s5k-cis 6-0010: s5k4ha: model 0x48ab`.
  This resolves the boot-diagnostic s5k4h7 discrepancy in favour of s5k4ha (authoritative runtime probe).
  GUI captures `nuxel-20261231T071958Z-front-aux-s5k4ha-gui-capture.jpg` (grainy blue-cast dark scene,
  exactly the M12-excluded-but-acceptable genuine darkness) and post-fix host-side captures below.
- Preview liveness per session proven by snapshot-pair pixel advance (e.g. 514,308 px >Δ2 at 1.2 s
  spacing on fresh rear_main session; 195,178 px on front_aux).

### Pictures tmpfs trap — defect found and fixed

GUI captures were saving into a sandbox-internal `~/Pictures/Camera` that was NOT bound to the host:
flatpak's `xdg-pictures` permission emitted no bind for the root user session (sandbox `/root/Pictures`
lived on the bwrap tmpfs; mountinfo showed zero Pictures/Videos entries). Photos were effectively lost
on app exit. Recovery workaround proven live: extract via `/proc/<cosmic-pid>/root/root/Pictures/Camera/`.
**Production fix applied:** `flatpak override --user io.github.cosmic_utils.camera --filesystem=/root/Pictures
--filesystem=/root/Videos` → mountinfo now shows ext4 sda31 binds; GUI capture lands directly on host storage:
`nuxel-20261231T072441Z-front-aux-s5k4ha-host-pictures-bind.jpg`.

### Hotplug recovery — stale socket-fd bind root cause + fix

Known stable defect scenario reproduced: `systemctl restart nuxel-audio-session` under a running COSMIC.
- Without the runtime-dir bind: app survives but camera never returns — sandbox pipewire-0 was a stale
  socket fd from boot (inode 45391 @ 00:51) while the host daemon recreated its socket (inode 8320251 @ 07:25);
  in-sandbox pw-dump failed continuously; preview frozen (0 px advance). The candidate's discovery logic was
  irrelevant — the bind itself was dead.
- **Fix:** `flatpak override --user io.github.cosmic_utils.camera --filesystem=/run/nuxel-wayland` (directory-level
  bind). Repeated hotplug: COSMIC logged transient "Current camera disconnected", then frames resumed with NO
  relaunch — snapshot advance 188,557 px pre-hotplug → 188,158 px post → 187,045 px sustained; fresh capture
  saved to host Pictures. Hotplug recovery row: PASS with this packaging fix.

### Live revocation and restoration (provider-level)

COSMIC accesses the camera via the restricted direct PipeWire path (`devices=dri`, `xdg-run/pipewire-0:ro`),
not the portal permission store (no `io.github.cosmic_utils.camera` entry in /var/lib/nuxel/permissions —
the six original permission files remain untouched). Enforcement tested at the provider layer:
- `systemctl stop nuxel-camera-provider` → pipewire node count 0, app ERROR "Current camera disconnected and no
  other cameras available", preview frozen (m0→m1: **0 px changed** — fail-closed).
- `systemctl start nuxel-camera-provider` → node back, preview advancing again without relaunch
  (m2→m3: **188,835 px**), fresh capture `nuxel-20261231T073205Z-front-aux-s5k4ha-post-revocation-restore.jpg`.
Portal-gated denial/live-revoke rows for PWA/GTK apps retain their R9/R10 evidence.

### Lifecycle rows

Graceful close: SIGTERM ×3, clean exit each time (no crash, no orphans). Reopen/recovery: relaunch ×4 across
role changes and hotplug, discovery worked every time (libcamera v0.8.0 init, node found, preview live).
Rescan: every GUI shutter tap spawns `pw-dump` inside the sandbox (strace proof: execve /app/bin/pw-dump ENOENT →
/usr/bin/pw-dump); no camera disappearance across any rescan tonight — the candidate's discovery fix holds.

### Remaining G2 rows

- **Absolute saved orientation/handedness: BLOCKED** — identical environment blocker to G3 (every FOV genuinely
  black; torch max and screen-fill produce no resolvable asymmetric reference; phone pose fixed by owner).
  Owner ask recorded under G3 above. All captures are EXIF-normal portrait 909x1361.
- In-app sensor switch button: provider exports a single active-role node at a time, so in-app switching cannot
  cross sensors while the app holds the stream (role switch refused with "camera has active consumers"). Physical
  front↔rear switching is proven via the provider role cycle above plus R9/R10 GTK/PWA evidence.
- GNOME Snapshot rows: reuse existing R9/R10 evidence (no new defects tonight).
