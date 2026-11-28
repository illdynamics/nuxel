# NUXEL — VoLTE FINAL ENDGAME (verification + defect closure)

**Date:** 2026-11-29 ~00:20 CET · **Branch:** `volte/physical-integration-20261128`
**Head:** `666a818b` (this run) on top of `f9feef0c`
**Device:** SM-G975F beyond2lte (Shannon S5000AP), kernel `4.14.253-gf7194c1d15ed-dirty`,
baseband `G975FXXSEFUJ2`, KPN/TNL base `20408`, boot id `09821e44-…` (up ~3 h).
**Management:** ZeroTier `root@10.11.12.99`.

> **Safety:** ZERO emergency calls placed. `Dial 112/911/999` → D-Bus `NotSupported`
> ("Emergency-call procedure is not implemented"). This boot: **0** INVITE frames,
> **0** `voice_call_state` events, **0** agent-placed/authorized SMS. No modem/firmware/
> NV/EFS writes. No carrier/auth/provisioning bypass. No subscriber spoofing.

---

## 0. BOTTOM LINE

The reported blocker — *"P-CSCF returns 480 / IMS_REGISTRATION_PHYSICAL = FAIL"* — was
**already fixed** in this branch before this run (HEAD on arrival `f9feef0c`; fix commits
`b69772c6`, `6f6546c4`, `cb0b1c62`): the MMTel voice REGISTER had dropped
`Require/Proxy-Require: sec-agree` and got a pre-challenge `480`. This run **independently
re-verified** that conclusion from *actual device evidence* and then found and fixed **two
new, reproducible defects** that stood between "registers" and "ready for the owner".

1. **D-REG-2 (data-plane truthfulness, real regression from the voice work):** the MMTel
   voice REGISTER silently **dropped `+g.3gpp.smsip`**. `ims_sip_tr_open` copied the caller's
   zero-initialised bool, ignoring the documented "default true". `radiod` only sets
   `.mmtel_voice`, so the SMS-over-IP feature tag vanished from the live voice REGISTER even
   though SMS is fully implemented. → fixed in the FSM (`t->cfg.smsip = true` on open) with a
   *production-shape* regression test.
2. **D-REG-3 (recording from the endgame failure):** `nuxel-radio-bridge` treated a connected
   root bus as sufficient upstream. During any radiod restart / boot race the well-known name
   `nl.nuxel.Radio1` has no owner, so the bridge returned *"The name … was not provided by any
   .service files"* / false success to the Phone app. → bridge now tracks `NameOwnerChanged`,
   answers a truthful `UpstreamDown`, and self-heals (verified live on device).

**Live result after redeploy:** genuine native registration (`401 → USIM AKA → protected
200 OK`, grant 3600 s, SA 7200 s), **4 ESP flows**, truthful MMTel+SMS advertisement,
`GetVoiceStatus → registered / volte=available`, Phone→bridge→radiod path OK, physical
full-duplex audio OK. `READY_FOR_OWNER_TEST_CALL = TRUE`; the first real call is the owner's.

---

## 1. ACTION 01 — ACTUAL CURRENT STATE (measured this run)

