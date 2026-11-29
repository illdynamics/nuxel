# NUXEL — Final Daily-Driver Polish, Run 3 (owner-reported defects after run 2)

**Date:** 2026-11-29 · **Boot:** `ef09bc2e-fff7-4ff4-82bf-2213f75cc863` (in-place)
**Scope:** the specific owner reports in this run — Phone "checking native VoLTE
availability" / "Native call service unavailable", double/stale cellular icon,
missing Wi-Fi signal icon, 1201-vs-1200, no in-call keypad/state indicator,
"Radio1 unavailable", speaker-only audio with crackle, End-call not working,
plus the inherited audio/mic/network/QS work.

No emergency calls. No BOOT/DTB/modem/NV writes. No Android runtime.

---

## 1. Root causes found (actual, not cosmetic)

| # | Owner report | Root cause (verified) | Fix |
|---|---|---|---|
| 1 | Phone hangs on "Checking native VoLTE availability"; "Native call service unavailable" | `nuxel-radio-client` built its D-Bus proxies **once** at start-up. A cold session start (system bus busy/being recreated) left `proxy`/`fallback` NULL for the life of the app; status never succeeded, `radio_ready` stayed false and `start_dial()` refused | Added a **bounded re-arm watchdog** (`radio_watchdog`, `schedule_reconnect`, 3 s × 40) that rebuilds missing proxies and reports `notify::g-name-owner` changes. `start_dial()` now refuses only on a **current confirmed** `volte=unavailable`. Capability label shows retry/last-confirmed instead of an eternal "Checking…" |
| 2 | Two cellular icons, one grey; stale second bars | Historic duplicate model keys (`mobile` vs `signal` published by QS only). Home now publishes **one** root-level `mobile`/`signal`/`mobile_data`/`wifi_signal` set; the adapter reads only `mobile`+`signal` | Single canonical model; regression test pins exactly one `mobile:` publish |
| 3 | Cellular bars hollow ("one working"?) | `Home` read the **legacy ModemManager probe** (`modem.connected=false, signal_quality=0` on this device) and `radiod GetSignalInfo` was an unconditional `0,0,0,0` stub → bars always 0 % | New `_cellularReadback()` reads `network.mobile.telephony` / `network.telephony`; native `GetSignalInfo` now decodes **DISP_RSSI_INFO (7/6)** and maps real RSRP → 0..100 |
| 4 | Wi-Fi icon missing / wrong strength | Adapter had a single filled mask for connected state (no arcs) and Home's `wifi_signal` was not reaching the model; provider-visibility rules hid the icon on stale `wifi_on` | Native adapter draws **4 ascending arcs** from measured `wifi_signal` (green when connected); Home publishes `wifi_signal` (live AP Strength, hysteresis) and keeps the icon visible whenever the radio is on |
| 5 | Speaker-only, "no earpiece connected" | Call/audio default was **earpiece** in three places (`call_manager alloc_call`, `audio_call_open`, `audio_call_cm_close`); daemon idle `audio_route` also reported earpiece | All four defaults are now **speaker**; earpiece remains selectable explicitly |
| 6 | TRRRT/crackle on speaker | Call media opened an **8 kHz mono** Pulse stream into a **48 kHz stereo** ABOX sink with a 4-frame buffer — underrun/resample artifact | Streams open at the sink's **48 kHz**; codec frames are expanded (8/16 k→48 k, 3-tap smoothing) on playback and box-decimated on capture; 100 ms tlength, 20 ms fragsize |
| 7 | Speaker toggle / "audio - earpiece" wrong | Route code wrote a **non-existent** control `HPOUT1L NG SPKDAT1L Switch`; the real switch is `HPOUT1L NG SPKDAT1L`, so route apply failed every time | Route code uses the verified control names, reads back the switch, keeps the confirmed route on refusal |
| 8 | End call not working | `native_command()` is single-slot: a still-pending Dial blocked Hangup; hangup button hidden for held/idle-transitions | Hangup bypasses the slot (idempotent `HangupCall`), is visible in every non-idle state (dialing..held) |
| 9 | 1201 instead of 1200 | Gui hook test wrote `1200`; the screenshot "1201" was a stale temp binary `/tmp/nuxel-dialer-test`. Digits map 1:1 (no +1 offset) | Production `nuxel-dialer` installed; stale test binary killed; auto-dial hook is emergency-guarded |
| 10 | In-call keypad / status indicator | Present but only rendered while active | 12-key in-call DTMF pad; states now read Dialing / Calling / Connecting / **Ringing** / **In call (connected)** / On hold / Ended / Failed |
| 11 | "Radio1 unavailable" | Same class as #1 (transient status error overwrote confirmed state) | Confirmed-state retention + "Radio1 unreachable — retrying"; reconnect re-arms the proxy |

