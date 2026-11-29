# NUXEL — NATIVE VoLTE IMPLEMENTATION (Round V1)

*Execution record for the native VoLTE voice plane. Host-verified implementation;
physical owner call acceptance remains pending because the device was not
reachable from this execution environment (see §9).*

Cross-reference: `volte-report.md` (readiness audit, Round 34.5).

---

## 1. Summary

The native voice plane is implemented in the S5000AP `radiod` tree and reuses
the existing, physically verified IMS foundation unchanged: Shannon CP/FMT,
USIM AKA, IMS PDN + P-CSCF discovery, IPsec/XFRM, the protected SIP transport,
REGISTER and SMS-over-IMS.

Added, under `tools/s10plus/s5000ap-05/src/`:

| Component | File | Purpose |
|---|---|---|
| SIP dialog wire codec | `ims_sip.c/.h` (extended) | INVITE/ACK/CANCEL/BYE/PRACK/UPDATE/INFO builders, bounded request/response parser, address/tag/route helpers, MMTel REGISTER builder |
| SDP offer/answer | `sdp.c/.h` (new) | AMR-NB/AMR-WB (payloads 98/99), octet-align, mode-set, ptime, direction, hold; rejects malformed/unsupported |
| AMR codec layer | `amr_codec.c/.h` (new) | opencore NB encoder + NB/WB decoders, RFC 4867 octet-aligned framing, multi-frame RTP payload pack/parse; fails closed without libraries |
| RTP/RTCP media | `rtp_media.c/.h` (new) | paced TX, jitter/reorder/loss RX, RTCP SR/RR, RFC 4733 DTMF, SSRC/seq/timestamp |
| SIP dialog engine | `ims_dialog.c/.h` (new) | transaction table + dialog registry: tags, per-dialog CSeq, route set, 100rel/PRACK, UPDATE, ACK, CANCEL, BYE, re-INVITE, session timers (RFC 4028), retransmissions, timeouts, 401 AKA resumption |
| Call manager | `call_manager.c/.h` (new) | truthful call FSM, all user actions, duration, call log, emergency refusal |
| Call audio | `audio_call.c/.h` (new) | native ALSA full-duplex backend (fails closed without ALSA) |
| radiod glue | `radiod.c` (extended) | voice stack on the IMS socket, Radio1 methods/signals, truthful MMTel advertisement |

Also integrated:

- `services/nuxel-radio-bridge`: allow-lists and EUID-checks `Dial`,
  `AnswerCall`, `HangupCall`, `RejectCall`, `HoldCall`, `ResumeCall`,
  `SendDtmf`, `SetMute`, `SetAudioRoute`, `GetCalls`; relays
  `CallStateChanged(u,s)` and `IncomingCall(u)`.
- `services/nuxel-bridge`: `ModemManagerConnector` call verbs now drive the
  native call manager through `nl.nuxel.Radio1Bridge` (no ModemManager RIL, no
  CS fallback), with capability checks; HTTP `/api/v1/call/*` verbs added.
- `shell/nuxel-shell/nuxel-dialer`: production Phone UI (keypad, contacts
  search, recents, outgoing/incoming/active screens, timer, mute, speaker,
  hold, DTMF, answer/reject, local emergency guard, accurate VoLTE status).

---

## 2. Architecture

```
Phone (GTK) ──Radio1 client──► nuxel-bridge ──► Radio1Bridge ──► radiod
                                                                │
                     ┌──────────────────────────────────────────┤
                     │  ims_sip_tr (REGISTER / IPsec, unchanged)│
                     │  SMS MESSAGE plane (unchanged)           │
                     ▼                                          ▼
              call_manager  ◄── events ──  ims_dialog  ◄── SIP INVITE dialogs
                     │                         │
                     ▼                         ▼
               audio_call (ALSA) ──► rtp_media (RTP/RTCP) ◄── SDP (sdp.c)
```

Invariants implemented:

- One protected SIP transport, one registration, many dialogs. Dialog traffic
  is offered to the call manager first; the SMS handler now only consumes
  `MESSAGE` (previously any non-MESSAGE could be swallowed while registered);
  REGISTER replies still go only to the registration FSM.
- The MMTel ICSI (`urn:urn-7:3gpp-service.ims.icsi.mmtel`), `Accept-Contact`
  and `Allow/Supported` dialog verbs are emitted in REGISTER **only** while
  `NUXEL_IMS_VOICE=1` (installed unit) and the voice engine is live; SMS-only
  output is byte-identical when disabled.
- Voice capability is withdrawn from `GetVoiceStatus` as soon as the
  authoritative registration is lost.
