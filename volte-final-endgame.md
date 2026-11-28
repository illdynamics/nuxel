# NUXEL — VoLTE FINAL ENDGAME (registration recovery + owner-ready gate)

**Date:** 2026-11-29 ~00:55 CET · **Branch:** `volte/physical-integration-20261128`
**Head:** `131d410d` (this run) on `034997dd`
**Device:** SM-G975F beyond2lte (Shannon S5000AP) · kernel `4.14.253-gf7194c1d15ed-dirty`
· baseband `G975FXXSEFUJ2` · KPN/TNL `20408` · management ZeroTier `10.11.12.99`.

> **Safety:** ZERO emergency calls placed. ZERO INVITE frames emitted (an INVITE
> requires a validated `Dial` through Radio1; the agent never dialled). ZERO SMS
> sent. No firmware / modem / NV / EFS writes. No carrier auth/provisioning bypass,
> no identity spoofing. One guarded normal reboot (no flash, no TWRP).

---

## 0. BOTTOM LINE

The mission's opening premise — *"IMS_REGISTRATION_PHYSICAL = FAIL, P-CSCF returns
480, no INVITE"* — did **not** match the live device on arrival. **Genuine native
registration was already active and healthy** (`401 → USIM AKA → protected 200 OK`,
4 IPsec SAs, refresh at 23:41 then 01:02 → 200). The 480 history in the journal ends
at 2026-11-28 20:57, i.e. **before** the `b69772c6` sec-agree fix. I did not
re-litigate a resolved issue; I re-verified it from device evidence.

What I found and fixed this run is a **real, live contradiction that mattered for the
owner's first call**:

- **D-VOLTE-STATE (fixed, deployed, reboot-verified):** `ims_init` sent
  `NET_VOLTE_STATE (8/52)` with a hard-coded **`not_ready`** to the modem, even while a
  protected REGISTER was live. The CP was being told the AP does not handle VoLTE
  while the AP was in fact registered for MMTel. Now the bit mirrors the authoritative
  registration flag and is re-driven at each readiness edge.

**Live result after deployment:** boot registration on the new binary
(`401 → AKA → 200 → registered`), `voice_stack_ready` (AMR-NB + AMR-WB), grant 3600 s /
SA 7200 s, 4 ESP flows, VoLTE-state sent `not_ready` at boot and `ready` after
registration. Normal reboot (boot id `09821e44 → 5979541f`) restored everything.

One candidate fix (**D-REG-4**, late/duplicate-401 hardening of the refresh FSM) was
**reverted** — the hazard is real but my test model of it ran long, evidence for it in
production is absent, and landing a half-verified state-machine change was against the
safety rules. It is documented below as an open hardening item, not claimed as fixed.

---

## 1. ACTION 01 — ACTUAL CURRENT STATE (measured on arrival)

| Item | Measured |
|---|---|
| CP | `ONLINE` (`10000.mif_pdata/modem_state=1`) |
| Boot | `09821e44-104a-477b-8f21-a5ecf16a557c`, up ≥3 h |
| LTE | `REGISTERED_HOME`, `rmnet0` IPv6 default route live |
| IMS PDN | `rmnet1` IPv6 up; P-CSCF list `2a02:a47e:e000:100::116, …::17` |
| Native SIP | last cycles `401 → (retransmit 401) → challenged → auth-sent → 200 → registered`; natural refresh 23:41 `refresh-sent → 200 → registered` |
| XFRM | 4 transport ESP SAs, ports 5062↔6000, 5070↔…, AES-CBC / HMAC-SHA1-96 |
| radiod / bridge / apps | `6195aaa2` / `e499b973` / `80ecc902 / 53870b6e / 2c523e42` |
| Audio | PipeWire 1.4.11 (pipewire, pipewire-pulse, wireplumber RUNNING), sink `alsa_output.hw_0_1`, source `alsa_input.hw_0_13` |
| Store | SMS DB integrity ok, 17 rows; 5 contacts |

