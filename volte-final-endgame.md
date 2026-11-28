# NUXEL — VoLTE FINAL ENDGAME (registration restored, owner-ready)

**Execution:** 2026-11-28 ~20:47–21:24 CET · branch `volte/physical-integration-20261128`
**Target:** SM-G975F beyond2lte, Shannon S5000AP, kernel `4.14.253-gf7194c1d15ed-dirty`,
baseband `G975FXXSEFUJ2`, base `20408` (TNL/KPN NL). Native Linux, zero Android runtime.
**Management:** ZeroTier `root@10.11.12.99` (LAN `192.168.178.167:22` refused).

> **Safety:** ZERO emergency-call attempts (live `Dial 112`/`Dial 911` → D-Bus `NotSupported`,
> 0 packets). ZERO agent-placed calls, zero INVITEs, zero SMS sent. The only wire traffic this
> session is the native registration stack.

---

## 0. BOTTOM LINE

The report on arrival ("carrier P-CSCF refuses registration with 480") was **wrong for this
window**. The 480 was **caused by a local regression introduced with the voice implementation**,
and it is fixed.

**Root cause.** The security-first initial REGISTER (`Require: sec-agree` + `Proxy-Require:
sec-agree` + `Security-Client`) was silently lost as soon as MMTel voice advertisement went live.
`ims_sip_register_build_voice()` called `ims_sip_register_build_core(..., require_sec_agree=false,
...)`, and `ims_sip_tr.c` routes the secure-first initial REGISTER through the **voice** builder
whenever `NUXEL_IMS_VOICE=1` (which the production unit sets). The pre-voice binary emitted a
1415/1708-byte REGISTER carrying `Require,Proxy-Require` and completed `401 → USIM AKA → 200 OK`;
the integrated voice binary emitted a 1564-byte REGISTER **without** sec-agree and the KPN P-CSCF
answered `480 Temporarily Unavailable` **before any challenge**. The evidence on the device shows
the same binary (post-reboot 20:03, pre-fix) *did* register when it ran the SMS-capable refresh
shape, and that the 16:55 cold-PDN initial REGISTER that carried sec-agree also registered —
so the discriminator is the missing sec-agree, not the carrier.

**Fix (commits b69772c6, 6f6546c4, cb0b1c62):** the voice builder now takes `require_sec_agree`
and `ims_sip_tr.c` passes `secure_first` through it. SMS-only REGISTER is byte-identical; the
MMTel REGISTER now carries the same security surface plus the truthful MMTel ICSI/SMS feature
tags. Regression tests prove it in isolation, and the live device now achieves genuine
registration repeatedly, including across reboot.

**Result:** `IMS_REGISTRATION_PHYSICAL = PASS`, `IMS_VOICE_CAPABILITY_PHYSICAL = PASS`,
`GetVoiceStatus → volte=available`, `READY_FOR_OWNER_TEST_CALL = TRUE`. The owner must still make
the first real call; carrier voice entitlement, a dedicated QCI-1 bearer and remote bidirectional
audio remain owner-test pending and are not claimed.

---

## 1. KNOWN-GOOD REGISTRATION BASELINE (Action 02)

Recovered from the device journal (not reconstructed):

| When (CET) | Lifecycle | Result |
|---|---|---|
| 16:55:21–24 | cold IMS PDN → `secure-register-sent` (sec-agree) → 401 → AKA → protected (port 5070→6000) | **200 OK**, grant 3600 s, SA 7200 s |
| 17:43:24 / 18:31:24 | protected refresh (`sport 5070`) | **200 OK** |
| 20:03:47 | post-reboot recovery, pre-fix binary | **200 OK** (SMS-capable refresh shape) |
| 20:40+ (current build) | initial REGISTER, **no sec-agree** (1564 B) | **480 Temporarily Unavailable** |

Provenance on device: rollback builds under `/var/lib/nuxel/radio-install.*` and
`rollback-r30-*`; current integrated source commit `d92bb0f1` (20:36 build
`c178fb69…`); previous integrated report `volte-physical-endgame.md`.

Comparison units (single variable at a time):
- A SMS-only, not security-first → no Require/Proxy-Require (byte-identical to pre-voice SMS path).
- B voice, not security-first → MMTel ICSI + Accept-Contact (no sec-agree).
- C SMS-only, security-first (`build_secure_ex4`) → Require/Proxy-Require present → 401/200.
- D voice, security-first → **regression**: Require/Proxy-Require were dropped. After fix D == C
  plus the MMTel capability headers.

## 2. DEFECTS IDENTIFIED AND CORRECTED