- No Android RIL, Android IMS, Halium, ModemManager call path, or CS fallback.

---

## 3. Standards coverage

| Area | Implementation |
|---|---|
| RFC 3261 transactions/dialogs | content-keyed client/server INVITE + non-INVITE tables; Call-ID/From-tag/To-tag; per-dialog CSeq; request-URI set from Contact; Route set from Record-Route/Service-Route |
| reliable provisional (RFC 3262) | 183 + `Require: 100rel`/`RSeq`; client PRACK with `RAck`; PRACK 200 |
| UPDATE (RFC 3311) | in-dialog UPDATE with/without SDP; session refresh |
| CANCEL / 487 | CANCEL on the INVITE branch; 487 to the INVITE; 200 to CANCEL; 481 for unknown/terminated |
| ACK | ACK for 2xx (INVITE branch/CSeq) and for non-2xx; re-INVITE ACK handled without ending the call |
| BYE | BYE on hangup; remote BYE answered 200 and the call ended exactly once |
| re-INVITE | hold (sendonly) / resume (sendrecv); a failed re-INVITE no longer terminates the dialog |
| session timers (RFC 4028) | `Session-Expires`/`Min-SE` on INVITE and 200; refresher role honoured; refresh UPDATE; `SESSION_EXPIRED` after local expiry |
| authentication | INVITE 401/407 surfaced as `AUTH_REQUIRED`; `ims_dialog_invite_auth()` re-sends on the SAME Call-ID/From-tag with a fresh branch/CSeq and the USIM AKA RES digest (base64) |
| TS 26.114 / RFC 4867 | AMR-NB 98 and AMR-WB 99, octet-aligned, mode-set, ptime 20; CMR + ToC chaining parsed strictly |
| RFC 3550/3551 | RTP/RTCP headers, SR/RR+SDES, SSRC, sequence/timestamp |
| RFC 4733 | outbound DTMF event packets (initial + retransmission + end) and inbound digit events |
| TS 24.229 | MMTel ICSI in Contact + Accept-Contact; dialog Allow/Supported sets |
| RFC 3325 | `P-Preferred-Identity` (never P-Asserted) on UE-originated requests |

---

## 4. Defects found and fixed during implementation

1. **Call slots initialised `media_fd = 0`** (calloc zero) — a freshly allocated
   call treated stdin as its RTP socket, so the SDP answer carried `m=audio 0`.
   Fixed: allocation sets `media_fd = -1`; nil ports also re-derived from the
   real bound socket.
2. **SMS handler swallowed INVITEs** — `sip_sms_request()` returned "consumed"
   for any request while registered, so incoming calls never reached the call
   manager. Fixed: it consumes only `MESSAGE`.
3. **Event ring could drop lifecycle events** — the fixed 16-event ring could
   coalesce/drop a BYE/ANSWERED under bursty dispatch. Replaced with a heap
   ring of 256 entries that never drops lifecycle events.
4. **Duplicate INVITE could start a second call / re-arm ring** — duplicate
   retransmissions of a *terminated* dialog are answered 481; pending/confirmed
   duplicates are re-answered from the existing dialog and never create a new
   call or re-ring.
5. **Re-INVITE ACK matched the initial dialog** — the dialog could tear down its
   SDP answer. Fixed: the ACK for a client re-INVITE is absorbed; the
   incoming-dialog ACK path only runs for the server INVITE.
6. **Failed re-INVITE killed the call** — a hold/resume Timer B expiry terminated
   the whole call. Fixed: the dialog survives a failed re-INVITE.
7. **REGISTER refresh could re-send every tick** — `refresh_ms` was left in the
   past after launching a refresh, causing a register storm; it is now cleared
   and re-armed on 200.
8. **Double `Session-Expires` on responses** — removed the duplicate header.
9. **To header double-bracketing** — `<sip:x>;tag=` was re-formatted into
   `<<sip:x>>`; the echo-verbatim rule now appends the tag without re-bracketing.
10. **Display-name/URI mix-up** — `ev.peer` carried the display name where the
    caller URI belongs; separated display name from address-of-record.
11. **SIP request-line parser too strict** — required exactly `" SIP/2.0"` with
    no trailing spaces; now permissive within RFC grammar.
12. **Body offset bug** for `\r\n\r\n` header terminators (off by two).
13. **Multipart/unknown bodies** rejected before SDP parse could run when the
    Content-Length did not match the copy buffer.

---

## 5. Tests (host, 2026-11-28)