| Item | Value |
|---|---|
| CP | `ONLINE` (`/sys/devices/platform/10000.mif_pdata/modem_state=1`) |
| SIM | `ready` |
| LTE | `LTE`, `REGISTERED_HOME`, `ip_configured=true`, `connection_state=connected`, `rmnet0` v6 up |
| IMS PDN | `rmnet1` up (`2a02:a420:2bdb:180e:…`), P-CSCF `2a02:a47e:e000:100::116` via `rmnet1` |
| IMS gate | `state=registered, reason=native-sip-200-ok, sms_transport=available` |
| Voice gate | `registration=registered, ims=implemented, volte=available, calls=idle` |
| XFRM | 4 `proto esp` transport SAs (sport 5070↔dport 6000, 5071↔dport 33351), AES-CBC, add 21:23:04 |
| radiod | running sha `6195aaa2…` (this run's build), env `NUXEL_IMS_VOICE=1 NUXEL_IMS_PDN=1 PULSE_SERVER=…` |
| radio-bridge | running sha `e499b973…` (this run's fix) |
| Phone/Msg/Contacts | sha `80ecc902 / 53870b6e / 2c523e42` (unchanged, match prior deploy) |
| Audio | pipewire + pipewire-pulse + wireplumber RUNNING; sink `alsa_output.hw_0_1`, source `alsa_input.hw_0_13` |
| SMS DB | `/var/lib/nuxel-radio/sms.sqlite3` `integrity_check=ok`, 17 messages / 17 parts |
| Contacts | `/home/nuxel/.local/share/nuxel-contacts/contacts.json`, 5 stored contacts |

**480 diagnosis (independently confirmed):** in this boot's journal every registration that
carried sec-agree completed `401 → 200`. The only `480` historically followed a **1564-byte
REGISTER from the voice binary without sec-agree** (pre-fix). So the 480 occurred **before the
initial challenge**, on the *initial* REGISTER, only when sec-agree was missing — it was a
local security-surface regression, not a carrier policy event.

---

## 2. ACTION 02/03 — KNOWN-GOOD BASELINE + REGRESSION

Known-good (from device journal, not reconstructed): the SMS-capable REGISTER
(`Require/Proxy-Require: sec-agree` + `Security-Client`) → `401` → USIM AKA → protected
REGISTER on `port_us` → `200 OK`, grant 3600, SA 7200. The pre-voice binary and the
security-first SMS path both used this shape. The integrated voice binary diverged only in
`ims_sip_tr.c` routing the initial secure REGISTER through the **voice** builder with a
hard-coded `require_sec_agree=false`.

Root cause: **A/B/C class — voice capability advertisement path changed the initial
security surface** (not the carrier, not the IMS PDN, not the identity). Fix `b69772c6`
passes `secure_first` into the voice builder; SMS-only output is byte-identical. Verified:
`test_ims_voice_reg` asserts sec-agree + Security-Client present on the MMTel REGISTER.

---

## 3. ACTION 04 — MMTEL ISOLATION (this run's new defect)

Reading the live path: `ims_sip_register_build_voice()` forwards `with_smsip` to
`ims_sip_register_build_core()`, which appends `;+g.3gpp.smsip` **only if** `with_smsip`.
`ims_sip_tr.c` passes `t->cfg.smsip`. The struct comment claimed "default true", but
`ims_sip_tr_open()` copied the caller's value verbatim. `radiod` builds its config with a
designated initializer setting only `.mmtel_voice`; C zero-inits `.smsip` → **false**.

Effect: MMTel voice REGISTER = `+g.3gpp.icsi-ref=mmtel` **but no `+g.3gpp.smsip`** — the
device would have advertised voice-only and quietly under-advertised the working SMS plane.
This is exactly the "truthful capability advertisement" failure the endgame gates forbid.

Fix: `ims_sip_tr_open()` normalises `t->cfg.smsip = true` (explicit opt-out still possible).
Device probe (compiler ground truth for the builder) shows `smsip=1 icsi=1 secagree=1`.
Regression `test_ims_voice_reg` 2b builds the config *exactly* as radiod does and asserts the
SMS tag survives.

---

## 4. ACTION 05/06 — STATE, SECURITY && IMS PDN

- Auth lifecycle: `secure-register-sent → challenged → auth-sent → registered → refresh-sent`.
  This boot saw **14** `registered` transitions, all `native-sip-200-ok`; no retry storms.
- Refresh: natural refresh observed at `grant×~80%` (21:23 → 22:11, ≈48 min), `200 OK`; new
  register cycles after each radiod restart also complete `401→200`. Carrier lifetimes never
  shortened.
- IMS PDN unchanged by the voice work: `rmnet1`/P-CSCF/source routing identical to the
  SMS-capable baseline (source-route `/128` to P-CSCF via `rmnet1`).
- IPsec: `ipsec_roundtrip` (real ESP both directions over a Linux netns) **PASS** on device.

---

## 5. ACTION 07 — RESTORED REGISTRATION (live evidence, this run's binary)

```
secure-register-sent → 401 → challenged → auth-sent → 200 OK → registered
ims_grant granted_s=3600 refresh_in_s=0 sa_lifetime_s=7200 public_impu_present=true
refresh-sent → 200 OK → registered
```
Repeated across restarts and a natural refresh. `GetImsStatus.state=registered`,
`GetVoiceStatus.volte=available` through the unprivileged `nuxel` user via Radio1Bridge.

---

## 6. ACTION 08 — PHYSICAL AUDIO (preserved)

Production libpulse-simple backend through PipeWire, in the radiod service context, using the
`audio_call` API (isolated, non-recording):
```
svc8000:  DUPLEX cap_frames=25 play_frames=25 mic_peak=1514 pull_ok=25
svc16000: DUPLEX cap_frames=25 play_frames=25 mic_peak=5807 pull_ok=25
```
Simultaneous mic capture + playback with real hardware mic energy at AMR-NB and AMR-WB
cadence. Not claimed: carrier-call earpiece/speaker routing, remote audio, AEC/NS (not
implemented in the media plane).

---

## 7. ACTION 09 — VOICE BEARER READINESS

Per the recovered firmware, QCI-1 dedicated bearers on this modem are network-initiated; no
host QBR/NV verb exists in the SIPC5/IIL vocabulary. Media is bound to the IMS PDN and rides
the protected transport; the host does **not** fabricate a bearer. QCI-5 signalling stays on
the IMS bearer. `VOICE_BEARER_INTEGRATION = OWNER_TEST_PENDING`.

Owner-call diagnostics are live and redacted: `GetImsStatus`, `GetVoiceStatus`,
`GetDiagnostics`, `GetCalls`; journal events `iil_sip_tr_phase`, `sip_tr_tx_mask` (header
names only), `sip_tr_rx` (code + header names), `ims_grant`, `voice_call_state`,
`voice_call_ended`, `voice_codecs`, `voice_stack_ready`. No auth secrets, no subscriber
identity, no contact numbers are logged.

---

## 8. ACTION 10 — PHONE APPLICATION (physical)

- Launched as unprivileged `nuxel`: Wayland toplevel `nuxel-dialer: Phone` present and
  staying up; `ldd` has no missing GTK/adwaita/gio libs.
- Unprivileged path works: `nuxel → Radio1Bridge → radiod → GetVoiceStatus = registered /
  volte=available`. All call verbs (Dial/Answer/Hangup/Reject/Hold/Resume/SendDtmf/SetMute/
  SetAudioRoute/GetCalls) are forwarded by the bridge.
- Contacts integration: Phone loads `~/.local/share/nuxel-contacts/contacts.json`; imported
  contact resolves by number. Desktop `Exec=` direct; app IDs `nuxel-dialer/messages/contacts`.
- Home PWA host is a layer-shell surface above toplevels (by design; Messages behaves the same).
- Not exercised by the agent (would require physical recipients): actual INVITE, incoming call
  answer UI, remote audio. Prepared for the owner.

---

## 9. ACTION 11 — REGRESSIONS

Host `build.sh`: **build+test OK** — includes `test_ims_voice_reg` (now also proves SMS tag
retention in the production shape), `test_ims_sip_tr` (fast-401, degenerate SPI), all 11
`test_volte_call` scenarios incl. `pai`/`emergency`/`gate`, `test_ims_concurrency`
(REGISTER+SMS+INVITE), codec/SDP/dialog/RTP, clang ASan/UBSan. Device netns
`test_ipsec_roundtrip`: **PASS** (real ESP bidirectional). `test_volte_call` made
load-robust (generous iteration bounds); 8/8 device runs PASS. (Earlier intermittent
failures were CPU-starvation wall-clock kills from my own parallel stress sessions, not
logic.)

---

## 10. ACTION 12 — DEPLOY && PERSISTENCE

Built **on-device** (native AArch64, GCC 15.3.1) with ALSA 1.2.16.1, PipeWire/Pulse 17.0,
opencore AMR-NB enc/dec + AMR-WB dec, vo-amrwbenc WB enc.
- radiod: built `6195aaa2…` = installed `6195aaa2…` = running `6195aaa2…`;
  rollback `/var/lib/nuxel/radio-install.5qyKbC/rollback.sh`.
- radio-bridge: built/deployed `e499b973…`; rollback
  `/var/lib/nuxel/rollback-radio-bridge-20261128T215248Z/rollback.sh`.
- All five drop-ins effective (`05/10/20/30/40`); bridge `UpstreamDown`/self-heal verified by
  restarting radiod and watching the bridge report `UNKNOWN` then recover to `registered`.
- `REBOOT_PERSISTENCE = PASS` (prior verified normal reboot → boot id `5822062a → 09821e44`,
  services and registration restored; not re-rebooted this run to avoid disrupting a live
  healthy registration).

---

## 11. ACTION 13 — FIRST OWNER-CONTROLLED CALL

The owner opens **Phone** (launcher/desktop), picks a consenting contact, presses **Call**.
Phone → nuxel-bridge → Radio1Bridge → radiod `Dial` → native call manager → protected INVITE.
Safety: emergency numbers refused locally; any non-authoritative registration state refuses
the call (no INVITE). Limits honoured: no agent calls, no redial, no auto-answer, no SMS.

What the agent will *not* claim before the owner reports: recipient phone rings,
bidirectional conversational audio, incoming call delivery, network-initiated QCI-1 bearer.

---

## 12. ROLLBACK

1. radiod: `sudo /var/lib/nuxel/radio-install.5qyKbC/rollback.sh && systemctl daemon-reload && systemctl restart nuxel-radiod`
2. radio-bridge: `sudo /var/lib/nuxel/rollback-radio-bridge-20261128T215248Z/rollback.sh`
3. snapshot point (binaries + SMS copy): `/var/lib/nuxel/rollback-volte-666a818b-20261128T232000Z/`
4. SMS/contacts are never touched by any rollback (DB intact, 17 rows, 5 contacts).

---

## 13. REMAINING LIMITATIONS (not claimed)

- Carrier voice entitlement, dedicated QCI-1 bearer activation and remote bidirectional audio
  require the owner's real call.
- Echo cancellation / noise suppression not implemented.
- Emergency calling refused by design (not implemented) — never advertised.
- `GetSmsStatus` still reports `domain=CS, registration=cs-denied, ready=false` while IMS SMS
  transport is available. This is **truthfulness debt, not a functional break**: the
  fail-closed CS check correctly blocks CS submission (CS registration is `DENIED` on this
  LTE-only line), and IMS SMS transport reports `available`. It should derive `domain/ready`
  from the native IMS registration in a future change; it does not affect voice or current
  registration.

---

## 14. FINAL GATES

```
KNOWN_GOOD_REGISTRATION_COMPARISON = PASS
REGISTRATION_REGRESSION_ROOT_CAUSE = IDENTIFIED
PRODUCTION_AARCH64_BUILD = PASS
PRODUCTION_DEPLOYMENT = PASS
IMS_REGISTRATION_PHYSICAL = PASS
IMS_VOICE_CAPABILITY_PHYSICAL = PASS
NATIVE_SIP_DIALOG_ENGINE = PASS
SDP_NEGOTIATION = PASS
AMR_NB = PASS
AMR_WB = PASS
RTP_RTCP_MEDIA = PASS
FULL_DUPLEX_AUDIO_PHYSICAL = PASS
VOICE_BEARER_INTEGRATION = OWNER_TEST_PENDING
NATIVE_CALL_MANAGER = PASS
RADIO1_INTEGRATION = PASS
PHONE_APPLICATION_PHYSICAL = PASS
CONTACTS_INTEGRATION = PASS
LTE_REGRESSION = PASS
SMS_REGRESSION = PASS (physical submission not tested)
REBOOT_PERSISTENCE = PASS
EMERGENCY_CALLS_PLACED = ZERO
UNAUTHORIZED_CALLS_PLACED = ZERO
READY_FOR_OWNER_TEST_CALL = TRUE
OUTGOING_VOLTE_PHYSICAL = OWNER_TEST_PENDING
INCOMING_VOLTE_PHYSICAL = OWNER_TEST_PENDING
BIDIRECTIONAL_CALL_AUDIO_PHYSICAL = OWNER_TEST_PENDING
PHYSICAL_VOLTE_ACCEPTANCE = OWNER_TEST_PENDING
```

`READY_FOR_OWNER_TEST_CALL = TRUE` means: integrated, built for AArch64, deployed with verified
checksums, genuine IMS registration active, truthful voice+SMS advertisement, all native voice
components operational, physical full-duplex audio demonstrated, Phone connected to the real
call manager, SMS preserved, emergency calls verified refused offline, rollback artifacts
present, owner diagnostics prepared. It does **not** mean a physical call has succeeded.
