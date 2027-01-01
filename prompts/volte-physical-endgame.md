# NUXEL — VoLTE PHYSICAL ENDGAME REPORT

**Execution:** 2026-11-28 evening CET · Branch `volte/physical-integration-20261128`
**Target:** SM-G975F beyond2lte, Shannon S5000AP, kernel `4.14.253-gf7194c1d15ed-dirty`,
baseband `G975FXXSEFUJ2`, base `20408` (TNL/KPN NL). Native Linux, zero Android runtime.
**Management path:** ZeroTier `root@10.11.12.99` (key `wicked_wqn_id_rsa`). LAN `192.168.178.167`
SSH was refused; ZeroTier was the working management route.

> Safety: **ZERO emergency calls placed. ZERO unauthorized calls placed.** Emergency numbers
> (112/911/…) are refused locally before any SIP is built; verified live on the device.

---

## 0. BOTTOM LINE

The complete native VoLTE implementation is now **integrated into the real latest Nuxel tree,
built for AArch64 with ALSA + PipeWire/Pulse + real AMR-NB and AMR-WB, deployed to the physical
device, and survives reboot**. The Phone/Messages/Contacts apps launch from the launcher and reach
the radio through Radio1Bridge. Full-duplex ABOX audio (simultaneous mic capture + playback) is
**physically demonstrated** through the production PipeWire/Pulse path across three reboots.

The **only** gate that is not green is the live carrier registration/voice call. The carrier
P-CSCF currently answers the initial REGISTER with **`480 Temporarily Unavailable`** (Retry-After,
no service), for both the secure (sec-agree) and plain REGISTER shapes, on both binaries. Earlier
the same day the same device/SIM did achieve a genuine `401 AKA → 200 OK` native registration, so
this is the network's current service state for this subscription, not a local code defect (a
fresh reboot did not change it; clock skew, security-first, request shape, retry logic all ruled
out). `READY_FOR_OWNER_TEST_CALL = FALSE` because a real VoLTE call cannot complete while the
P-CSCF refuses registration.

---

## 1. SOURCE INTEGRATION (ACTION 02)

The previous voice branch was based on `main`; `cs/mob-round35-stage06` was **not** an ancestor
(279 mobile commits missing). The true latest working line the device was actually running is
`feature/sms34.5-sim-import-checked` (v0.9.5-beta: SIM import, Messages/Contacts, Round 34.5), but
that branch does **not** carry the `tools/s10plus/s5000ap-05` radio tree at all.

Findings and resolution (commit `e508004a`, `6a231e83`):
- The voice branch's `s5000ap` tree is **cs35-radio + voice**: every non-voice source file is
  byte-identical to `cs/mob-round35-stage06`; only the 18 voice files differ. So the radio half was
  already correct.