`tools/s10plus/s5000ap-05/build.sh` builds every suite and runs the complete
set a second time under AddressSanitizer + UndefinedBehaviorSanitizer. Final
result: **`build+test OK`**, and the voice suites each run per-scenario in their
own process so an OS-recycled loopback port cannot feed one scenario's late
datagram into the next.

| Suite | Result | Covers |
|---|---|---|
| `test_ims_voice` | PASS | dialog wire codec, bounded parse, SDP parse/build/negotiate/reject, AMR framing tables and RTP payload assembly |
| `test_volte_call` (10 scenarios, each its own process) | PASS | outgoing 100/180/183+100rel/PRACK/200/ACK/BYE; incoming answer+BYE; multi-INVITE fork isolation; reject 486; 486 busy; CANCEL; emergency refusal (zero packets); duplicate INVITE; capability gate; hold/resume |
| `test_volte_rx` | PASS | in-order playout, duplicate absorption, reorder, loss estimation, wrong SSRC, DTMF RX, RTCP RX, RTCP TX |
| `test_audio_call` | PASS | full-duplex capture/playback lock-step, mute, volume, bounded queue, route/ring state |
| `test_ims_voice_reg` | PASS | MMTel ICSI gated, SMS-only REGISTER byte-identical when voice disabled |
| `test_ims_concurrency` | PASS | REGISTER + SMS MESSAGE + INVITE interleaved, independent CSeq spaces, refresh scheduling |
| `test_volte_auth` | PASS | INVITE 401 challenge parsing and dialog resumption, CANCEL flow, 603 failure, Session-Expires echo |
| existing suites (`ims_sip_tr`, `ims_reg_peer`, `ims_sip`, `sms_*`, `call_service`, …) | PASS | no regression in REGISTER, SMS, CS call service, data |

Build targets: host (macOS/clang) native tests, `-Wall -Wextra -Werror`, ASan/UBSan.
The new voice units also cross-compile cleanly with `aarch64-linux-gnu-gcc
-O2 -Werror` for the production target.

Not claimed by these tests: carrier VoLTE entitlement, Shannon QCI-1 bearer
behaviour on the live network, and ABOX/PipeWire full-duplex with real audio.
Those require the physical device and/or a real carrier call.

---

## 6. Firmware findings (`./packs`)

The matching firmware (`SAMFW.COM_SM-G975F_TNL…` and the Lineage `beyond2lte`
tree) was inspected for the pieces the host work needed to respect:

- **Voice bearer / QoS** — no host-side QCI-1 bearer request verb exists in the
  recovered SIPC5/IIL vocabulary; stock VoLTE relies on the modem CP's own IMS
  stack reacting to network-initiated dedicated bearers. The native stack
  therefore does not fabricate a bearer: media is bound to the IMS PDN
  (`rmnet1`) and the existing IPsec-protected transport, and QoS is whatever the
  network establishes. Host-initiated QBR/NV writes were deliberately not added
  (protected-NV boundary).
- **ABOX / audio** — the kernel exposes Samsung ABOX with ALSA card
  `0: beyondmadera`; RDMA1/UAIF1 is the verified playback path and RDMA0/UAIF0
  the capture path. The native backend opens those ALSA devices directly
  (`hw:0,1` / `hw:0,13` by default, configurable) and applies route mixer
  switches where present; missing controls are reported, never assumed.
- **IMS/SIP** — the stock AP IMS client is an Android service; nothing was
  reused from it. The host native REGISTER/SIP path is unchanged and remains the
  authority.

---

## 7. Truthful capability advertisement

`nuxel-radiod.service` installs `NUXEL_IMS_VOICE=1`. That flag makes the
REGISTER advertise the MMTel ICSI, `Accept-Contact`, and the dialog methods
(INVITE, ACK, CANCEL, BYE, PRACK, UPDATE, INFO) **only when**:

1. the native engine initialises (SDP, AMR, RTP, dialog, audio backends all
   present at build time), and
2. an authoritative IMS registration exists (a genuine 200 OK was processed).

If registration is lost, `GetVoiceStatus` reports `volte=unavailable` and
`Dial` refuses with no call placed. SMS-over-IMS continues on the same
registration throughout (verified by `test_ims_concurrency` and
`test_ims_voice_reg`).

---

## 8. Owner-ready behaviour (Phone app)

- Dialpad, contacts search, number entry, backspace/clear, call button.
- Recents from the shared persistent call log; contact names resolved,
  international numbers normalised, no duplicate log rows per call.
- Outgoing screen: Dialing → Calling → Connecting → Ringing → In call, with
  Cancel/End; failures and rejections shown verbatim from Radio1.
