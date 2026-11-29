# NUXEL — FIRST-CALL ACCEPTANCE LEDGER

Updated 2026-11-29 (run 3, after the authorized voicemail call). Full detail:
`volte-voicemail-endgame.md`. Build/runtime: `95c3fc06…` radiod, `51eae0e7…` Phone.

## What is proven on the physical device

| Item | Evidence |
|---|---|
| Registration after reboot | boot `2fc12e6b`; `401 → AKA → 200 → registered`, natural refresh `200` |
| Outgoing INVITE | protected port 5070→6000, `100 Trying` then `200 OK` with SDP |
| SDP negotiation | answer SDP parsed; AMR-NB/8000, ptime 20 |
| RTP TX | monotonic, ~1 pkt/20 ms while active (33→181) |
| RTP RX | monotonic, carrier AMR aggregation (128→691) |
| Decode → playback | `AudioPlaybackFrames 2844`, `AudioPlaybackWritten 2840`, 0 xruns |
| Capture | live mic stream, `AudioCaptureFrames` matches PACER frames |
| Mute | TX frozen 157→157 over 3 s, resumed to 181; RX continues |
| Teardown | BYE sent, `GetCalls 0`, counters zeroed, `calls=idle`, registration kept |
| Media routing | carrier-signalled media address routed over `rmnet1` (`ims_media_route rc=0`); WLAN untouched |
| Duration | honest monotonic `wall_duration_s` (27, 50) |
| Rebooting | persistence verified after `systemctl reboot` |

## What requires the owner

- Audible greeting / two-way voice (stream activity is measured; sound is not).
- Speaker vs earpiece audibility and live switching — the route method reports the
  confirmed mixer readback and the UI never claims a failed route, but the loudspeaker
  path did not confirm during the carrier call on this boot; this needs an in-room check.
- Real person-to-person call, incoming call, caller id, ringtone.

## Owner quick procedure

```text
1. Phone → father's contact → Call
2. He answers; check both directions
3. Speaker → louder?  Earpiece → back
4. Mute → he can't hear you → Unmute
5. End call → Recents shows it once
```

Diagnostics if a step fails:
`journalctl -u nuxel-radiod -n 400 | grep -E 'voice_|sip_|rtp_|audio_'` and
`busctl --system call nl.nuxel.Radio1Bridge /nl/nuxel/Radio1 nl.nuxel.Radio1 GetDiagnostics`.

## Safety ledger

Emergency calls ZERO · unauthorized destinations ZERO · automated calls: only `1200`
(owner-authorized voicemail) · SMS sent: none · flashing: none.