| ID | Layer | Defect | Correction |
|---|---|---|---|
| REG-1 | `ims_sip.c` / `ims_sip_tr.c` | MMTel voice REGISTER dropped `Require/Proxy-Require: sec-agree` (hard-coded `false` in the voice build path). P-CSCF answered 480 pre-challenge. | Shared `require_sec_agree` parameter; `security_first` passed to the voice builder. Regression test in `test_ims_voice_reg`. |
| CALL-1 | `ims_sip.c` / `ims_dialog.c` | Incoming caller identity taken from `From` (originator-controlled) instead of the network-asserted `P-Asserted-Identity` (TS 24.229 5.4.7.4). | Parser captures first PAI; incoming dialog prefers PAI URI + display name, falls back to From. New `pai` scenario proves a spoofed From cannot win. |
| TEST-1 | tests | No coverage for a ~1 s-delayed 401 on the secure-first REGISTER, nor for the live P-CSCF's intermittent `Security-Server: spi-s=0`. | `test_ims_sip_tr` now asserts one protected REGISTER + 200 with no retry storm, and that a degenerate SPI is abandoned with a NEW Call-ID. |

No speculation about subscriber identity, no carrier bypass, no modem/firmware changes.

## 3. LIVE CARRIER EVIDENCE (fixed binary, MMTel voice live)

```
21:23:05  sip_tr_tx_mask len=1897 fields="…,Security-Client,Require,Proxy-Require,Supported,Allow,…"
21:23:06  sip_tr_rx code=200 reason=OK            ← protected REGISTER accepted
21:23:06  voice_codecs amr_nb=true amr_wb=true ; voice_stack_ready
21:23:06  ims_grant granted_s=3600 sa_lifetime_s=7200 public_impu_present=true
21:23:07  sip_tr_tx_mask len=1955 fields="…,Require,Proxy-Require,P-Preferred-Identity,…" (MMTel refresh)
21:23:08  sip_tr_rx code=200 reason=OK
```
Repeated successfully at 20:59, 21:01, 21:02 (binary `20f9349d…`) and after reboot at
21:11:57–21:12:00; and with the PAI-fixed binary at 21:23 (`3def9c50…`). Over the executed
session a genuine `401 → USIM AKA → protected 200 OK` completed **7+ times**, with the
carrier-granted lifetime of 3600 s and SA lifetime 7200 s honoured unchanged.

SIP response codes observed this session: 401 (challenge) and 200 (OK) for every registration
that carried sec-agree; the **480** only ever followed a 1564-byte REGISTER from the integrated
voice binary that had dropped `Require/Proxy-Require`. On the fixed binary the only attempts were
the secure-first MMTel shape, and all were accepted (401 → 200).

## 4. PRODUCTION BUILD + DEPLOYMENT

- Source: integrated tree, AArch64 GCC 15.3.1, `install.sh` → ALSA 1.2.16.1,
  PipeWire/Pulse (libpulse-simple 17.0), opencore AMR-NB enc/dec + AMR-WB dec,
  vo-amrwbenc WB encoder (WB advertised only when compiled in).
- Deployed running binary: `/usr/libexec/nuxel/nuxel-radiod`
  sha256 `3def9c5067b629f0e57196403103e401242527e232697734cfa4e5b02a022699`
  (matches the staged build byte-for-byte).
- Install-time rollback: `/var/lib/nuxel/radio-install.1MDaMi/rollback.sh`.
- Explicit endgame rollback (binary + unit + drop-ins): `/var/lib/nuxel/rollback-endgame-20261128T202313Z/rollback.sh`.
- All five production drop-ins effective (`05-production-boot`, `10-data-path`, `20-sms-storage`,
  `30-native-data`, `40-ims-pdn`). `NUXEL_IMS_VOICE=1 NUXEL_IMS_PDN=1 PULSE_SERVER=…`.
- Unchanged deployed userspace: radio-bridge `38d20ed7…`, Phone `80ecc902…`, Messages
  `53870b6e…`, Contacts `2c523e42…` (from integrated commit d92bb0f1).

## 5. PHYSICAL AUDIO (current boot, post-reboot)

PipeWire + pipewire-pulse RUNNING; nodes `alsa_input.hw_0_13` / `alsa_output.hw_0_1`.
Full-duplex probe with **`audio_call.c`'s exact parameters** (libpulse-simple, s16le mono,
`pa_buffer_attr`, stream name "nuxel-call"), run in the `radiod` service context:

```
svc 8000:  DUPLEX_OK rate=8000  cap_frames=16000 play_frames=11200 mic_peak=512
svc 8000:  DUPLEX_OK rate=8000  cap_frames=16000 play_frames=11200 mic_peak=1077
svc 16000: DUPLEX_OK rate=16000 cap_frames=16000 play_frames=11200 mic_peak=709
```
Simultaneous continuous mic capture and playback at both AMR-NB and AMR-WB cadence, through the
production stream path, with real hardware mic peaks. `voice_codecs amr_nb=true amr_wb=true`
and `voice_stack_ready` after boot and after re-deploy.