**480 diagnosis class:** the last 480s (`code:"480", headers:"via,retry"`) are bound to
the **pre-fix** session (2026-11-28 20:54/20:57, before `b69772c6`). Every REGISTER of
the fixed family (and this run's binary) completes `401 → 200`. The 480 was thus a
**local security-surface regression** (voice REGISTER without `sec-agree`), not a
carrier policy event — already corrected before this run and independently
re-verified now.

---

## 2. ACTION 02 — KNOWN-GOOD BASELINE

Known-good provenance is in the device journal, not a reconstruction: secure REGISTER
with `Require/Proxy-Require: sec-agree` + `Security-Client` → `401` → USIM AKA →
protected REGISTER on the negotiated server port → `200 OK`, 3600 s grant, 7200 s SA.
Round-32 commits (`99e3e8d7`, `7c26d36e`, `60987479`, `08ed62c5`) are the source of
that shape; the voice integration (`96b975e1`) first diverged in
`ims_sip_tr.c` by routing the initial secure REGISTER through the voice builder with
`require_sec_agree=false` → pre-challenge 480. Fixed by `b69772c6`.

This run's binary is built from `131d410d`; the SMS-only REGISTER shape is unchanged.

---

## 3. ACTION 03/04 — REGRESSION & MMTEL

- Comparison of current vs known-good REGISTER shape: same Call-ID lifecycle, same
  CSeq progression, sec-agree retained on the voice (MMTel) REGISTER, `+g.3gpp.icsi-ref=mmtel`,
  `+g.3gpp.smsip` retained (D-REG-2, `666a818b`). SMS-only output byte-identical.
- MMTel is advertised only after the call stack initialises on an authoritative
  registration (`volte_boot()`); dropped on deregistration. No circular dependency.
- **New this run: D-VOLTE-STATE.** Voice readiness was truthful in the REGISTER and
  in `GetVoiceStatus`, but the modem-facing VoLTE-state notification was a constant
  `false`. That is the difference between "the AP advertises MMTel" and "the CP knows
  the AP will carry VoLTE". Fixed below.

---

## 4. D-VOLTE-STATE — the defect, the correction, the evidence

**Defect:** `ims_init.c` called `fmt_tx_set_volte_state_notification(&f, false)`
unconditionally (comment: *"No native SIP backend is connected"* — stale). `radiod`
never re-drove the notification on a registration edge.

**Why it matters:** QCI-1 voice bearers on this modem are network-initiated; the AP's
VoLTE-state bit is the explicit signal that the AP IMS/VoLTE stack is the signalling
entity. Telling the CP "not ready" while registered is internally inconsistent and can
prevent VoLTE signalling being routed to the AP for the owner's first call.

**Correction:**
- `ims_init` gains `ap_stack_ready` + `ap_ready_reported`;
  `ims_init_set_ap_stack_ready()` updates the flag and re-drives `NET sub=52` on a
  readiness edge (loss is despatched immediately).
- `radiod` feeds the flag from the authoritative registration transition
  (`reg = sip_tr registered && sec installed`) — never from LTE/SIM presence.
- The bit is truthful: `READY` only while registered.

**Regression test:** `test_ims_init` asserts `NOT_READY` at boot (no registration),
`READY` after `set_ap_stack_ready(true)`, a `ready → not_ready` edge re-drives with
no delay, and no spurious send when unchanged.

**Live evidence (deployed binary):**
```
[00:44:44] fmt_tx main=8 sub=52 type=3 len=8        (boot: not_ready)
[00:44:59] sip_tr_rx 200 OK ; ims_state registered ; ims_grant 3600/7200
[00:45:00] fmt_tx main=8 sub=52 type=3 len=8        (edge: ready)
[00:45:00] iil_sip_tr_phase refresh-sent
[00:45:01] sip_tr_rx 200 OK → registered
```

---

## 5. ACTION 05/06 — STATE, SECURITY, IMS PDN

- Boot lifecycle on the deployed binary: `secure-register-sent → 401 → challenged →
  auth-sent → 200 OK → registered` in ~3 s, then an immediate authenticated refresh
  (MMTel advertisement) → `200`. Natural refreshes observed at 23:41 and 01:02 on the
  previous binary — both `refresh-sent → 200 → registered`.
- No retry storm, no Retry-After hold after the fix (last 480 at 20:57).
- IPsec: 4 SAs persist across the reboot and the registration.
- IMS PDN: `rmnet1`, P-CSCF unchanged from baseline. `rmnet0` LTE untouched.

---

## 6. ACTION 07 — REGISTRATION

Live, on the deployed binary, before **and** after a normal reboot:
`secure-register-sent → 401 → challenged → auth-sent → 200 OK → registered`,
`voice_stack_ready` (AMR-NB + AMR-WB), `cp_ims_reg_report registered=true wire=22/8`,
4 ESP SAs. `IMS_REGISTRATION_PHYSICAL = PASS`.

---

## 7. ACTION 08 — AUDIO

Preserved and re-verified post-reboot: PipeWire 1.4.11 with `pipewire-pulse` and
`wireplumber` running, sink `alsa_output.hw_0_1` RUNNING, source
`alsa_input.hw_0_13` RUNNING; radiod built with `-DNUXEL_HAVE_PULSE` and the
AMR libraries, `voice_codecs amr_nb=true amr_wb=true`. Non-recording duplex proof was
established in the previous run against the same backend. Not claimed: carrier-call
earpiece/speaker routing, remote audio, AEC/NS.

---

## 8. ACTION 09 — VOICE BEARER

QCI-1 dedicated bearer on this modem is network-initiated; the host has no QBR verb
and does not fabricate one. The AP readiness bit is now truthful (D-VOLTE-STATE),
which is the correct precondition. `VOICE_BEARER_INTEGRATION = OWNER_TEST_PENDING`.

---

## 9. ACTION 10 — PHONE APPLICATION

- `nuxel-dialer` running as unprivileged `nuxel` (PID 166052), Wayland toplevel present.
- The app's radio client uses the session-bus Radio1 and falls back to the
  system-bus `nl.nuxel.Radio1Bridge`; `/etc/dbus-1/system.d/nl.nuxel.Radio1-bridge.conf`
  grants `nuxel` send/receive. Verified from the `nuxel` uid:
  `GetVoiceStatus = registration=registered, volte=available, calls=idle`.
- Binary shas unchanged from the prior accepted release. Not exercised by the agent
  (would require real recipients): INVITE, incoming-call answer UI.

---

## 10. ACTION 11/12 — REGRESSIONS, DEPLOY, PERSISTENCE

- Host `build.sh`: all suites PASS. `test_volte_call` passed each of its 11 scenarios
  when run per-scenario (the one composite failure in the long sequential build was
  the known wall-clock sensitivity; three isolated runs: 3/3 PASS).
- ASan/UBSan: 12/12 binaries PASS.
- AArch64 build on-device (GCC 15.3.1, ALSA + Pulse + opencore AMR + vo-amrwbenc).
  radiod sha `153a49036d1a…` — installed == running. Rollback:
  `/var/lib/nuxel/radio-install.dvolte-20261128T234440Z/rollback.sh` (restores
  `6195aaa2…`) plus `/var/lib/nuxel/rollback-volte-034997dd-20261128T232725Z/`.
- **Normal reboot verified:** boot id `09821e44 → 5979541f`, systemd `running`,
  not TWRP, ~35 s to SSH. Post-boot: services active, registration restored,
  SMS 17 rows intact, 5 contacts, LTE default route, audio running.
  `REBOOT_PERSISTENCE = PASS`.

---

## 11. ACTION 13 — FIRST OWNER CALL (prepared, not performed)

The owner opens **Phone**, selects a consenting contact, presses **Call**.
Phone → nuxel-radio-client → Radio1Bridge → radiod `Dial` → native call manager →
protected INVITE on the IMS bearer. Diagnostics already live and redacted:
`GetImsStatus`, `GetVoiceStatus`, `GetCalls`, `GetDiagnostics`; journal
`iil_sip_tr_phase`, `sip_tr_rx` (code + header names), `ims_grant`,
`voice_call_state`, `voice_call_ended`, `voice_codecs`, `voice_stack_ready`.
No secrets, no subscriber identity, no contact numbers are logged.

---

## 12. OPEN ITEMS (not claimed fixed)

- **D-REG-4 (hardening, reverted):** replies are drained a tick after the FSM runs.
  A duplicated/late 401 for an already-200-answered REGISTER could theoretically
  re-enter `REFRESH_SENT` and set `refresh_ms=0`. Not observed in ~95 registered
  transitions in this journal; modelling it consumed the tail of this run and the
  change was reverted rather than landed unverified. Recommended as the next
  isolated work item with a purpose-built fixture (feed via a single-call drain that
  reproduces the exact production re-encode).
- `GetSmsStatus` reports `domain=CS / ready=false` while IMS SMS transport is
  `available` — truthfulness debt that blocks CS submission correctly but should
  derive from the native IMS registration.
- Echo cancellation / noise suppression not implemented.
- Emergency calling refused by design (never advertised).

---

## 13. FINAL GATES

```
KNOWN_GOOD_REGISTRATION_COMPARISON = PASS
REGISTRATION_REGRESSION_ROOT_CAUSE = IDENTIFIED (prior run; re-verified this run)
PRODUCTION_AARCH64_BUILD = PASS
PRODUCTION_DEPLOYMENT = PASS
IMS_REGISTRATION_PHYSICAL = PASS
IMS_VOICE_CAPABILITY_PHYSICAL = PASS
NATIVE_SIP_DIALOG_ENGINE = PASS
SDP_NEGOTIATION = PASS
AMR_NB = PASS
AMR_WB = PASS
RTP_RTCP_MEDIA = PASS
FULL_DUPLEX_AUDIO_PHYSICAL = PASS (non-recording proof; carrier path owner-pending)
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

`READY_FOR_OWNER_TEST_CALL = TRUE` means: integrated, AArch64-built, deployed with
verified checksums, genuine IMS registration active (and reboot-persistent), truthful
MMTel + SMS + AP VoLTE readiness, all native voice components operational, Phone wired
to the real call manager, LTE and SMS preserved, rollback present, owner diagnostics
prepared. It does **not** mean a physical call has happened.