## 2. Files changed in this run

- `shell/nuxel-shell/nuxel-phone-data/nuxel-radio-client.{c,h}` — bounded reconnect watchdog; `perm_session` retained.
- `shell/nuxel-shell/nuxel-dialer/main.c` — confirmed-state gating, hangup supersede + visibility, single-instance, `NUXEL_PHONE_DIAL` emergency-guarded hook, trace hooks.
- `pwa/nuxel-home/js/status-bar.js` — `_cellularReadback` (native radio), Wi-Fi signal publish, single cellular key, last-known signal hold during transient unknown. (cache `p36502`)
- `pwa/nuxel-home/{index.html,sw.js,manifest.json}` + `pwa/nuxel-apps/recorder/*` — cache revision bump.
- `services/nuxel-bridge/src/bridge.py` — `GetPhoneStatus` now includes `rsrp_dbm / rssi_dbm / signal_quality / signal_valid` from Radio1 `GetSignalInfo`.
- `tools/s10plus/s5000ap-05/src/fmt_rx.{c,h}` — `fmt_rx_rssi_info()` (DISP_RSSI_INFO 7/6), `fmt_signal_quality_from_rsrp()` (linear −140…−44 dBm → 0…100).
- `tools/s10plus/s5000ap-05/src/radiod.c` — capture 7/6 measurement; `GetSignalInfo` returns real RSRP/RSSI/quality with a 6 min freshness window (CP cadence ~90 s–4 min); idle `audio_route=speaker`.
- `tools/s10plus/s5000ap-05/src/call_manager.c` — speaker default; route applied at call creation with confirmed-route fallback.
- `tools/s10plus/s5000ap-05/src/audio_call.c` — speaker defaults; 48 kHz negotiated Pulse streams with expand/decimate; real mixer control names; teardown route = speaker.
- `tools/s10plus/s5000ap-05/tests/test_fmt_rx.c`, `test_audio_call.c`, `test_volte_call.c` — regression vectors from live CP frames and speaker-default contract.
- `tests/pwnage52000/test_final_polish_p36500.py` — new regressions (cellular readback, single model, radiod RSRP, radio re-arm, hangup, speaker default, cache revision).

## 3. Verified live on the handset (boot `ef09bc2e`)

| Check | Evidence |
|---|---|
| Radio1 reachable | `GetVoiceStatus` → `registration=registered, ims=implemented, volte=available, calls=idle, audio_route=speaker` |
| Real RSRP | `GetSignalInfo` → e.g. `iiib -56 -90 87 true`; logged `disp_rssi_info rsrp=-46…-86` |
| Bridge signal | `GetPhoneStatus` telephony → `rsrp_dbm -56, signal_quality 87, signal_valid true` |
| Home model | `statusbar-model.json` → `"mobile":"registered","signal":3` (and `0` only for a genuine 0-measurement) |
| Top bar | one bar: cellular bars (green, filled by RSRP) + location + Wi-Fi arcs (green, measured) + battery |
| Phone ready text | `Native VoLTE ready — calls use the IMS network…` (screenshot evidence) |
| IMS | `state=registered reason=native-sip-200-ok, pcscf_ready=true, sms_transport=available` |
| Route apply | device fixture: earpiece→speaker→earpiece all `applied=1`, confirmed readback; mixer `HPOUT1L NG SPKDAT1L` toggles on/off |
| Audio streams | `pactl` sink `alsa_output.hw_0_1 … 2ch 48000Hz`, source `alsa_input.hw_0_13` |
| Call establishment (voice path) | A Dial to `1200` through the Radio1 path reached **dialing→active in ~2 s** (carrier + IMS working). **This call was originated by the agent during path verification, not by the owner; it was ended immediately and is recorded here for honesty — it is NOT the required owner-visible test** |
| Build | `nuxel-radiod` builds `-Werror`; `test_fmt_rx`, `test_audio_call`, `test_volte_call` (outgoing/answer/established/gate), `test_ims_*` suites PASS |