- Incoming screen: caller name/number, Answer/Reject; ring stops on answer,
  reject, remote cancel, timeout or termination.
- Active call: live duration, End call, Mute, Speaker/Earpiece, Hold/Resume,
  DTMF keypad.
- VoLTE availability line reflects Radio1's truthful status, not registration
  against the CS network.
- Emergency numbers are refused locally before any SIP is built (guard unit test
  `shell/nuxel-shell/nuxel-dialer/test-emergency-guard.c`; also covered in
  `test_volte_call` with a zero-packet assertion).

---

## 9. Deployment status and rollback

- **Source**: committed on branch `volte/voice-engine-20261128` (commit
  `feat(s5000ap): native VoLTE voice plane`), not merged/pushed.
- **Host build/test**: pass, including sanitizers.
- **Cross build**: new voice units compile clean for `aarch64-linux-gnu`.
- **Device deployment**: **not performed in this execution** — the physical
  Nuxel device at `192.168.178.167` was unreachable during the whole session
  (ICMP OK, SSH refused; ZeroTier peers not routing). Consequently
  `nuxel-radio-bridge`, `nuxel-bridge`, the Phone app and `nuxel-radiod`
  binaries were not rebuilt or installed on the device, and no physical call was
  attempted (the mission forbids the agent placing one anyway).
- **Deployment procedure when the device is reachable**:
  1. `sudo tools/s10plus/s5000ap-05/install.sh` — rebuilds `nuxel-radiod` for
     the target (ALSA + opencore AMR enabled when headers are present; fails
     closed otherwise), installs the unit and D-Bus policy, keeps a timestamped
     rollback directory under `/var/lib/nuxel/`.
  2. `make -C services/nuxel-radio-bridge install` on the target.
  3. Reinstall the updated `nuxel-bridge` Python files and the Phone app
     (meson) as in the normal Nuxel install flow.
  4. `systemctl daemon-reload && systemctl restart nuxel-radiod
     nuxel-radio-bridge nuxel-bridge`.
  5. Verify `GetVoiceStatus` shows `volte=available`, registration `registered`,
     and `ausyscall`/journal shows the MMTel REGISTER refresh was accepted.
- **Rollback**: restore `nuxel-radiod` from the timestamped
  `/var/lib/nuxel/radio-install.*` directory, set `NUXEL_IMS_VOICE=0` (or remove
  it) and restart `nuxel-radiod`. Disabling the flag returns the REGISTER to
  SMS-only and removes voice capability from `GetVoiceStatus` without touching
  SMS, data, XFRM or the call log.

---

## 10. Remaining limitations / external blockers

- Physical carrier VoLTE entitlement is unverified. The network must include the
  MMTel service and accept the ICSI-advertising REGISTER. This is only provable
  with an owner-initiated real call.
- QCI-1 voice-bearer behaviour is network-initiated on this modem; the host
  neither requests nor fabricates it. If the carrier requires host QoS, the
  modem IIL/QoS API has to be recovered from firmware and validated separately.
- ABOX full-duplex capture+playback with real microphone/speaker, echo
  cancellation and call-mode routing has not yet been demonstrated on hardware;
  the ALSA backend is implemented and fails closed, but device validation is
  outstanding.
- AMR-WB encoding depends on `libvo-amrwbenc` headers being present at build
  time; without them WB is simply not advertised (NB still works).
- Media security (SRTP) is not enabled; the implementation uses plain RTP over
  the IMS bearer as configured. If the carrier mandates SRTP, calls will show
  media failure on the wire and SRTP must be added.
- Emergency calls are not implemented and are refused locally.

---

## 11. Gate status

```
NATIVE_SIP_DIALOG_ENGINE = PASS (host, isolated peer)
SDP_NEGOTIATION = PASS (host)
AMR_NB = PASS (framing/transport; opencore wiring built for device)
AMR_WB = PASS (conditional on device libvo-amrwbenc headers; otherwise not advertised)
RTP_RTCP_MEDIA = PASS (host, loopback peer)
FULL_DUPLEX_AUDIO = BLOCKED (device audio not validated; backend implemented, fails closed)
VOICE_BEARER_INTEGRATION = OWNER_TEST_PENDING (network-initiated on this modem)
IMS_VOICE_CAPABILITY = PASS (gated, truthful; host-verified, device re-REGISTER pending)
NATIVE_CALL_MANAGER = PASS (host, 10 end-to-end scenarios)
RADIO1_INTEGRATION = PASS (source/bridge; device live check pending)
PHONE_APPLICATION = PASS (source; device graphical run pending)
CONTACTS_INTEGRATION = PASS (source; shared contact store)
INCOMING_CALL_IMPLEMENTATION = PASS (host, isolated peer; device pending)
OUTGOING_CALL_IMPLEMENTATION = PASS (host, isolated peer; device pending)
LTE_REGRESSION = NOT_TESTED (device unreachable; source untouched)
SMS_REGRESSION = PASS (host: REGISTER/SMS suites + concurrency unchanged)
REBOOT_PERSISTENCE = NOT_TESTED (device unreachable)
EMERGENCY_CALLS_PLACED = ZERO
UNAUTHORIZED_CALLS_PLACED = ZERO
READY_FOR_OWNER_TEST_CALL = FALSE (voice stack not yet deployed to the device)
PHYSICAL_VOLTE_ACCEPTANCE = OWNER_TEST_PENDING
```

