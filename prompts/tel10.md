# 2026-11-30 (sixth pass) — crackle root cause fixed, even RTP port, inbound-RTP re-confirmed absent

Handset: `root@10.100.10.1:2022` (key `~/.ssh/nuxel-tri-link_ed25519`).

## The crackle root cause (FOUND and FIXED)

The running `nuxel-radiod` (built 16:51) had been built from a STALE source
snapshot in `/var/tmp/tel09-radio/` that had **reverted two tel08 audio fixes**:

1. **Media pacer back to 1 s** (`sd_event_source_set_time(g.tick_src, usec + 1000000ull)`
   instead of `+ 20000ull`). The 1 s tick made tx_tick/jb_play emit missed 20 ms
   slots in a burst of ~4 and drop the rest -> burst-starved / garbled / crackly.
2. **Playout buffer back to 100 ms** (`tlength = 48000u/10u`, `prebuf=-1`) instead
   of the jitter-tolerant 240 ms / 120 ms prebuf / 40 ms minreq.

The device's `audio_call.c` in the tel09 tree also had the OLD `RTP_ROUTE_SPEAKER`
default (loudspeaker) instead of the intended EARPIECE default.

Verified at the hardware level BEFORE the fix: RDMA1 (`hw:0,1`) showed
`state:RUNNING` with `hw_ptr:0` frozen and `avail_max:0`, and dmesg showed a tight
`abox_rdma_trigger[1](1)->(0)` start/stop loop every ~30 ms. This is the exact
"ABOX RDMA runtime-wedge" pattern from `nuxel-abox-keepawake.sh`'s comment.

## What I did

Built the correct merged source at `/root/nx-radio-final/` from `/root/nx-radio-build/src/`
(the complete tel08 tree: 240 ms + 20 ms pacer + earpiece + RTCP support), then
applied ONLY the tel09 dbus fix on top by hand (`sys_bus_live`, `dbus_take_name()`,
5 s system-bus re-attach loop, CallStateChanged/IncomingCall mirrored on the
system-bus vtable, and `dbus_take_name` for both bus name requests).

**Verified after install** (`/root/nx-radio-final/nuxel-radiod.new`, 379088 bytes):
- RDMA1 `hw_ptr` advances normally (800826 -> 825396 -> 849976, ~49 kHz), `avail ~30.7k`.
- No more prepare/trigger churn in dmesg.
- `nuxel-call` playback node latency 1920/48000 = 40 ms (240 ms buffer + 40 ms minreq).
- `dbus_ready` event fires; `nl.nuxel.Radio1` live on both session and system bus.

## Additional fix: even RTP port in `cm_dial`

While live-testing I captured RTP with tcpdump and found our offer-time media bind
still did a **wildcard bind** (port 0) in `cm_dial()`, yielding an ODD ephemeral
port (37065). RFC 3550 wants RTP on an EVEN port N with RTCP on N+1; the carrier
sends RTCP to N+1 and RTP to N, so an odd RTP port means the carrier's RTP lands
on the unbound even neighbour and only RTCP is received (`VoiceRtpRx=0`).

Fix in `call_manager.c` `cm_dial()`: when a media interface is configured
(`media_ifname="rmnet1"`), select an even port via the existing
`pick_media_port(..., true)` before binding. Result now logs
`media_bind_ok port:23360 rtcp_port:23361` (even, correct).

## Inbound RTP: confirmed still ABSENT (carrier-side)

Three live 1200 calls this pass. tcpdump on `rmnet1` is definitive:
- **Outbound (us -> carrier): hundreds of RTP** (73-byte AMR, 20 ms spacing). Uplink works.
- **Inbound (carrier -> us): only RTCP control** — 48/52/68/72-byte packets to our
  RTCP port, ~200 ms-1 s spacing. **No RTP audio payload ever arrives** on either
  the old odd port (37065) or the new even port (23360).

`GetDiagnostics` during each call: `VoiceRtpTx` climbs (75->708), `VoiceRtpRx=0`,
`VoiceRtcpRx=0`, `AudioPlaybackFrames=0`, `AudioPlaybackWritten=0`. This is the
SAME external "carrier sends only RTCP, never RTP" condition documented in
tel08; the even-port fix removes a local defect but does not (and cannot) make the
carrier deliver audio it is not sending.

## State on device

- New binary installed at `/usr/libexec/nuxel/nuxel-radiod` (379088 bytes), service
  running, `dbus_ready` + `audio_pulse_open_ok` healthy, no crackle (hw_ptr advances).
- Prior crackly binary backed up at `/usr/libexec/nuxel/nuxel-radiod.bak-crackly-100ms`.
- Correct merged source at `/root/nx-radio-final/` (radiod.c has dbus fix + 20 ms
  pacer; audio_call.c 240 ms; call_manager.c even-port fix).
- Local repo `work/radio/src/{radiod.c,audio_call.c,call_manager.c}` updated to match.

now continue fixing the audio of the telephony please and make sure on the dialer app we see the IMS status audio and voice statuses properly as well. then do the 1200 dialing again. I will confirm or deny audio again with * or #. one thing though when I press # it seems to crash the dialer app fix that first hehe.