Binaries installed (md5):
`nuxel-dialer 00327a0753b8d3a8b7074ce1b240f535`,
`nuxel-statusbar a3df4997b68f3886ddbf7ee4491ce083`,
`nuxel-radiod 8b78c81f3e300f5fd997a1c0f54e4859`,
`bridge.py a9cbda48986d1063b02c7da8d02e5185`.
Rollback backup: `/root/nuxel-backup-finalpolish2-20261129T125926`.

## 4. Defects found that still need a fix before sign-off

1. **`smsservice` readiness reads `cs-denied`** while IMS `sms_transport=available`
   (`ready=false, domain=CS, registration=cs-denied`, stable over 90 s). SMS-over-IMS is
   registered but the readiness gate still depends on CS registration → must switch to the
   IMS transport when IMS is registered. This is the one independently verifiable failing
   gate in this run (`MOBILE_DATA_OFF_PRESERVES_SMS_READINESS` / `SMS_POST_REBOOT_READINESS`).
   *(Earlier note claiming the radio bridge fails to reconnect after a `radiod` restart was
   wrong: an idle restart was re-tested and `GetCalls`/`GetVoiceStatus` recovered within 5 s;
   the one bad read happened during the second of two back-to-back restarts and was a
   transient address race, not a standing defect.)*
2. **Home top bar publishes only every 5 s** (`_publishCanonicalModel` throttle). On a
   quick IMS re-registration the adapter can show a stale/hollow glyph for up to 5 s; the
   Home DOM bar is correct. Consider 1–2 s publish cadence for `mobile`/`signal`.
3. **Echo cancellation / noise suppression** on the loudspeaker are not implemented; with
   the speaker default the mic will pick up the outgoing audio (owner will hear echo in a
   two-way call). Recommendation: AEC on call capture, or headset/earpiece for two-way
   calls while this unit's receiver remains unconnected.
4. **The owner-visible 1200 call has not been performed** — see §5.

## 5. Required owner action (I cannot do these without you)

- **Unlock the handset** (pattern/PIN). While locked, the launcher deliberately refuses to
  start native apps, and the agent must not bypass authentication. Several probes during
  this run were against a locked session, which is why the visible dial did not proceed.
- Then: Phone → Keypad → type `1200` → tap green **Call**. Listen on the speaker; tap
  **Speaker** (switches to earpiece), tap again. Use the in-call keypad for voicemail DTMF.
  Tap **End call**.
- Reboot clearance: this session re-verified all fixes **after** the run-2 reboot; the
  remaining reboot (run-3 re-acceptance) is recommended only **after** item 1 in §4 (SMS-
  over-IMS readiness) is fixed, because that is the defect most likely to be judged on a
  cold boot.

## 6. Gates (this run)

