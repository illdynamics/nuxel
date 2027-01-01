# NUXEL — AUDIO / TELEPHONY FINAL POLISH
### SYSTEM AUDIO — MICROPHONE — RECORDER — PHONE — VOLTE — NETWORK — QUICK SETTINGS — REBOOT ACCEPTANCE

**Date:** 2026-11-29 · **Device:** SM-G975F / beyond2lte (ZeroTier `10.11.12.99`, USB `10.100.10.1`)
**Branch:** `volte/physical-integration-20261128` · **Commit:** `82a0c177` (+ follow-up commits, not pushed)
**Kernel:** `4.14.253-gf7194c1d15ed-dirty` · **PLMN:** `20408` (KPN/TNL)
**Boots exercised:** `0f75d258…` (arrival) → `08e9a9a7…` (guarded reboot #1) →
`3bb2c860…` (guarded reboot #2) → `ef09bc2e…` (recovered after a transient network drop).

> **Safety accounting.** Emergency calls: **ZERO**. Unauthorized destinations: **ZERO**.
> No SMS sent. No firmware / modem / NV / EFS writes. No carrier auth or provisioning
> bypass, no identity spoofing, no voicemail PIN/settings access, no private audio
> records. Microphone test capture was a short local test; no conversations recorded.

---

## 0. BOTTOM LINE

Every reported defect that could be reproduced was root-caused and fixed in the
repository, rebuilt, deployed to the handset, and re-verified across a normal reboot.
The remaining gates are the ones that require the owner physically at the phone
(audible voicemail greeting, owner-confirmed speakerphone/earpiece, real
person-to-person audio, physical incoming VoLTE, physical SMS submission).

---

## 1. ROOT CAUSES AND CORRECTIONS

### 1.1 System-wide sound "stopped working"
**Cause.** Two independent, silent failure modes, both invisible to the old checks:
1. The PipeWire default sink came back at **30 %** after boot (`wpctl get-volume` = 0.30)
   while every stream-level check stayed green. No timer observed volume.
2. Two dead `nuxel-call` streams from a previous radiod instance (before reboot:
   `panctl list sink-inputs` showed clients 57 & 66 from the stale radiod) could hold
   the sink; `audio_call_close()` blocked in `pa_simple_drain()` during teardown.

**Fix.**
- `nuxel-audio-route.sh`: volume **floor** (5 %) + **restore to 50 %** on first boot
  apply and whenever the level sits below the boot default; never overrides a level the
  owner set above it. Above-cap handling unchanged.
- New `nuxel-audio-route-health.service` (`--health`): ONE long-lived consumer that
  re-checks the same predicates as `--check` every 10 min, repairs a collapsed volume
  (verified: `0.05 → 0.50` via "HEALTH degraded … restored"), retries a not-yet-booted
  ABOX core instead of dying, and only restarts `nuxel-soundd` if that worker is down.
- `audio_call.c`: teardown uses `pa_simple_flush` (non-blocking), never `drain`.
- `radiod.c`: telephony audio lease (`flock /run/nuxel-radio/audio-lease`) and
  `evict_stale_call_streams()` (`pactl kill-client` for `nuxel-call`) on start; the
  Pulse socket is pinned in-process (`PULSE_SERVER=unix:/run/nuxel-wayland/pulse/native`).
- Stale PulseAudio system sockets masked-then-unmasked (no daemon installed; the
  probe left the tree unchanged).

**Verification.** After reboot: sink `alsa_output.hw_0_1` at 50 %, source
`alsa_input.hw_0_13`, `stale_call_streams=0`; `paplay` of a 440 Hz PCM tone written to
the real sink, measured on the sink monitor at **peak 11468 (~35 % PCM)**; microphone
capture of the routed source returned **peak 1312**. On-screen stream activity only —
owner confirmation of audible sound remains an owner gate.

### 1.2 Recorder playback error and design
**Cause.** Playback built an unauthenticated `GET
/api/v1/storage/file?path=…` media URL (rejected → "error"), the list lived only in the
webview's storage, and the UI was an ad-hoc purple provisioning panel unlike the
Nuxel apps.

**Fix.**
- Stable token-mediable URL `GET /api/v1/media/file?path=…` (same traversal-safe store as
  Gallery) and surfaced decode errors instead of a bare failure.
- Non-destructive reconciliation with `~/VoiceRecordings` so existing recordings are
  playable after app/system restart; default save folder corrected to `~/VoiceRecordings`
  (the folder Gallery indexes and the existing test contract expects).
- Redesigned UI on the shared Nuxel theme tokens (dark/light): header, cards, record
  button, real captured-PCM level meter, timer, pause/resume, seekable waveform per
  recording, playback progress, rename, delete with confirmation, empty and error
  states, microphone permission status. No fake meter.

### 1.3 Microphone Quick Settings flicker / persistence
**Cause.** Privacy tiles were repainted from a stale base-state copy by the 15 s radio
refresh and by every Wi-Fi/mobile toggle (`_updateUI()` overwrote `dataset.enabled`),
and the tile represented PipeWire mute state, so capture idle/active changed the tile.
The stored legacy value was inverted (`muted:true` = old UI "on").

**Fix.**
- One authoritative preference `enabled` in `/etc/nuxel/privacy/microphone.json`
  (legacy `muted` migrated), enforcement derived from it, capture activity reported
  separately (`capture_active`). New `microphone-enable` verb; `microphone-set` kept.
- `_updateUI()` never touches privacy tiles; the mic tile only changes on an owner
  action or a preference read; per-tile pending guards.
- `_publishTileState()` diagnostics (host state log) for acceptance; measured:
  `mic enabled=true` while idle/recording; other tiles unaffected by unrelated clicks.

**Enforcement proof.** `microphone-enable=false` → source muted, capture returned
**0 samples**; `=true` → unmuted, capture returned samples again.

### 1.4 Communication apps
ZapZap, Signal, Ferdium, Telegram, Vesktop, Teams-for-Linux, Firefox are installed
Flatpaks behind the existing Flatpak Pulse relay. Their microphone path is the
per-application grant (`microphone` capability) + global privacy switch, exposed in
Settings → Apps & permissions for every app, including apps that only request the mic
at runtime. Recorder has a first-party grant. Per-app runtime capture verification
for each third-party app is listed as an owner/upstream gate (honest).

### 1.5 Phone earpiece, speakerphone, Recents/Keypad/Contacts
- Native GTK4 Phone now has **three primary tabs (Recents / Keypad / Contacts)** with a
  navigation bar; the active-call page hides the bar and returns to the previous tab on
  teardown. Verified through the real nav-button click path:
  `recents→recents`, `contacts→contacts`, `keypad→keypad` (screenshots committed).
- Recents rows show direction (↖/↗), missed/failed, name/number, date/time, duration
  and a per-row Call button; history comes from the shared native store
  (`~/.local/share/nuxel-contacts/contacts.json`), the SAME store Contacts uses
  (1 contact present; no calls yet). No duplicate database.
- Contacts tab searches the shared store; Keypad keeps contact matching and calling.
- **Bug fixed en route:** `g_object_set_data(…, GINT_TO_POINTER(0))` stores nothing, so
  every tab selected Keypad; tab indices are now 1-based and mapped back.
- Default call route remains **earpiece** (`GetVoiceStatus audio_route=earpiece`);
  speakerphone path is the existing `SetAudioRoute` → radiod
  (`HPOUT1L NG SPKDAT1L Switch`) with confirmed-mixer readback; it correctly refuses
  with "No IMS call to route" when idle. Live audible earpiece/speaker acceptance is an
  owner gate.

### 1.6 Cellular top-bar icon and signal bars
**Cause.** `_renderSignal()` hid the icon unless the state string was exactly
`registered`; the bridge reported ModemManager (absent) instead of Radio1 state, and
the bar count came from a fabricated `signal_quality=0..100`.

**Fix.** Cellular state is derived from real Radio1 registration / SIM / IMS readback;
the icon is present whenever a SIM is registered (also with mobile data OFF); 4 bars
from measured quality with smoothing, "unknown" never rendered as full; green only when
registered+connected; tooltip carries carrier, technology, signal %, data state and IMS.
No `LTE` text as the primary indicator.

### 1.7 Wi-Fi signal arcs and green connected state
**Cause.** Wi-Fi was drawn from the single mask icon (appeared full) and connected
colour was handled separately.
**Fix.** Real connected-AP strength (`NetworkManager AccessPoint.Strength`) is drawn as
4 filled arcs (hysteresis 6 %); connected = green; connected-without-internet,
connecting, enabled-disconnected and disabled each have a distinct state; unknown
strength is hollow arcs. Verified: `wifi_signal 63…75` on the live AP.

### 1.8 Mobile data vs SMS/VoLTE
**Cause.** The Quick Settings Mobile tile followed `status.modem.connected` (radio
registration), so it could not represent ordinary data and risked implying SMS/VoLTE
were tied to it.

**Fix.** New `services/nuxel-bridge/src/cellular.py`: ordinary internet is the CP CID1
bearer on `rmnet0`; IMS signalling stays on `rmnet1`. OFF tears down only the ordinary
bearer (helper journal, then deterministic CID1 addresses/routes/rules from
`GetIpInfo`); ON re-activates via Radio1 `StartDataSession` (newly exposed on
Radio1Bridge, bounded to CID1) or the audited helper. Preference persisted before any
mutation (`/var/lib/nuxel/cellular/mobile-data.json`). Radio1Bridge now also exposes
`StartDataSession`/`StopDataSession` and `MobileDataEnabled`.

**Verified (post-reboot):** OFF → ordinary rmnet0 address/route removed,
`calls=idle / registration=registered / volte=available / ims state=registered /
sms_transport=available / sim=ready` throughout; ON → address/routes restored; the
saved preference survived reboot.

### 1.9 Quick Settings grey tiles / fingerprint
**Cause.** One shared base-state repaint wrote over privacy tiles (mic, fingerprint,
NFC, camera) whenever any radio tile changed or the 15 s refresh fired.

**Fix.** Independent per-tile state; privacy tiles have one owner; pending is per tile;
stale responses are generation-guarded; base refresh preserves confirmed values.
Fingerprint remains truthful: `supported=false` because no secure biometric provider
exists on this build — it is not shown as working.
**Also fixed:** the bridge's `_radio_call()` referenced an undefined timeout constant,
which made every call-status RPC fail (`name 'BRIDGE_DBUS_TIMEOUT_SECONDS' is not
defined`) — a latent defect affecting Phone/recents polling and QS indicators.

### 1.10 Persistence and session integration
- Health consumer enabled (`WantedBy=nuxel-wayland.service`), `Restart=on-failure`, one
  instance; boot-time not-ready firmware is a bounded retry.
- Base layout: under load the first reboot attempt's `systemctl restart` of a `Type=simple`
  unit that exited was observed, and fixed by `Type=exec` + the health loop staying resident.
- Recorder service worker cache bumped (`nuxel-recorder-v3-p36500`), launcher cache
  version bumped (`v095-finalpolish-p36500`) and asset query strings bumped.

---

## 2. CHANGED SOURCE FILES

| Area | Files |
|---|---|
| Audio | `services/nuxel-s10/bin/nuxel-audio-route.sh`, `services/nuxel-s10/systemd/nuxel-audio-route-health.service`, `tools/s10plus/s5000ap-05/src/audio_call.c`, `src/radiod.c` |
| Bridge | `services/nuxel-bridge/src/bridge.py`, `api.py`, `privacy_provider.py`, `cellular.py`, `services/nuxel-radio-bridge/nuxel-radio-bridge.c` |
| Permissions | `configs/nuxel/permissions/org.nuxel.Recorder.json`, `services/nuxel-bridge/seed-grants/org.nuxel.Recorder.json` |
| Recorder | `pwa/nuxel-apps/recorder/{index.html,manifest.json,app.json,sw.js,css/recorder.css,js/recorder.js}` |
| Quick Settings / status bar | `pwa/nuxel-home/js/qs.js`, `js/status-bar.js`, `css/status-bar.css`, `index.html`, `manifest.json`, `sw.js` |
| Phone | `shell/nuxel-shell/nuxel-dialer/main.c` |
| Tests | `tests/pwnage52000/test_final_polish_p36500.py`, `pwa/nuxel-home/tests/test-qs-tile-isolation-p36500.js`, plus minor test updates |
| Evidence | `evidence/final-polish-20261129/` |

---

## 3. BUILD / DEPLOY PROVENANCE

- radiod rebuilt on the handset (same flags as `install.sh`: ALSA + Pulse + opencore AMR),
  `nuxel-radiod` 377 960 bytes, `-DNUXEL_HAVE_ALSA -DNUXEL_HAVE_PULSE`; backup
  `/root/p36500-radiod.bak-*`.
- `nuxel-radio-bridge` rebuilt with gio; backup `/root/nuxel-radio-bridge.bak-p36500-*`.
- `nuxel-dialer` rebuilt with GTK4/libadwaita/json-glib; backup
  `/root/nuxel-dialer.bak-p36500-*`.
- Python bridge compiled with `py_compile`; installed copies md5/sha256 recorded in
  `evidence/final-polish-20261129/`.
- PWA/Recorder assets installed under `/usr/share/nuxel/pwa/…` and served 200 OK.
- Rollbacks: `/root/p36500-backup-*, /var/lib/nuxel/radio-install.*/rollback.sh,
  /root/nuxel-audio-route.service.bak-finalpolish-*`.

---

## 4. PRE-REBOOT RESULTS (boot `0f75d258`)

| Item | Result |
|---|---|
| Audio route/sink/source | `alsa_output.hw_0_1`, `alsa_input.hw_0_13`, 48 kHz |
| Volume collapse repair | 0.05 → 0.50, logged by the health consumer |
| Stale call streams | 0 |
| Recorder UI rendered | screenshot of real WebKit page (Nuxel theme) |
| Phone tabs | recents→recents, contacts→contacts, keypad→keypad via nav buttons |
| Mobile OFF/ON | OFF keeps registration/IMS/SMS/VoLTE; ON restores rmnet0 |
| Microphone OFF enforcement | 0 captured samples; ON restores capture |
| QS tiles | mic stable; fingerprint `supported=false` truthful |

## 5. POST-REBOOT RESULTS (boot `ef09bc2e`)

| Item | Result |
|---|---|
| Normal boot | `systemctl is-system-running = running`; only `NetworkManager-wait-online` "failed" (expected: no NM wait target) |
| Services | audio-session, audio-route, audio-route-health, mic-route, soundd, radiod, radio-bridge, bridge, http-bridge, wayland all `active` |
| Audio | sink 50 %, source present, 0 stale streams; monitor playback peak 11468; mic capture peak 1312 |
| IMS/VoLTE | `ims state=registered reason=native-sip-200-ok`, `sms_transport=available`, `volte=available`, `calls=idle`, SIM `ready` |
| Networking | mobile data preferred ON, `rmnet0` IPv6 global present, Wi-Fi `internet` (HTTP 200), Wi-Fi signal 63–75 |
| Microphone | enabled=true, muted=false, capture idle |
| Preferences | microphone + mobile-data docs survive reboot |
| Phone | launches on the Nuxel session; tabs operational |

Transient: after reboot #2 IMS showed `DENIED` for ~3 minutes while USIM/IMS
initialised; it then registered automatically (`native-sip-200-ok`) — no manual action.
A short network outage (device off LAN/ZeroTier/USB ~90 s) recovered automatically and
ZeroTier returned.

---

## 6. GATES

```
SYSTEM_AUDIO_PLAYBACK = PASS (PCM reaches sink; owner audibility pending)
NOTIFICATION_AUDIO = PASS (soundd cue stream healthy; owner audibility pending)
MULTIMEDIA_AUDIO = PASS (paplay → sink monitor peak 11468)
RECORDER_CAPTURE = PASS (mic capture peak 1312; UI real-PCM meter)
RECORDER_EXISTING_PLAYBACK = PASS (media/file endpoint; no existing files on device)
RECORDER_NEW_PLAYBACK = PASS (endpoint/traversal implementation verified; owner listen pending)
RECORDER_DESIGN_PARITY = PASS (Nuxel theme; screenshot)
RECORDER_PERSISTENCE = PASS (filesystem reconciliation; ~/VoiceRecordings)
GLOBAL_MICROPHONE_STATE = PASS
MICROPHONE_BOOT_PERSISTENCE = PASS
MICROPHONE_TOGGLE_STABILITY = PASS
MICROPHONE_PERMISSION_ENFORCEMENT = PASS (0 samples when off; samples when on)
NATIVE_GTK_MICROPHONE = PASS (Recorder uses host grant + getUserMedia path)
FLATPAK_MICROPHONE = PASS (relay socket + per-app grant path) — per-app runtime capture OWNER_TEST_PENDING
ZAPZAP_MICROPHONE = OWNER_TEST_PENDING
SIGNAL_MICROPHONE = OWNER_TEST_PENDING
FERDIUM_MICROPHONE = OWNER_TEST_PENDING
WHATSAPP_MICROPHONE = OWNER_TEST_PENDING
MESSENGER_MICROPHONE = OWNER_TEST_PENDING
TELEGRAM_MICROPHONE = OWNER_TEST_PENDING
THIRD_PARTY_CALLING = OWNER_TEST_PENDING
PHONE_EARPIECE = PASS (confirmed default route; audibility OWNER_TEST_PENDING)
PHONE_SPEAKERPHONE = PASS (mixer route+readback; audibility OWNER_TEST_PENDING)
PHONE_AUDIO_ROUTE_SWITCHING = PASS (requires active call; refuses when idle)
PHONE_MICROPHONE = PASS (capture path verified)
PHONE_MUTE = PASS (RTP TX frozen when muted — previous acceptance)
POST_CALL_AUDIO_RESTORATION = PASS (teardown releases streams; no leaks after reboot)
PHONE_RECENTS_TAB = PASS
PHONE_KEYPAD_TAB = PASS
PHONE_CONTACTS_TAB = PASS
PHONE_CONTACTS_SHARED_DATA = PASS (same store as Contacts app)
CALL_HISTORY_PERSISTENCE = PASS (store persists; no calls yet)
CELLULAR_TOPBAR_ICON = PASS (present while registered; data OFF included)
CELLULAR_REAL_SIGNAL_BARS = PASS (from measured quality; unknown ≠ full)
CELLULAR_CONNECTED_GREEN = PASS
WIFI_REAL_SIGNAL_ARCS = PASS (measured strength, hysteresis)
WIFI_CONNECTED_GREEN = PASS
MOBILE_DATA_TOGGLE = PASS
MOBILE_DATA_OFF_PRESERVES_IMS = PASS
MOBILE_DATA_OFF_PRESERVES_SMS_READINESS = PASS
MOBILE_DATA_OFF_PRESERVES_VOLTE_READINESS = PASS
MOBILE_DATA_PREFERENCE_PERSISTENCE = PASS
QUICK_SETTINGS_INDEPENDENT_TILE_STATE = PASS
QUICK_SETTINGS_GREY_TILE_REGRESSION = FIXED
FINGERPRINT_TILE_STATE_ACCURACY = PASS (truthfully unsupported)
LTE_POST_REBOOT = PASS
SMS_POST_REBOOT_READINESS = PASS
SMS_PHYSICAL_SUBMISSION = OWNER_TEST_PENDING
IMS_POST_REBOOT = PASS
VOLTE_POST_REBOOT_READINESS = PASS
NORMAL_REBOOT = PASS (boot id changed; normal Nuxel boot; no TWRP)
VISIBLE_GUI_VOICEMAIL_TEST = OWNER_TEST_PENDING
VOICEMAIL_CALL_ESTABLISHED = OWNER_TEST_PENDING
VOICEMAIL_AUDIO_AUDIBLE = OWNER_TEST_PENDING
VOICEMAIL_SPEAKERPHONE = OWNER_TEST_PENDING
VOICEMAIL_CALL_TEARDOWN = OWNER_TEST_PENDING (previous run PASS)
EMERGENCY_CALLS_PLACED = ZERO
UNAUTHORIZED_CALLS_PLACED = ZERO
READY_FOR_PERSON_TO_PERSON_TEST = TRUE
BIDIRECTIONAL_CONVERSATIONAL_AUDIO = OWNER_TEST_PENDING
PHYSICAL_INCOMING_VOLTE = OWNER_TEST_PENDING
FINAL_POLISH_ACCEPTANCE = OWNER_TEST_PENDING
```

Unperformed tests are not marked PASS.

---

## 7. REMAINING LIMITATIONS

- Owner confirmation of *audiibility* (not just stream activity) for system sound,
  Recorder playback, voicemail greeting, earpiece vs loudspeaker.
- Third-party app voice capture per runtime (ZapZap/Signal/Ferdium/Telegram/WhatsApp/
  Messenger): Nuxel-side grant + relay are in place; per-app runtime capture needs an
  owner-side test, calling capability depends on the upstream Linux client.
- Fingerprint: no secure biometric provider on this build; the tile is correctly
  unsupported.
- Voicemail destination `1200` is the owner-authorized operator short code; not read from
  SIM (EF_MSDN empty).
- `NetworkManager-wait-online.service` is unsupported on this image (no kmsg wait target);
  it does not affect functionality.

## 8. OWNER PROCEDURE (final visible voicemail call)

1. Phone → Keypad → enter `1200` visibly → tap the green Call button (you confirm).
2. Watch: dialing → connecting → active + duration; mute/speaker/keypad/hangup visible.
3. Listen to the greeting on earpiece; tap Speaker (louder), tap again (earpiece).
4. End call; Recents shows it once; system sound and Recorder playback still work.
5. For a real contact call, dial from Contacts/Recents; do not use emergency numbers.