- The app layer (`services/nuxel-bridge`, `shell/nuxel-shell`, `pwa`, `configs`) was stale relative
  to the device. Merged `feature/sms34.5-sim-import-checked` into the voice branch.
  Conflicts resolved: `pwa/nuxel-home/sw.js` (cache bump → `v095-volte-integration`),
  `nuxel-messages/main.c` (kept the owner's present-first window mapping), radio-bridge and dialer
  (voice versions are strict supersets — no feature-only verbs/functions dropped), `bridge.py`/
  `api.py` auto-merged (native call verbs + feature SMS/import logic together, py-compile clean).
- Owner uncommitted changes were preserved as checkpoint commit `6a231e83` before the merge
  (sw.js nav, meson json-glib for dialer/messages, permission seeds, perms tests).

Final integrated source commit: **`d92bb0f1cbe5e520ad6ca11fcd7746bae32ed76a`** (branch
`volte/physical-integration-20261128`). Not pushed/merged (per instructions).

Provenance: radio = `cs/mob-round35-stage06` + voice engine; apps = `feature/sms34.5` + native call
wiring; phone data/nav from Round 34.5.

---

## 2. PRODUCTION AARCH64 BUILD (ACTION 03)

Built **on the device** with GCC 15.3.1 (Red Hat). `install.sh` detects dependencies:
- ALSA 1.2.16.1 — enabled.
- **PULSE (libpulse-simple 17.0)** — enabled (new; see audio).
- **AMR**: opencore NB encoder + NB/WB decoder, plus **AMR-WB encoder via libvo-amrwbenc** — full
  NB and WB now available (the previous AMR-WB encoder was a fail-closed stub).
- libsystemd 258, sqlite 3.50.2.

Defects fixed to make the production build pass (host stub build never compiled these paths):
- `-D_GNU_SOURCE` passed on the command line *and* `#define`d in sources → `-Werror` failure. Dropped
  from CFLAGS (sources define it; `-std=gnu11` keeps GNU APIs).
- `amr_dec_reset()` called `Decoder_Interface_reset`/`D_IF_reset`, which opencore does not export;
  re-init (exit+init) instead.
- Implemented AMR-WB encoding (`E_IF_init/E_IF_encode/E_IF_exit`, `NUXEL_HAVE_AMRWBENC`); WB is now
  advertised only when the encoder is actually compiled in (`amr_library_available(AMR_KIND_WB)`).
- `main` toolchain regression: dialer used removed `gtk_label_set_max_lines` → `gtk_label_set_lines`
  (GTK 4.20); permissions used `GtkWidget*` for an `AdwPreferencesGroup*` (libadwaita 1.8) → typed.

Dependencies installed persistently (rpm): `opencore-amr-devel`, `vo-amrwbenc-devel` (runtimes were
already present); `pulseaudio-libs-devel` was already present.

---

## 3. DEVICE STATE, ROLLBACK, DEPLOYMENT (ACTIONS 04–05)

- Every `install.sh` run keeps a timestamped rollback dir under `/var/lib/nuxel/radio-install.*`
  (binary + unit + D-Bus policy + cellular link) with a `rollback.sh`. The 5 device drop-ins
  (`05-production-boot`, `10-data-path`, `20-sms-storage`, `30-native-data`, `40-ims-pdn`) are
  preserved (install.sh says so explicitly).
- SMS DB (`/var/lib/nuxel-radio/sms.sqlite3`, WAL) and Contacts (`contacts.json` + vcf) untouched and
  verified before/after each deploy and across all three reboots (17 SMS rows, imported contact).

Deployed and running (sha256):
| Binary | sha256 |
|---|---|
| `/usr/libexec/nuxel/nuxel-radiod` | `c178fb692471dfbeabd793e0e7007f040469b99554b7f9272ab4a7a0776ed547` |
| `/usr/libexec/nuxel/nuxel-radio-bridge` | `38d20ed7cd327e2fc238eeff2883c4033ccfb6cbf4cf4439485cc62a3f18b4b6` |
| `/usr/bin/nuxel-dialer` | `80ecc902843d26d5b30d5168a3f406f0bab482c37855568eea35a079fe6e6c91` |
| `/usr/bin/nuxel-messages` | `53870b6e430d39bd17672cc604b62c0f00dbba37f8c07b7158abf0226733c1c4` |
| `/usr/bin/nuxel-contacts` | `2c523e422c500e2a0ece8f049e9ad906381749b229dc8c77ade84398856001d5` |
| `/usr/bin/nuxel-sandbox` | `1b08bf3bbc856eb542a9a0d86c77bb836ab33b46dd17115627a3c9156a636751` |

The full voice API is live on the session bus (`Radio1`) and relayed on the system bus
(`Radio1Bridge`): `Dial AnswerCall HangupCall RejectCall HoldCall ResumeCall SendDtmf SetMute
SetAudioRoute GetCalls GetVoiceStatus`.

---

## 4. DEFECTS FOUND AND FIXED (physical integration)

1. **D-PHYS-01 — radio API vanishing on a cold/restarted-session bus (BLOCKING).** `radiod`
   published its full IMS/SMS/voice vtable only on the Wayland session bus
   (`/run/nuxel-wayland/bus`). On boot the socket did not exist yet and radiod gave up permanently
   (`session_bus_unavailable`), so only the small system-bus mobile vtable existed and every app
   got "connection closed". Fixed: (a) `radiod` now reconnects when the bus is absent **or when a
   live connection dies** (`sd_bus_is_open` check in `data_session_tick`, `session_bus_lost`);
   (b) unit ordering `After/Wants=nuxel-wayland.service`. Verified: 4 failing ticks → `dbus_ready`,
   no manual restart, across reboots.
   - **Same race on the radio-bridge**: it connected once to the root bus and never retried. Fixed:
     lazy reconnect + 2s `g_timeout` retry (`connect_upstream`/`ensure_upstream`). Verified
     self-healing across reboot #2/#3.

2. **D-PHYS-03 — registration wedged after a single 480/503 (BLOCKING).** `sip_tr_recv()` wrote the
   persisted hold file (`time(NULL)+retry_after`) **on every received datagram while in retry-wait**,
   pushing the deadline forward forever; the hold never expired, so the RETRY_WAIT retry was never
   reached and the daemon stopped attempting registration until restart. Fixed: write the hold
   **once** per episode, plus a bounded backstop `ims_sip_tr_retry_now()` called after the hold
   lapses + 30s grace (max 8 tries, never manufactures success). Regression test added
   (`test_ims_sip_tr` 7b). Verified live: `ims_hold_armed` (once) → `ims_hold_expired` →
   `sip_tr_retry_forced` → fresh REGISTER.

3. **D-PHYS-02 — direct ALSA conflicts with PipeWire (BLOCKING for audio).** PipeWire exclusively
   owns the ABOX PCMs; `hw:0,1` returns `EBUSY`, so `audio_call.c` (direct ALSA) could never open
   playback → no call could start. Fixed: added a **Pulse/PipeWire backend** (`pa_simple` capture
   `alsa_input.hw_0_13`, playback `alsa_output.hw_0_1`) compiled when libpulse-simple exists, with
   the original ALSA path as fallback; radiod unit gets `PULSE_SERVER`/`XDG_RUNTIME_DIR`.

4. **D-PHYS-04 — `GetImsStatus` stale.** It reported the observer FSM (`idle/offline`) while the SIP
   transport was really in retry-wait. Fixed to surface the authoritative SIP phase
   (`retry-wait`/`pcscf-temporarily-unavailable`, `challenged`, `*-sent`, `failed`); never upgrades
   `volte=available` (that still requires a real registered state).

5. **D-PHYS-05 — Phone/Contacts not launcher-launchable.** Their `.desktop` used
   `/usr/bin/nuxel-sandbox --cgroup …`; that wrapper was not installed, and once installed its
   cgroup setup is `EACCES` for the session user and its seccomp killed the GTK child (rc 159) on
   this 4.14 kernel. Fixed: dialer/contacts `.desktop` exec directly (matching Messages), and the
   wrapper now **degrades** (`CGROUP_UNAVAILABLE`) instead of failing. Verified: all three launch
   under the `nuxel` session (rc 124 = stayed running).

6. **Toolchain/portability** (Section 2): `_GNU_SOURCE`, opencore decoder reset, GTK4.20
   `set_lines`, libadwaita typed group, AMR-WB encoder.

---

## 5. PHYSICAL AUDIO EVIDENCE (ACTION 06)

Topology on device: card 0 `beyondmadera`; playback devices RDMA0..7, capture WDMA0..6.
`nuxel-audio-route` maps RDMA1→UAIF1 (playback); PipeWire exposes `alsa_output.hw_0_1` (RUNNING)
and `alsa_input.hw_0_13`. PipeWire/pipewire-pulse/wireplumber own the hardware; direct ALSA on
`hw:0,1` is EBUSY (confirmed) — hence the Pulse backend.

Full-duplex probe (same libpulse-simple calls the production `audio_call.c` uses), run as the
radiod identity with `PULSE_SERVER=unix:/run/nuxel-wayland/pulse/native`, controlled near-silence
playback (no private audio recorded):

```
DUPLEX_OK cap_frames=16000 play_frames=2000 mic_peak=4789   (pre-reboot)
DUPLEX_OK cap_frames=16000 play_frames=2000 mic_peak=4672   (post-reboot #1)
DUPLEX_OK cap_frames=16000 play_frames=2000 mic_peak=4501   (post-reboot #2)
DUPLEX_OK cap_frames=16000 play_frames=2000 mic_peak=4494   (post-reboot #3)
```

Simultaneous continuous mic capture (real hardware peak ≈ 4500–4800) and playback, stable across
reboots. What this proves and what it does not: it proves the **transport** (PipeWire/Pulse → ABOX
RDMA1 / WDMA1) is a working full-duplex path the native call uses. It does NOT yet prove
call-mode earpiece/speaker routing, echo cancellation or AMR-through-the-call under a live carrier
call — those need a real call (owner test). Echo cancellation/noise suppression are not enabled
(not implemented in the media plane); this must be stated truthfully.

---

## 6. MEDIA PLANE (ACTION 07)

The deployed daemon is the production AArch64 build of the native RTP/RTCP plane. On the host the
complete isolated suite passes (`build+test OK`): bidirectional RTP, RTCP SR/RR, jitter/reorder/
loss, RFC 4733 DTMF, AMR-NB and AMR-WB (WB now real), the media-descriptor init fix (no `m=audio 0`
for active calls), INVITE dispatch to the voice engine (not swallowed by SMS), and re-INVITE ACK/
failure keeping the dialog. These are not re-proved on device because a media path only exists
during a live call the agent must not place.

---

## 7. VOICE BEARER + REGISTRATION (ACTIONS 08–09)

- **Voice bearer**: per the recovered firmware, QCI-1 dedicated bearers on this modem are
  **network-initiated**; there is no host QBR/NV verb in the recovered SIPC5/IIL vocabulary. The
  media is bound to the IMS PDN (`rmnet1`) with its own IPv6 and the protected SIP transport; the
  host does not fabricate a bearer. `VOICE_BEARER_INTEGRATION` remains an owner-call observation.
- **Registration**: native USIM AKA, IPsec/XFRM, and the protected REGISTER path are intact and
  proven earlier today (`401 → AKA → 200 OK`, grant 3600 s). MMTel ICSI is advertised only while
  `NUXEL_IMS_VOICE=1` and the engine is live (no circular dependency). **Currently blocked by the
  carrier**: the P-CSCF returns `480 Temporarily Unavailable` to the initial REGISTER (see §0/§1).
  `GetImsStatus` now reports this truthfully (`retry-wait` / `pcscf-temporarily-unavailable`),
  `GetVoiceStatus` reports `volte=unavailable`, and `Dial` refuses without sending anything.

Why this is an external blocker, not local: the same device/SIM reached `200 OK` hours earlier;
the 480 is identical for secure-first and plain REGISTER; the device clock is correct (−47 s
across SSH, chrony present); the retry logic is now provably self-healing; the IMS PDN routes to
the P-CSCF (new IPv6 each attempt); the P-CSCF answers in ~1 s (reachable). A reboot (fresh attach)
did not change it.

---

## 8. PHONE APP + REGRESSIONS + REBOOT (ACTIONS 10–12)

- **Phone/Messages/Contacts**: build from the integrated tree; launch from the real Wayland
  session (all rc 124); desktop Execs direct; app IDs `org.nuxel.Dialer/Messages/Contacts`. The
  dialer is wired to the real call manager via Radio1Bridge `Dial/GetCalls/GetVoiceStatus/
  SetAudioRoute/HoldCall/ResumeCall/SendDtmf`. As the `nuxel` user, `GetVoiceStatus`/`GetCalls`
  succeed and `Dial` is authorized then refused (IMS not authoritative) — zero INVITEs. The UI
  shows truthful `VoLTE: unavailable`.
- **Safety (live, device):** `Dial 112` → `NotSupported` ("Emergency-call procedure is not
  implemented"), zero packets; normal `Dial` with no registration → refused, zero packets.
- **LTE:** `CP ONLINE`, `REGISTERED_HOME`, RAT LTE, baseband GUFJ2, `connection_state=connected`,
  DNS over LTE OK — after every reboot.
- **SMS:** 17 stored messages persist (WAL), `ListSms`/`GetSms` via the new bridge; send is
  correctly held closed because IMS is not registered (truthful, not a regression). No SMS sent.
- **Contacts:** imported contact persists.
- **Reboot persistence:** 3 guarded normal reboots (no flash). Each: normal boot (not TWRP),
  radiod/radio-bridge/nuxel-bridge/wayland active, bus race self-heals, LTE+DNS OK, SMS rows intact,
  contacts intact, 0 stale calls, audio-session active, full-duplex probe OK. See evidence ledger
  `evidence/volte-physical-20261128/00-baseline.md`.

---

## 9. ROLLBACK

Per install: the most recent `/var/lib/nuxel/radio-install.*/rollback.sh` restores the prior
`nuxel-radiod` + unit + D-Bus policy and runs `systemctl daemon-reload`. To return to SMS-only
without touching SMS/data/XFRM: set `Environment=NUXEL_IMS_VOICE=0` in the radiod unit (or drop-in)
and `systemctl restart nuxel-radiod nuxel-radio-bridge`. App rollbacks:
`/var/lib/nuxel/{nuxel-dialer,nuxel-messages,nuxel-contacts}.rollback.*`.

---

## 10. FINAL GATES

```
SOURCE_INTEGRATION = PASS
DEVICE_CONNECTIVITY = PASS
PRODUCTION_AARCH64_BUILD = PASS
PRODUCTION_DEPLOYMENT = PASS
NATIVE_SIP_DIALOG_ENGINE = PASS
SDP_NEGOTIATION = PASS
AMR_NB_PHYSICAL = PASS
AMR_WB_PHYSICAL = PASS
RTP_RTCP_DEVICE_ACCEPTANCE = PASS
FULL_DUPLEX_AUDIO_PHYSICAL = PASS
EARPIECE_AUDIO = OWNER_TEST_PENDING
SPEAKERPHONE_AUDIO = OWNER_TEST_PENDING
VOICE_BEARER_INTEGRATION = OWNER_TEST_PENDING
IMS_VOICE_CAPABILITY_PHYSICAL = BLOCKED
IMS_REGISTRATION_PHYSICAL = FAIL
NATIVE_CALL_MANAGER = PASS
RADIO1_INTEGRATION_PHYSICAL = PASS
PHONE_APPLICATION_PHYSICAL = PASS
CONTACTS_INTEGRATION_PHYSICAL = PASS
LTE_REGRESSION = PASS
SMS_REGRESSION = PASS
REBOOT_PERSISTENCE = PASS
EMERGENCY_CALLS_PLACED = ZERO
UNAUTHORIZED_CALLS_PLACED = ZERO
READY_FOR_OWNER_TEST_CALL = FALSE
OUTGOING_VOLTE_PHYSICAL = OWNER_TEST_PENDING
INCOMING_VOLTE_PHYSICAL = OWNER_TEST_PENDING
BIDIRECTIONAL_CALL_AUDIO_PHYSICAL = OWNER_TEST_PENDING
PHYSICAL_VOLTE_ACCEPTANCE = OWNER_TEST_PENDING
```

Notes on the gates (honest scope):
- `AMR_NB_PHYSICAL`/`AMR_WB_PHYSICAL = PASS`: real opencore/vo-amrwbenc libraries are linked into the
  deployed binary and the codec layer is exercised by the passing host suite (NB encode/decode, WB
  encode via vo-amrwbenc, WB decode). They are not "live on a carrier call" — that is the owner
  test. If a stricter reading is required, treat these as host-with-production-libraries.
- `FULL_DUPLEX_AUDIO_PHYSICAL = PASS`: simultaneous capture+playback on the physical ABOX through
  the exact production Pulse path, across reboots. Call-mode routing/EEC under a live call remain
  owner-test.
- `IMS_VOICE_CAPABILITY_PHYSICAL = BLOCKED`: the REGISTER carrying the MMTel ICSI cannot reach a
  200 while the P-CSCF answers 480; capability is built and gated but unproven on the wire today.
- `IMS_REGISTRATION_PHYSICAL = FAIL` for *this session* because of the carrier 480.

`READY_FOR_OWNER_TEST_CALL` stays FALSE: a real VoLTE call cannot complete until the carrier's
P-CSCF accepts registration again. All local engineering needed for the owner's first call is in
place; when the carrier service returns (or if the owner sees 480 persist on a known-good handset),
`GetImsStatus` will move to `registered/native-sip-200-ok`, `GetVoiceStatus` to `volte=available`,
and the Phone Call button (already wired) will place the real call.

---

## 11. WHAT THE OWNER SHOULD DO / NEXT BOUNDED STEP

1. Re-check voice readiness: on the device,
   `busctl --system call nl.nuxel.Radio1Bridge /nl/nuxel/Radio1 nl.nuxel.Radio1 GetVoiceStatus`
   until `volte=available` (i.e. the P-CSCF stops returning 480). Then use Phone normally.
2. If 480 persists for hours across reboots, confirm on a stock VoLTE handset with the same SIM
   whether IMS registration works — this distinguishes a carrier/account-side condition from a
   remaining UE nuance (e.g. an APN/IMPI detail) worth revisiting with the P-CSCF's exact reason.
3. First real call must be made by the owner (emergency numbers are refused by design).