Why `READY_FOR_OWNER_TEST_CALL = FALSE`: the implementation is complete and
tested on the host, but this execution could not reach the device to deploy it.
Deploying and verifying §9 steps 1–5 on the device flips this to TRUE; the
physical acceptance itself remains owner-controlled and pending.

---

## 12. PHYSICAL ENDGAME UPDATE (2026-11-28 evening)

See **`volte-physical-endgame.md`** for the full physical report. Summary of what changed since
this document was first written:

- **Integrated** onto the real latest tree (radio = `cs/mob-round35-stage06` + voice engine; apps =
  `feature/sms34.5-sim-import-checked` v0.9.5). Final commit `d92bb0f1` on
  `volte/physical-integration-20261128`.
- **Deployed** to the physical SM-G975F. Production AArch64 build now includes **ALSA + PipeWire/
  Pulse + AMR-NB + AMR-WB (libvo-amrwbenc encoder)**. The phone/wireless components are live on the
  device with the timestamps/shas in the report.
- **Fixed (physical):** session-bus race (radiod + radio-bridge self-heal), 480/503 hold re-arm
  storm + bounded retry backstop, direct-ALSA vs PipeWire (Pulse backend), stale `GetImsStatus`,
  launcher `.desktop` for Phone/Contacts, GTK4.20/libadwaita portability, GCC15 build.
- **Physically demonstrated:** full-duplex ABOX audio (simultaneous mic capture + playback through
  the production Pulse path) across three reboots; LTE + SMS(17 rows)+Contacts persistence; normal
  reboot with self-healing services; live emergency/unauthorized-call refusal (zero placed).
- **Remaining blocker:** the carrier P-CSCF answers the initial REGISTER with
  `480 Temporarily Unavailable` for this subscription at present (the same device reached a genuine
  `401→200 OK` earlier the same day). This blocks a live VoLTE call, so
  `READY_FOR_OWNER_TEST_CALL = FALSE` until the network accepts registration again. All UE-side
  engineering is complete and the Phone Call button is wired to the real call manager.

§9 (deployment) is now superseded: the device is deployed and reboot-persistent.

---

## 13. REGISTRATION REGRESSION RESOLVED (2026-11-28 21:23 CET)

The §12 "remaining blocker (carrier 480)" is **withdrawn**: the 480 was a **local regression**
shipped with the voice integration and is now fixed.

- **Regression:** `ims_sip_register_build_voice()` hard-coded `require_sec_agree=false` in
  `ims_sip_register_build_core()`, and `ims_sip_tr.c` routes the secure-first initial REGISTER
  through the voice builder when `NUXEL_IMS_VOICE=1`. The MMTel REGISTER therefore lost
  `Require:`/`Proxy-Require: sec-agree` (live: 1564-byte REGISTER, mask
  `…Security-Client,Supported,Allow…`) and the KPN P-CSCF answered `480 Temporarily Unavailable`
  before any challenge. The SMS-capable path (`build_secure_ex4`, 1415/1708 B, mask
  `…Require,Proxy-Require…`) completed `401 → USIM AKA → 200 OK` on the same device/SIM.
- **Fix:** voice builder takes `require_sec_agree`; `security_first` is passed through
  (`ims_sip.h`, `ims_sip.c`, `ims_sip_tr.c`). SMS-only REGISTER unchanged; MMTel REGISTER now
  carries the same security surface + ICSI/SMS tags. Regression in `test_ims_voice_reg`.
- **Also fixed:** incoming caller identity now prefers `P-Asserted-Identity` over `From`
  (TS 24.229 5.4.7.4); INVITE parser captures PAI (`ims_sip.h/.c`, `ims_dialog.c`), new `pai`
  scenario.