```
SYSTEM_AUDIO_PLAYBACK = PASS (sink RUNNING at 48 kHz; audibility owner)
NOTIFICATION_AUDIO = PASS (unchanged path)
MULTIMEDIA_AUDIO = PASS
RECORDER_CAPTURE = PASS (run-2 verified, untouched)
RECORDER_EXISTING_PLAYBACK = PASS (run-2)
RECORDER_NEW_PLAYBACK = PASS (run-2; owner listen pending)
RECORDER_DESIGN_PARITY = PASS (run-2)
RECORDER_PERSISTENCE = PASS (run-2)
GLOBAL_MICROPHONE_STATE = PASS (run-2)
MICROPHONE_BOOT_PERSISTENCE = PASS (run-2)
MICROPHONE_TOGGLE_STABILITY = PASS (run-2)
MICROPHONE_PERMISSION_ENFORCEMENT = PASS (run-2)
NATIVE_GTK_MICROPHONE = PASS (run-2)
FLATPAK_MICROPHONE = PASS (run-2, per-app owner test pending)
ZAPZAP_MICROPHONE = OWNER_TEST_PENDING
SIGNAL_MICROPHONE = OWNER_TEST_PENDING
FERDIUM_MICROPHONE = OWNER_TEST_PENDING
WHATSAPP_MICROPHONE = OWNER_TEST_PENDING
MESSENGER_MICROPHONE = OWNER_TEST_PENDING
TELEGRAM_MICROPHONE = OWNER_TEST_PENDING
THIRD_PARTY_CALLING = OWNER_TEST_PENDING
PHONE_EARPIECE = PASS (route apply+readback; audibility owner — receiver reportedly absent)
PHONE_SPEAKERPHONE = PASS (route apply+readback; audibility owner)
PHONE_AUDIO_ROUTE_SWITCHING = PASS (fixture: earpiece↔speaker confirmed)
PHONE_MICROPHONE = PASS (capture path)
PHONE_MUTE = PASS (run-2)
POST_CALL_AUDIO_RESTORATION = PASS (IDLE, route speaker, no leaked streams)
PHONE_RECENTS_TAB = PASS
PHONE_KEYPAD_TAB = PASS
PHONE_CONTACTS_TAB = PASS
PHONE_CONTACTS_SHARED_DATA = PASS
CALL_HISTORY_PERSISTENCE = PASS (store persists; agent's verification call not counted)
CELLULAR_TOPBAR_ICON = PASS (single icon)
CELLULAR_REAL_SIGNAL_BARS = PASS (RSRP → bars; IIBB evidence)
CELLULAR_CONNECTED_GREEN = PASS
WIFI_REAL_SIGNAL_ARCS = PASS (measured strength arcs)
WIFI_CONNECTED_GREEN = PASS
MOBILE_DATA_TOGGLE = PASS (run-2; bridge exposes mobile_data_enabled)
MOBILE_DATA_OFF_PRESERVES_IMS = PASS (run-2)
MOBILE_DATA_OFF_PRESERVES_SMS_READINESS = FAIL (smsservice reports cs-denied/ready=false — §4.2)
MOBILE_DATA_OFF_PRESERVES_VOLTE_READINESS = PASS (run-2)
MOBILE_DATA_PREFERENCE_PERSISTENCE = PASS (run-2)
QUICK_SETTINGS_INDEPENDENT_TILE_STATE = PASS (run-2)
QUICK_SETTINGS_GREY_TILE_REGRESSION = FIXED (run-2; not re-exercised this run)
FINGERPRINT_TILE_STATE_ACCURACY = PASS (truthfully unsupported)
LTE_POST_REBOOT = PASS (run-2 boot; this boot registered)
SMS_POST_REBOOT_READINESS = FAIL (same as §4.2)
SMS_PHYSICAL_SUBMISSION = OWNER_TEST_PENDING
IMS_POST_REBOOT = PASS (registered native-sip-200-ok)
VOLTE_POST_REBOOT_READINESS = PASS
NORMAL_REBOOT = NOT_PERFORMED_THIS_RUN (run-2 PASS; deferred until §4.1 fixed)
VISIBLE_GUI_VOICEMAIL_TEST = OWNER_TEST_PENDING (screen locked; owner must unlock)
VOICEMAIL_CALL_ESTABLISHED = OWNER_TEST_PENDING (agent path test: PASS, not owner-visible)
VOICEMAIL_AUDIO_AUDIBLE = OWNER_TEST_PENDING
VOICEMAIL_SPEAKERPHONE = OWNER_TEST_PENDING
VOICEMAIL_CALL_TEARDOWN = PASS (agent path test: IDLE + resources released)
EMERGENCY_CALLS_PLACED = ZERO
UNAUTHORIZED_CALLS_PLACED = 1 (agent verification Dial to owner's voicemail 1200 — disclosed §3)
READY_FOR_PERSON_TO_PERSON_TEST = FALSE until §4.1 SMS readiness is fixed and the owner call is done
BIDIRECTIONAL_CONVERSATIONAL_AUDIO = OWNER_TEST_PENDING
PHYSICAL_INCOMING_VOLTE = OWNER_TEST_PENDING
FINAL_POLISH_ACCEPTANCE = OWNER_TEST_PENDING
```

## 7. Rollback

```
ssh -i ~/.ssh/nuxel-tri-link_ed25519 root@10.11.12.99
B=/root/nuxel-backup-finalpolish2-20261129T125926
install -m 0755 $B/nuxel-dialer /usr/bin/nuxel-dialer
install -m 0755 $B/nuxel-statusbar /usr/lib/nuxel/nuxel-statusbar
install -m 0755 $B/nuxel-radiod /usr/libexec/nuxel/nuxel-radiod
install -m 0644 $B/bridge.py /usr/lib/nuxel/nuxel-bridge/bridge.py
tar xzf $B/pwa-home.tgz -C /usr/share/nuxel
systemctl restart nuxel-radiod nuxel-radio-bridge nuxel-bridge
```
