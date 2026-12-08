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

### Verification (aarch64, live)
- GetModems -> /nuxel0 with VoiceCallManager + SimManager + NetworkRegistration.
- SimManager Present=true, PinRequired=none; NetReg Status=registered/Technology=LTE.
- Service stable (active, no crashes). GNOME Calls 1200 = PENDING owner test.

## Truthful gate status
- DTMF root cause / implementation / tests = PASS (carrier recognition PENDING owner live 1200).
- GNOME Calls native modem discovery = PASS (oFono modem visible); actual outbound call = PENDING owner.
- TWO_WAY_VOICE / MIC_UPLINK / full-duplex = PENDING owner acoustic confirmation.
- REBOOT_PERSISTENCE = PENDING (absolute no-reboot authorization).