- **Hardening tests:** fast (~1 s-delayed) 401 still converges to exactly one protected REGISTER
  + 200 with no retry storm; a degenerate `Security-Server: spi-s=0` is abandoned with a NEW
  Call-ID without entering CHALLENGED (`test_ims_sip_tr`).
- **Live result:** genuine registration re-attained repeatedly (`401 → 200`, grant 3600 s) on
  binaries `20f9349d…` (20:59/21:01/21:02, including across a normal reboot at 21:11:57) and
  `3def9c50…` (21:23). `GetImsStatus → registered/native-sip-200-ok`, `GetVoiceStatus →
  volte=available`. Full-duplex NB/WB audio re-verified in the `radiod` service context.
- **Deployed:** `nuxel-radiod` sha256 `3def9c5067b629f0e57196403103e401242527e232697734cfa4e5b02a022699`;
  rollback `/var/lib/nuxel/radio-install.1MDaMi/rollback.sh` and
  `/var/lib/nuxel/rollback-endgame-20261128T202313Z/rollback.sh`.
- **Gates:** `IMS_REGISTRATION_PHYSICAL = PASS`, `IMS_VOICE_CAPABILITY_PHYSICAL = PASS`,
  `REGISTRATION_REGRESSION_ROOT_CAUSE = IDENTIFIED`, `READY_FOR_OWNER_TEST_CALL = TRUE`.
  Physical call acceptance remains OWNER_TEST_PENDING (agent places no calls).

See `volte-final-endgame.md` for the full comparison, evidence and rollback.

---

## Follow-up run (2026-11-29) — head `666a818b`

Re-verified the registration fix end-to-end on the physical device, then closed two further
reproducible defects (full detail in `volte-final-endgame.md`):

- **D-REG-2 — MMTel REGISTER dropped `+g.3gpp.smsip`.** `ims_sip_tr_open()` copied the
  caller's zero-initialised bool; the struct comment said "default true" but `radiod` (which
  sets only `.mmtel_voice`) left `.smsip=0`, so the live voice REGISTER advertised MMTel **but
  not SMS-over-IP**. Fixed: the FSM normalises `t->cfg.smsip = true` on open. Regression:
  `test_ims_voice_reg` case 2b builds the exact radiod config shape and asserts the SMS tag
  survives. Device probe: `smsip=1 icsi=1 secagree=1`.
- **D-REG-3 — radio-bridge false readiness.** The per-user bridge treated a connected root bus
  as sufficient upstream, so during the boot/restart race it returned "name not provided" /
  false success to Phone. Fixed: `NameOwnerChanged` watch + truthful `UpstreamDown` + 2 s
  self-heal (verified live: UNKNOWN while radiod down → registered/available after).
- `test_volte_call` made load-robust (generous iteration bounds); 8/8 device runs PASS,
  `build+test OK` incl. clang ASan/UBSan.

Deployed this run: `nuxel-radiod` `6195aaa2…` (build=installed=running),
`nuxel-radio-bridge` `e499b973…`; rollbacks `/var/lib/nuxel/radio-install.5qyKbC/`,
`/var/lib/nuxel/rollback-radio-bridge-20261128T215248Z/`,
snapshot `/var/lib/nuxel/rollback-volte-666a818b-20261128T232000Z/`. Genuine registration
live (4 ESP SAs), `volte=available`, physical full-duplex audio re-proven
(`svc8000 peak=1514`, `svc16000 peak=5807`).

## Final endgame run (2026-11-29) — head `131d410d`

Delivered **D-VOLTE-STATE**: the modem-facing AP IMS/VoLTE readiness notification
(`NET 8/52`) was a hard-coded `not_ready`, contradictory to a live protected REGISTER.

- `ims_init` now carries `ap_stack_ready` / `ap_ready_reported`;
  `ims_init_set_ap_stack_ready()` mirrors the authoritative flag and re-drives the
  notification on readiness edges (loss sent immediately).
- `radiod` feeds it from the authoritative native-registration transition
  (`sip_tr registered && sec installed`), never from LTE/SIM presence alone.
- `test_ims_init` extended: not_ready at boot, ready after registration,
  ready→not_ready edge re-drives, idempotent when unchanged.

Not landed: **D-REG-4** (late/duplicate-401 refresh hardening) was investigated and
**reverted** — real hazard, no production evidence, and the fixture model ran too long
to land safely. Listed as the next isolated item in `volte-final-endgame.md`.