**Not yet proven:** call-mode earpiece/speaker routing under a live carrier call, AMR through the
carrier call, echo cancellation and noise suppression (not implemented in the media plane).

## 6. VOICE BEARER READINESS

Per the recovered firmware, QCI-1 dedicated bearers on this modem are network-initiated; there is
no host QBR/NV verb in the recovered SIPC5/IIL vocabulary. Media is bound to the IMS PDN (`rmnet1`)
with the protected SIP transport. The host does not fabricate a bearer. Event handling for
network-initiated bearer activation/modification/release is left to the modem; the daemon keeps
QCI-5 signalling on the IMS bearer. `VOICE_BEARER_INTEGRATION = OWNER_TEST_PENDING`.

Owner-call diagnostics available (redacted, aggregate-only):
`GetImsStatus` (state/reason/phase), `GetVoiceStatus`, `GetDiagnostics` (counters),
journal events `sip_tr_tx_mask` (header names only), `sip_tr_rx` (status code + header names),
`voice_call_state`, `voice_call_ended`, `voice_codecs`, `voice_stack_ready`. No authentication
secrets, no subscriber identity, no contact numbers are logged.

## 7. PHONE APPLICATION

- Phone/Messages/Contacts `.desktop` Exec direct; app IDs `nuxel-dialer`, `nuxel-messages`,
  `nuxel-contacts`. All three registered as Wayland toplevels (`wlrctl toplevel list` shows
  `nuxel-dialer: Phone`, `nuxel-messages: Messages`).
- The unprivileged `nuxel` user reaches the live radio through Radio1Bridge:
  `GetVoiceStatus → registration=registered, volte=available`.
- Phone reads caller ID from the call manager (now PAI-preferred), resolves contacts by number,
  Call is refused locally for emergency numbers and for non-authoritative IMS state.
- The Home launcher's PWA host is a layer-shell surface above app toplevels; that is the
  established session design (Messages behaves identically), not an app defect.

## 8. REGRESSION / PERSISTENCE

- Host suite `build.sh`: compile + unit tests + clang ASan/UBSan (`-fno-sanitize-recover=all`) +
  fuzzer → **build+test OK**. Includes `test_ims_voice_reg` (sec-agree preserved),
  `test_ims_sip_tr` (fast-401 convergence, degenerate SPI), `test_ims_concurrency`
  (REGISTER + SMS + INVITE), `test_volte_call` all scenarios including new `pai`, `emergency`,
  `gate`.
- Guarded **normal reboot**: boot id `5822062a…` → `09821e44-104a-477b-8f21-a5ecf16a557c`, back in
  ~35 s, not TWRP, no flash. After reboot: all services active, CP ONLINE, SIM ready, LTE
  `REGISTERED_HOME`, IMS genuinely registered (`401 → AKA → 200`, grant 3600 s),
  `volte=available`, SMS DB `integrity ok` 17 rows, 1 contact intact.
- Live safety: `Dial 112`, `Dial 911` → `org.freedesktop.DBus.Error.NotSupported`; this boot has
  **0** INVITE/MESSAGE frames, **0** call-state events, **0** emergency events.

## 9. ROLLBACK

1. Endgame rollback (binary + unit):
   `sudo /var/lib/nuxel/rollback-endgame-20261128T202313Z/rollback.sh` then
   `systemctl daemon-reload && systemctl restart nuxel-radiod nuxel-radio-bridge`.
2. Per-install rollback: `/var/lib/nuxel/radio-install.1MDaMi/rollback.sh` (restores the prior
   radiod + unit + D-Bus policy).
3. SMS-only without reverting the binary: set `Environment=NUXEL_IMS_VOICE=0` in a radiod
   drop-in; the SMS-only REGISTER is byte-identical to the pre-voice baseline.
4. SMS DB + contacts are untouched by any rollback (no destructive DB operations performed).

## 10. REMAINING LIMITATIONS

- Carrier voice entitlement, dedicated QCI-1 bearer activation and remote bidirectional audio
  require the owner's real call; not claimed.
- Echo cancellation / noise suppression not implemented.
- Emergency calling is refused by design and not implemented.
- Natural refresh at 3600 s × 80% (~48 min) has not yet been observed live; immediate
  post-200 refresh was exercised each time. Registration lifetimes are never shortened.
- The history file `volte-physical-endgame.md` §0/§7 calling this an "external carrier blocker"
  is superseded by this document.

## 11. FINAL GATES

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

Scope notes: `AMR_NB/AMR_WB = PASS` = real opencore/vo-amrwbenc libraries linked into the deployed
binary, exercised by the passing host suite and by 8 k/16 k full-duplex audio on the device; not
"live on a carrier call". `RTP_RTCP_MEDIA = PASS` = host suite + device-accepted build; the media
path only exists during a live call. `SMS_REGRESSION = PASS` = existing SMS preserved and IMS
SMS transport reports `available`; no physical SMS was sent.
