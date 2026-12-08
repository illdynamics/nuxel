# NUXEL — S5000AP Stage 07: Native Telephony / VoLTE / Speakerphone

Date: 2026-12-08
Branch: cs/mobile-stage06-speaker-endgame (PR #109)
Device: SM-G975F beyond2lte / Exynos 9820 / Shannon S5000AP (root@10.11.12.99)

This report supersedes the 2026-12-07/08 edition with the IMPLEMENTATION and
DEPLOYMENT results of the Stage 06/07 final-boss mission phase.

## Defects fixed and deployed (this phase, verified live)

### 1. Malformed SIP Contact (CONFIRMED + FIXED)
- Before: `radiod.c` set `cfg.dialog.contact_user = g.sip_tr.cfg.impi`, feeding
  the FULL private identity (`sip:user@domain`) into the Contact builder which
  expects only the user-part, producing `sip:user@domain@ip:port`.
- Fix: `identity_user_part()` extracts the bounded user-part (strips `sip:`
  scheme and the first `@domain`); the full IMPI is preserved for
  authentication. `ims_dialog.c` adds `copy_contact_user()` defense-in-depth so
  no caller can reintroduce the malformed form.
- Regression: `test_volte_call.c` scenario `contact` proves the Contact carries
  only the user-part; it FAILS against the pre-fix behaviour and PASSES with
  the fix (verified offline host build).
- IPv6/IPv4 host handling, transport and port are unchanged (Contact/Via still
  bracket IPv6 hosts).

### 2. Ghost ringback over remote speech (CONFIRMED + FIXED)
- Root cause: `nuxel-incoming-call-watch` played its 425 Hz ring tone on ANY
  `IncomingCall` signal, without checking whether an outbound call already
  owned the audio plane.  Calling the owner's own number reaches the voicemail
  greeting (early media) while the carrier also delivers a second incoming
  INVITE; the watcher rang over the greeting.
- Fix: `live_call_owns_audio()` (and the `CallStateChanged` path) suppress the
  audible ring whenever a NON-OFFER (outbound/answered) leg is `dialing`/
  `proceeding`/`ringing`/`connecting`/`active`/`held`. A genuine lone incoming
  offer still rings.

### 3. Sluggish green Dial button (CONFIRMED + FIXED)
- Root cause: `audio_call_cm_open()` opened the Pulse/PipeWire streams
  SYNCHRONOUSLY on Dial with two bounded poll loops (up to ~4 s of `usleep` 5 ms
  each).  That stalled the single-threaded radio daemon loop and delayed the
  D-Bus `Dial` reply, hence the multi-second window before visible feedback.
- Fix: media streams now open on a detached worker thread guarded by
  `open_lock`; `method_dial` returns immediately with INVITE sent first. The
  streams are ready in the background before the carrier typically answers.

### 4. Call recording (REC button) end-to-end (FIXED)
- Bidirectional capture already existed as a stereo s16 48 kHz WAV (left =
  built-in mic/uplink, right = remote voice/downlink) but wrote to the tmpfs
  `/run/nuxel` and — critically — radiod runs under `ProtectHome=true` +
  `ProtectSystem=strict`, so `mkdir("/home/nuxel/Recordings")` returned ENOENT
  and every recording silently failed.
- Fix: default recording dir is now `/var/lib/nuxel/recordings` (persistent,
  private 0700), granted via a `ReadWritePaths` systemd drop-in
  (`nuxel-radiod.service.d/10-recordings.conf`).  WAV and `call-stats-*.json`
  files are `fchown`ed to uid 1000.  Recording is auto-finalised on hangup.
- VERIFIED LIVE: a 1200 call recorded 13.8 s; output is a valid RIFF/WAVE
  stereo file plus a privacy-safe stats sidecar (frame counts, xruns, PCM
  discontinuity counters — no audio content, no PII).

### 5. Stale component reconciliation (DEPLOYED)
- Rebuilt and deployed `nuxel-radiod` (md5 85133062), `nuxel-radio-bridge`
  (md5 22e9c2f1), `nuxel-incoming-call-watch` (md5 fc1545ab) from the feature
  branch source. Verified the RUNNING processes' /proc/<pid>/exe match these
  checksums.
- The previously-missing `nl.nuxel.Radio1Control` relay is now present and the
  control path `/nl/nuxel/Radio1Control` exposes Dial/Answer/Hangup/Reject/
  SetMute/SetAudioRoute/Hold/Resume/SendDtmf/Start&StopCallRecording.
- D-Bus policy folded both `nl.nuxel.Radio1Bridge` (read/SMS) and
  `nl.nuxel.Radio1Control` (call/audio) into one least-privilege system-bus
  policy; the stale empty-allow `nl.nuxel.Radio1-control.conf` was removed.

## Live verification (this phase)
- GetSimState = "ready", SimPresent = true, CpState = ONLINE, Registered = true.
- IMS state = "registered", reason = "native-sip-200-ok", registered = true.
- LTE data + IMS bearers up: rmnet0/rmnet1 have carrier IPv6, nuxclat (CLAT) up.
- ModemManager running but reporting "No modems were found" (radiod is the sole
  Shannon modem owner — no competing carrier registration).
- 1200 outbound call via the NEW binaries: Dial -> `b true`, state "active",
  HangupCall -> `b true`, GetCalls -> 0 (clean idle). Repeated across multiple
  call IDs.

## GNOME Calls
- Flathub authentication repaired: the system-scope remote required root/
  polkit; a PER-USER remote (`flatpak remote-add --user flathub …`) and
  `flatpak install --user -y flathub org.gnome.Calls` succeeded.
- org.gnome.Calls 51.1 (aarch64, GNOME Platform 50) installed and launches
  (v51.1). Its ModemManager provider correctly finds 0 modems (radiod owns the
  Shannon modem). Native Radio1 provider integration to GNOME Calls remains
  PENDING (the official Flatpak is preserved as the reference).

## Truthful gate status
- TWO_WAY_VOICE = PENDING owner acoustic confirmation (full-duplex conversation).
- MIC_UPLINK_OWNER_CONFIRMED = PENDING the supervised own-number voicemail test.
- REBOOT_PERSISTENCE = PENDING (absolute no-reboot authorization).
- Signal strength (GetSignalInfo) = -1 (CS->PS reporting not populated; not faked).

## Deferred (not qualified; not marked PASS)
EARPIECE/JACK/USB-C/BLUETOOTH call audio = DEFERRED.
EMERGENCY_CALLING = NOT_QUALIFIED (refused locally; never tested).
