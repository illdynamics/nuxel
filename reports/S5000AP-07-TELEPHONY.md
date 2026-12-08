# NUXEL — S5000AP Stage 07: Native Telephony / VoLTE / Speakerphone

Date: 2026-12-08
Branch: cs/mobile-stage06-speaker-endgame (PR #109)
Device: SM-G975F beyond2lte / Exynos 9820 / Shannon S5000AP (root@10.11.12.99)

This report supersedes the prior edition with the two remaining functional
blockers IMPLEMENTED and DEPLOYED: in-call DTMF and GNOME Calls integration.

## Defect fixed and deployed: in-call DTMF (RFC 4733)

### Root cause (confirmed from source + live evidence)
The SDP engine explicitly "parsed and ignored, never advertised"
telephone-event (sdp.h). The RTP engine hardcoded RTP_TELEPHONE_EVENT_PT
101 regardless of negotiation and, critically, `cm_send_dtmf` called
`rtp_media_send_dtmf_at(..., now_ms=0)`, so the 200 ms end timer was already
elapsed in any live call. The very next `rtp_media_tick` therefore emitted
only the final E-bit packet — never the 20 ms continuation events the carrier
IVR requires — and DTMF was never negotiated in SDP at all. A locally audible
keypad tone was not evidence of transmission.

### Correction
- `sdp.c/h`: advertise and parse `telephone-event/8000` (dynamic PT 101),
  carry the negotiated dtmf_pt/dtmf_clock through offer/answer negotiation.
- `rtp_media.c`: replaced the broken DTMF logic with a correct RFC 4733 state
  machine on a distinct 8 kHz telephone-event timestamp base (shares SSRC +
  sequence space with the voice stream): initial duration-0 marker packet,
  20 ms continuation packets with increasing duration, a final E-bit packet,
  and bounded end retransmissions; cancellation on hold/direction/stop;
  `now_ms==0` stamped against the last tick; invalid digit and missing
  negotiation return false (no false success).
- `call_manager.c`: thread the negotiated telephone-event PT/clock into media.
- Regression: `tests/test_dtmf.c` (SDP negotiation + RTP emission).

### Verification
- test_dtmf PASS on aarch64 + host; test_volte_call contact/pai/emergency PASS.
- nuxel-radiod rebuilt (md5 abe5ae2457b981d699afa09a8d962e68), deployed to
  /usr/libexec/nuxel/nuxel-radiod, running pid /proc/exe checksum verified.
- Rollback preserved: /root/nuxel-stage07-build/rollback-dtmf-*/nuxel-radiod.pre-dtmf.
- IMS re-registered (native-sip-200-ok); SIM ready; ModemManager 0 modems.
- LIVE carrier DTMF recognition = PENDING owner-supervised 1200 call.

## GNOME Calls integration (oFono facade)

GNOME Calls 51.1 showed "no modem" because its ModemManager provider finds
zero modems (radiod is the sole Shannon owner) and no oFono/SIP origin exists.

### Architecture (Option C: oFono-compatible facade)
Added `nuxel-ofono-bridge`, a thin truthful facade owning `org.ofono` on the
SYSTEM bus that translates every oFono call verb into the existing
`nl.nuxel.Radio1` methods on the root session bus (mirrors nuxel-radio-bridge).
radiod remains the SOLE physical modem owner; nothing here opens/resets/boots
the modem, and there is NO second carrier IMS registration and NO Android
userspace.

Surface: org.ofono.Manager (GetModems), org.ofono.Modem, org.ofono.SimManager,
org.ofono.NetworkRegistration, org.ofono.VoiceCallManager (Dial/HangupAll/
GetCalls/SendTones), and per-call org.ofono.VoiceCall (GetProperties/Answer/
Hangup/Deflect). State mirrored from Radio1 GetSimState/GetVoiceStatus/GetCalls
and CallStateChanged/IncomingCall signals; no fabricated modem/call state.

### Flatpak permission
`org.gnome.Calls` gained a NARROW system-bus override `org.ofono=talk` (not
unrestricted system-bus access; sandbox preserved; original Flathub app kept).

### Runtime blockers found and fixed (this run)

The previous checkpoint deployed the facade but left GNOME Calls still showing
"no modem". Three independent runtime blockers remained:

1. `nuxel-ofono-bridge.service` shipped `disabled` and was never started, so
   `org.ofono` was not owned on the system bus at all.
2. The GNOME runtime has NO dconf GSettings module, so the session's
   `GSETTINGS_BACKEND=dconf` fell back to a memory backend; GNOME Calls ignored
   `org.gnome.Calls autoload-plugins` and never autoloaded the `ofono` provider
   (default is `['mm','sip']`).
3. The Flatpak `org.ofono` system-bus override had been set as ROOT; GNOME Calls
   runs as uid 1000 (`nuxel`), so `xdg-dbus-proxy` never received
   `--talk=org.ofono` and dropped the name (verified: `GetNameOwner(org.ofono)`
   from inside the sandbox returned `NameHasNoOwner` while the host bus had it).

### Runtime fix
- Enabled + started `nuxel-ofono-bridge` (systemd).
- Added `services/nuxel-s10/bin/nuxel-flatpak-calls` which launches GNOME Calls
  with `--env=GSETTINGS_BACKEND=keyfile` (the builtin keyfile backend honours
  the autoload list).
- Added `services/nuxel-ofono-bridge/setup-flatpak-calls.sh`: idempotent,
  per-user (uid 1000) setup writing `flatpak override --user --system-talk-name=org.ofono`
  and `autoload-plugins=['mm','ofono','sip']` into the keyfile backend.

### Verification (aarch64, live)
- `org.ofono` owned on system bus (pid stable); GetModems -> /nuxel0 with
  VoiceCallManager + SimManager + NetworkRegistration.
- SimManager Present=true, PinRequired=none; NetReg Status=registered/Technology=LTE.
- GNOME Calls 51.1 logs `Received modems ... [('/nuxel0', ...)]`,
  `Adding origin Native IMS (radiod)`, and `Modem /nuxel0 added`. The app no
  longer shows the missing-modem error.
- LIVE 1200 outbound call + DTMF from GNOME Calls = PENDING owner test.

## Truthful gate status
- DTMF root cause / implementation / tests = PASS (carrier recognition PENDING owner live 1200).
- GNOME Calls native modem discovery = PASS (oFono modem visible); actual outbound call = PENDING owner.
- TWO_WAY_VOICE / MIC_UPLINK / full-duplex = PENDING owner acoustic confirmation.
- REBOOT_PERSISTENCE = PENDING (absolute no-reboot authorization).

## 2026-12-08 — Microphone uplink root cause + persistent discovery (this run)

### Microphone uplink: "initial robotic glitch, then silence" — ROOT CAUSE FOUND

The owner's carrier voicemail retrieval heard an immediate robotic glitch then
silence for the remainder of the message. The three recorded calls
(`/var/lib/nuxel/recordings/call-stereo-20261208-*.wav`) were analysed channel
by channel (near-end = Left, far-end = Right):

- Left (microphone) channel was 99.3%–99.9% EXACT zero samples, punctuated by
  brief intelligible bursts; the far-end channel was healthy (RMS ~2600).

The microphone capture stream itself (not the encoder, not RTP) was the broken
checkpoint. Root cause is an ABOX crossbar conflict:

- WDMA1 (`hw:0,13`, the `alsa_input.hw_0_13` PipeWire source radiod opens) is
  the microphone capture PCM. It is fed by SIFM0 <- NSRC0.
- `nuxel-mic-route.sh` correctly sets `ABOX NSRC0 = UAIF0` (codec mic I2S) at
  boot, but this is a ONE-SHOT service.
- `audio_call_cm_set_route(EARPIECE)` sets `ABOX NSRC0 = UAIF1` (the SPKDAT1
  amp I2S feedback required for the receiver class-D loop). That value is
  STICKY: once an earpiece call ran (the default route before this run), NSRC0
  stayed at UAIF1 and every later loudspeaker call captured the WRONG interface.

Empirical proof on the live device:
- `NSRC0=UAIF1 (9)`: `arecord hw:0,13` and the Pulse `alsa_input.hw_0_13`
  source both returned pure digital silence (99.9% zero).
- `NSRC0=UAIF0 (8)`: the same source returns a real noise floor
  (RMS 900–1600, peak ~28000–4300, 99.9% non-zero) — the mic is audible.

### Fix (microphone uplink)

1. `audio_call.c`: the LOUDSPEAKER call route now re-asserts the capture
   crossbar (`NSRC0=UAIF0`, `SIFM0=WDMA`, `WDMA1_EN=On`) via a new read-back
   verified `mic_capture_route_apply()`, so every speakerphone call starts with
   a coherent microphone path regardless of prior stale state.
2. Added `NUXEL_CALL_DEFAULT_ROUTE=speaker` (`98-speaker-default.conf`) so
   calls default to the speakerphone path that is compatible with microphone
   capture. The owner can still switch to earpiece via SetAudioRoute.

Note: earpiece + microphone are genuinely in tension on NSRC0 (receiver class-D
feedback wants UAIF1, mic capture wants UAIF0); a second NSRC unit would be
required for simultaneous earpiece+mic, and is documented as a known hardware
limitation. The acceptance voicemail round trip uses the loudspeaker path.

### Persistent GNOME Calls discovery — ROOT CAUSE FOUND

Post-reboot `journalctl` showed the exact sequence that made GNOME Calls show
"no modem":

1. `nuxel-ofono-bridge` first attempt at boot failed `root session bus
   unavailable: Could not connect` and exited 1 (the wayland bus socket was not
   yet accepting connections).
2. The restart 3 s later acquired `org.ofono` but cached `sim_ready=0 ims=0`
   because radiod's SIM/IMS initialise seconds later.
3. The bridge never re-polled, so that dead "unavailable" was cached until a
   manual restart ~14 minutes later — exactly what the owner observed.
4. It also re-registered already-exported voicecall objects on every property
   signal, spamming "An object is already exported".

### Fix (persistent discovery)

`nuxel-ofono-bridge` is now stateful:

- `connect_upstream` is non-fatal; the bridge owns `org.ofono` immediately and
  reconnects to radiod on a 5 s refresh cadence (no fixed boot sleep).
- periodic `refresh_tick` re-polls SIM/IMS and emits `ModemAdded` +
  `PropertyChanged` on readiness transitions, so GNOME Calls discovers the
  modem whether it launched before or after modem readiness, or after a radiod
  restart.
- `ModemAdded` is emitted exactly once; per-call objects are exported at most
  once and removed from the export set on teardown.

### Deployed (aarch64, checksum-verified)

- `nuxel-radiod` 027dcd12dfa3b7924766bb659881e172
- `nuxel-ofono-bridge` cae904c09635378ce1ddfeab4c132821
- IMS re-registered: `ims_state=registered (native-sip-200-ok)`, AMR-NB,
  voice_stack_ready; GetModems -> `/nuxel0` online.

### Still PENDING (owner-supervised live only)

The four voicemail round-trip calls (2 Nuxel Phone + 2 GNOME Calls) and the
carrier playback of the owner's distinctive messages. These require the owner
to physically speak and listen; no unattended calls were made.


---

## 2026-12-08 (run 2) — MICROPHONE UPLINK ROOT CAUSE + FIX

### Owner symptom (post-reboot)
"Immediate robotic digital glitch, then silence for the remainder of the
message. No intelligible spoken microphone audio."

### Root cause (two independent defects, both measured live)

1. **Channel-count mismatch.** `alsa_input.hw_0_13` (S10+ WDMA1 mic) is a STRICT
   `s16le 2ch 48000Hz` PipeWire source (`audio.channels=2`, `audio.position=FL,FR`).
   The call capture stream requested `1 channel`; PipeWire accepted it but
   delivered **ZERO bytes** (verified: `parecord --channels=1` produced 0 bytes,
   `--channels=2` produced real audio RMS≈440 on both channels).

2. **PipeWire source under-delivery.** Even with a 2-channel stream, the static
   `api.alsa.pcm.source` adapter for `hw:0,13` delivered only **377 bytes/s**
   against the required 192000 bytes/s (measured over 12 s).  The WDMA1 ALSA
   capture DMA never ran at real time through the PipeWire adapter.

### Fix
- Microphone capture moved to **direct ALSA** (`snd_pcm` on `hw:0,13`, 2ch/48 kHz,
  nonblock).  `capture_thread` does `snd_pcm_readi()` → software (L+R)/2 downmix
  → 20 ms mono staging → the unchanged `pull_mic()` uplink.
- Speaker playback remains on PipeWire (`alsa_output.hw_0_1`, always-processing sink).
- Removed the `hw:0,13` node from the PipeWire graph (`51-nuxel-s10-mic.conf`
  now `context.objects = []`), freeing the PCM for radiod's exclusive ALSA open.

### Verification (live)
- `hw:0,13` free (not owned by PipeWire); direct `arecord` captures 360 KB in 3 s
  (real-time 2ch/48 kHz).
- IMS re-registered (`native-sip-200-ok`), LTE `registered`, SIM `Present=true`.
- GNOME Calls (fresh backend-first launch) discovers `/nuxel0` → "Native IMS
  (radiod)" origin cleanly (no duplicate-add spam).

### Deployed (aarch64, checksum-verified)
- `nuxel-radiod` 596f39d2a5ffb276d6176e29fd34929e (this run)
- IMS/LTE/modem state verified via D-Bus `GetProperties`.

### Still PENDING (owner-supervised live only)
The four voicemail round-trip calls (2 Nuxel Phone + 2 GNOME Calls) and carrier
playback.  Owner must physically speak and listen; no unattended calls made.

---

## 2026-12-08 (run 3) — LIVE-DEVICE RECONCILIATION + SPEAKERPHONE ENDGAME (v0.9.46-beta)

### Scope
Reconciled the integrated feature branch (`cs/mobile-stage06-speaker-endgame`,
HEAD `17b61206`) with the live Samsung and committed the uncommitted device-side
telephony fixes that were deployed but missing from source. Built and
checksum-verified both binaries on-device.

### Root causes corrected this run

1. **Microphone capture rate race** (`audio_call.c`). `pull_mic()`'s downmix
   ratio read `a->cap_rate` before the async media open completed; a zero/stale
   rate collapsed the ratio to 1 (no decimation) and produced the chipmunk/
   robotic glitch followed by starved-read silence. `cap_rate`/`play_rate` are
   now initialised to 48000 at allocation time, before any capture thread.

2. **Direct-ALSA capture handle reuse** (`audio_call.c`). Media-open idempotence
   keyed on the removed Pulse `pcap` stream, so repeat calls stacked redundant
   open workers; and a capture handle left in XRUN/non-started state persisted
   into the next call as permanent `-EPIPE`/`-EAGAIN`. The open now tests
   `a->cap`, and teardown drops/closes the ALSA handle.

3. **GNOME Calls phantom outbound object** (`nuxel-ofono-bridge.c`). `Dial`
   returned hardcoded `/nuxel0/voicecall00`, so GNOME Calls tracked a phantom
   object and never bound its dial to the real call (no in-call controls). It
   now polls Radio1 `GetCalls` for the real outbound id and returns
   `/nuxel0/voicecallNN`.

4. **CI packaging drift** (`nuxel-book-player`). Debian builders hardcoded
   `1.0.1` and `bookplayer.yml` referenced `1.0.2` while source was `1.0.3`.
   The deb version is now derived from the tarball.

### New artifacts committed
- `services/nuxel-callaudio-bridge/` — session-bus relay `org.mobian_project.CallAudio`
  → `Radio1Control.SetAudioRoute`/`SetMute` for GNOME Calls Speaker/Mute. This
  lived only on-device before; it is now reproducible from source.
- `nuxel-radiod.service` — `NUXEL_CALL_DEFAULT_ROUTE=speaker` (speakerphone-first;
  earpiece deferred).
- `.gitignore` hardening for private EFS/NV snapshots, call recordings and
  mission working documents.

### Build + provenance (aarch64, on-device)
- `nuxel-radiod`    `b229f96265001400eb1b33591586272c` (built == deployed)
- `nuxel-ofono-bridge` `43ce38252af22b225d8e1f7719252cf6` (built == deployed)
- `nuxel-radio-bridge.c`, `nuxel-dialer/main.c`, `nuxel-radiod.c` byte-identical
  to source.

### Live local qualification
- Built-in mic `hw:0,13` (WDMA1) raw capture: peak 4301, RMS 1811, 0.12% zero
  samples — healthy noise floor, NOT the prior ~99.9% digital silence. The
  NSRC0=SIFM0=WDMA mic crossbar is coherent at capture time.
- IMS registered (`native-sip-200-ok`), SIM `ready`, LTE `registered`, VoLTE
  `available`, call list empty/idle.
- `org.ofono` owned by `nuxel-ofono-bridge`; `GetModems` → `/nuxel0`
  (`Name="Native IMS (radiod)"`).

### Still PENDING (owner-supervised live only)
The four carrier voicemail round trips (2 GNOME Calls + 2 Nuxel Phone), the
GNOME Calls Speaker/Mute physical button verification, Nuxel Phone Dial timing
feel, and the authorized post-deploy reboot. These require the owner to
physically speak, listen, navigate the voicemail menu and re-enter the unlock
PIN after reboot. No unattended carrier calls were made.