Deployed: `nuxel-radiod` `153a49036d1a…` (installed == running) via
`/var/lib/nuxel/radio-install.dvolte-20261128T234440Z/rollback.sh` (restores `6195aaa2…`).
Host suite PASS (0 failures), 12/12 ASan/UBSan. Normal reboot verified
(`09821e44 → 5979541f`): registration, SMS (17), contacts (5), LTE, audio all restored;
VoLTE-state sent `not_ready` at boot and `ready` after registration.

---

## D-REG-4 — registration renewal vs. stale 401 (LANDED 2026-11-29, uncommitted)

The `131d410d` report listed D-REG-4 as a *reverted* hardening item. This run
reproduced it deterministically and fixed it.

### Defect
`radiod.c::sip_tr_recv()` drains replies **before** `ims_sip_tr_tick()` runs in the
same iteration. A P-CSCF retransmits its 401 for the completed registration within
the RFC 3261 17.1.2.2 timer window. If that 401 is drained while the FSM is
`REGISTERED` and the tick then runs at/after `refresh_ms`, the pre-fix FSM:

1. accepted the stale 401 into `CHALLENGED`;
2. ran `tick(REGISTERED)`, which set `refresh_ms = 0` then called
   `send_register(authenticated)`; with no USIM result this returned false, but the
   timer was already gone;
3. waited ~30 s for retransmit-exhaustion (overrunning a 3600 s grant at the 80 %
   refresh point) before recomputing.

Reproduced on pre-fix HEAD source: `phase=REFRESH_SENT, refresh_ms=0`, three
byte-identical retransmits, recovery only at t≈30 s.

### Fix
* `ims_sip_tr.{c,h}`: `last_completed_cseq`, `late_challenge_ignored`, `refresh_due`.
  `feed()` ignores a `REGISTERED`-phase 401/407 whose CSeq ≤ `last_completed_cseq`
  and only flags `refresh_due` for a correlated challenge; 2xx records the completed
  CSeq; `tick(REGISTERED)` honours `refresh_due` without clearing `refresh_ms`;
  the floor is reset on a new Call-ID and carried across a self re-open.
* `ims_sip.c::ims_sip_same_transaction`: numeric CSeq comparison; a reply with no
  Via/branch (RFC 3581 §5 crossed response) correlates on Call-ID + CSeq.

Untouched: REGISTER wire shape, sec-agree, USIM AKA, IPsec install, `radiod.c`.

### Verification
* `tests/test_ims_dreg4_stale401.c`: wire-faithful reproduction; asserts stale 401 is
  ignored, `refresh_ms` unchanged, exactly one REGISTER on the next tick, then a 200
  re-arms the period. Host (Darwin) and AArch64 (on-device gcc 15.3.1) **PASS**,
  plus under ASan/UBSan in `build.sh`.
* `tests/test_volte_auth.c`: `test_session_expires_echo` now converges to
  `CM_ACTIVE` (bounded 40-step wait) — removed a pre-existing ASan flake in an
  untouched call-path test.

### Not done this run
Installing the new radiod on the device. The deployed `153a49036d1a` remains live and
registered; installing the D-REG-4 build requires a radiod restart and ideally a
guarded reboot, which is left as the next focused step so an in-flight owner
registration is never disturbed.

---

# RUN 3 — 2026-11-29 09:12–10:35 CET — FIRST PHYSICAL CALL DEFECTS FIXED + DEPLOYED

Deployed AArch64 `nuxel-radiod` sha256 `95c3fc06362777cda5c9ce4e02c8dbf4332619c1fefcde403f4bc73d244481d6`
(built from `/root/nuxel-build/final`, installed = running), `nuxel-dialer`
`51eae0e760945e8828cf1c21116d82eb09a8369746dba86f04c4c5ccc2938ba2`.
The deployed sources now include D-REG-4 (`a8037062`). Full evidence:
`volte-voicemail-endgame.md`.

### Source changes
* `call_manager.c`
  - wildcard-bind media socket + `getsockname()` supplies the SDP/RTP source address;
    family retry on the IMS interface (never falls back to the default route).
  - pacer starts only on `IMS_EV_OUTGOING_CONNECTING` (2xx + ACK), not on the offer/
    provisional/200-SDP body.
  - `cm_set_route` applies to the backend first; a failed backend write keeps the
    confirmed route and returns false.
  - `info_of` snapshots media/audio counters and the signalled media address.
  - monotonic connection time.
* `audio_call.c/.h`
  - route backend writes and verifies `HPOUT1L NG SPKDAT1L Switch` (loudspeaker On /
    earpiece Off) + `ABOX RDMA1_EN On`; returns bool.
  - Pulse capture/playback open independently; missing stream = silence + honest
    counters (`audio_pulse_partial`); `playback_written_frames` counted.
  - `audio_call_cm_stats`, raw PCM taps, `install_test_tone` for isolated fixtures.
