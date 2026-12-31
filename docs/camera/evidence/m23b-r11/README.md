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