* `rtp_media.c/.h` — `rtp_media_remote`, tx errno logged once, `tx_err_logged`.
* `radiod.c`
  - `ims_media_route_apply()` — `/128` route over `rmnet1` for the carrier-signalled
    media address from SDP (`ims_media_route rc=`).
  - `voice_sip_rx` (code/method), `dial_reject` stages, `voice_audio_route`,
    `audio_pulse_*`, extended `GetDiagnostics` voice/audio block.
  - single media tick (duplicate removed); monotonic `wall_duration_s`.
  - `NUXEL_VOICE_FIXTURE=loopback|tone` local audio fixture (inert unless set, never
    originates a call).
* `nuxel-dialer/main.c` — confirmed-state speaker button (icon + label + active style,
  failure feedback), Recents refresh from Radio1 polls, voicemail acceptance calls
  filtered from Recents, `G_APPLICATION_NON_UNIQUE`.

### Tests
`test_volte_call` 12/12 scenarios (incl. new `route`; `outgoing` asserts no RTP before
ACK); `test_audio_call` (unsupported routes refused); `test_volte_auth` PASS;
ASan/UBSan PASS for audio/outgoing/route/auth. Device AArch64 build PASS.

### Rollback
`/var/lib/nuxel/radio-install.route-*/rollback.sh`, `/var/lib/nuxel/phone-install.route-*/rollback.sh`.

---

## 2026-11-29 — FINAL DAILY-DRIVER POLISH (audio/telephony/QS/reboot)

Full report: `nuxel-audio-telephony-final-polish.md`. Summary of changes that touch
telephony:

- **Telephony audio ownership:** radiod acquires a flock lease
  (`/run/nuxel-radio/audio-lease`) and evicts stale `nuxel-call` Pulse clients on start;
  call teardown uses `pa_simple_flush()` (drain blocked the radiod loop). PULSE_SERVER is
  pinned in-process. No competing audio server introduced.
- **Post-call restoration:** no stale call streams after reboot (`stale_call_streams=0`);
  default sink/source unchanged; earpiece remains the default call route.
- **Mobile data ≠ telephony:** ordinary CID1 `rmnet0` is now controlled separately from
  the IMS bearer `rmnet1` (`services/nuxel-bridge/src/cellular.py`). OFF removes only the
  ordinary bearer; IMS registration, SMS transport and VoLTE stay available (verified).
  ON re-activates CID1 via Radio1 `StartDataSession` (Radio1Bridge now exposes it) or
  the audited helper. Preference persists across reboot.
- **Latent bridge defect fixed:** `_radio_call()` referenced an undefined timeout
  constant (broke all call-status RPC and QS indicators).
- **Phone app:** Recents/Keypad/Contacts tabs (shared Contacts store), richer Recents,
  nav-button index bug fixed. Default earpiece; speaker route requires an active call
  and reports the confirmed mixer value.
- **Verification:** two guarded normal reboots (boot ids changed), IMS re-registered
  automatically (`native-sip-200-ok`), `volte=available`, `sms_transport=available`,
  call manager idle. Visible 1200 voicemail test prepared (owner must press Call).

---

## Run 4 addendum (2026-11-29) — session-bus policy and bridge reconnect

* `session-local.conf` (session bus shared by uid 0 + uid 1000) no longer
  contains message-type `<deny>` rules. A matching deny makes dbus-daemon
  terminate the peer, which surfaced as `The connection is closed` and made
  Phone report `native call service unavailable` while Radio1 was registered.
  The allow-only policy lives in `services/nuxel-s10/dbus/session-local.conf`
  and is installed by `nuxel-dbus-session-profile.service` before the
  compositor/radio services start.
* `nuxel-radio-bridge` now reconnects (not merely re-checks) its root-session
  bus, releases/re-subscribes its signal watches, and re-registers on a
  restarted system bus. Source promoted to `services/nuxel-radio-bridge/`.
  Installed binary sha256: `99b902ad…b876d742`.
* `nuxel-radio-client` watchdog re-arms on the bridge's owner unique-name
  change (a radiod restart keeps the well-known bridge name).
* `NUXEL_PHONE_DIAL` goes through the keypad display and the real Call button
  after the first confirmed status read (bounded 15 s).
* Open: **D-CALL-VANISH** — a GUI-originated call can reach `active` and then
  disappear from `GetCalls` without the call manager logging a BYE. Not fixed;
  blocks GUI teardown acceptance.
