# Mission 12 final-artifact consumer reconnect regression

Status: **BLOCKED** on 2026-12-21. The final installed native ISP is
`e7927f89cd7960412bfe3148518611572a6a86e33aa5d25787f6accd5380fe9f`;
stock PipeWire remains installed at SHA256
`14f7aa4e2650f10b0e11a7442fc40f5a320fd1333f8caa1eaf9c4062a5ac8530`.
No PipeWire patch or experimental publisher was installed.

The live final-artifact regression at
`/root/cam-m12-final/qual-final/reconnect-final.py` started the accepted
publisher through the guarded rear-main switch lease, killed a genuine
GStreamer consumer with SIGTERM, and connected a fresh consumer to the same
PipeWire node. The publisher stayed alive and the second consumer received
real frames, but sustained rate failed:

| Attempt | Unclean consumer exits | Reconnected 10 s delivery | Publisher result |
| --- | ---: | --- | --- |
| Original strict run | 3 | below 294 full-window buffers | Retained at `reconnect-final.log`; no detailed stats printed |
| Rate-aware diagnostic | 3 | 159 buffers, 16.12 FPS, 138 missing PTS frames | Publisher alive; `reconnect-final-2.log` |
| Single-disconnect diagnostic | 1 | 262 buffers, 26.29 FPS, 31 missing PTS frames | 385 source frames / 10 source gaps, 38 `pw_nobuf_busy`, 31 full publish slots; `reconnect-final-diagnostic.log` |

The accepted native publisher's `pw_on_process()` in
`shell/nuxel-camera-portal/nuxel-isp.c` retains a pending frame when
`pw_stream_dequeue_buffer()` returns `EBUSY`; the bounded publish ring then
fills. The installed PipeWire 1.4.11 source implementation at
`/root/pw-fix/src/src/pipewire/stream.c` returns `EBUSY` when the selected
`spa_meta_busy.count` remains above 1. These measurements identify the
buffer-ownership path but do not yet prove which component fails to release
the reference on consumer exit.

Subsequent read-only PipeWire graph inspection during final endurance found
the owner's existing Flatpak Camera app (`node.name="camera"`, node 59)
linked to the production source (node 67) at the same time as the test
consumer (node 63). This concurrent app may affect the busy-buffer result;
its contribution was not isolated in the three attempts above. The app was
not stopped or modified.

Next distinct experiment after the active endurance run: use the same
installed ISP and switch lease with a temporary uniquely named PipeWire
source, so the existing Camera app does not connect, then repeat unclean
consumer disconnect/reconnect. If EBUSY remains, instrument stream state,
buffer IDs and busy counts in an isolated candidate and test a bounded stream
teardown/recreation after disconnect without bypassing `EBUSY` or modifying
stock PipeWire. Qualify any candidate on all five roles and repeat
final-artifact endurance if installed.
Do not reset busy counts by hand or reintroduce the rejected early-QBUF,
timestamp, ring or PipeWire publisher experiments.

The failure is independent of the owner-deferred daylight optical gate.

## Isolated consumer comparison, 2026-12-21

The owner Camera app was excluded by publishing a uniquely named physical
rear-main source for each test. Three independently launched consumers were
terminated after 3 seconds, followed by a fresh 10-second consumer. All used
the installed ISP `e7927f89…`, stock PipeWire and the same boot
`acc5a30a-2d49-4a83-9819-2b08867fb0f9`.

| Consumer after three exits | Delivered / 10 s | Publisher busy | Publish ring full | Physical frames / gaps |
| --- | ---: | ---: | ---: | ---: |
| GStreamer `pipewiresrc` default | 177 / 17.7 FPS | 146 | 138 | 562 / 14 |
| GStreamer `use-bufferpool=false always-copy=true` | 242 / 24.2 FPS | 57 | 50 | 541 / 38 |
| Minimal native `pw_stream` input, immediate release | 296 / 29.6 FPS | 0 | 0 | 563 / 5 |

The native consumer delivered 296 unique buffers with zero duplicate or
invalid PTS and zero consumer busy returns. The GStreamer failure therefore
persists without the Camera app and follows consumer choice. Disabling the
GStreamer buffer pool reduces but does not eliminate the producer's busy
references. This narrows the defect to GStreamer input ownership or its
interaction with stock PipeWire, but still does not identify the first wrong
reference transition. Do not patch counts by hand. Raw logs are in
`evidence/mission12-final-reconnect/`; all test publishers exited cleanly.

A final-artifact rear-main 600-second GStreamer run also failed at 13,736
consumer buffers / 22.89 FPS, 3,100 publisher EBUSY returns and 1,159
physical sequence gaps. An isolated 60-second run without the Camera app
had 1,666 buffers / 27.77 FPS and 133 physical gaps, with zero publisher
EBUSY. The earlier five 600-second baseline runs predate this ISP artifact
and cannot qualify the installed implementation.

## Buffer ownership trace and rejected lifecycle candidates, 2026-12-21

On the approved #18 kernel, an isolated source with the stock installed ISP
delivered 300/10 s at 30.0 FPS with no prior consumer exit, zero publisher
EBUSY and zero physical gaps. Three SIGTERM consumer exits followed by a fresh
GStreamer consumer delivered only 138/10 s at 14.09 FPS, with 195 publisher
EBUSY returns and 41 physical gaps. Production artifacts were unchanged.

An opt-in publisher trace recorded each `pw_buffer` and its `spa_meta_busy`
count. After GStreamer exits, several of the eight exported buffers retain a
busy count of 1 through hundreds of later publish attempts. The source
transitions `STREAMING -> PAUSED -> STREAMING` while reusing the same buffer
set. A fresh native control delivered 292/10 s with 8 publisher busy returns
and 14 physical gaps; this is below the strict 29.4 FPS gate. The trace
establishes retained references as the first observed divergence, without
proving whether GStreamer teardown or PipeWire client-node removal fails to
release them.

Three isolated publisher lifecycle variants were compiled and tested: full
stream recreation, in-place `pw_stream_disconnect()`/`connect()`, and in-place
reconnect with a 100 ms retirement delay. The in-place variant passed once
after three exits (300/10 s, zero EBUSY, zero missing PTS) but failed on
repeat (74/10 s, 294 EBUSY); a traced repeat delivered zero frames. The delay
variant also delivered zero frames. Full recreation likewise left the new
source inactive. These variants are unqualified and were removed from the
production source; the installed ISP remains SHA256 `e7927f89…`. Logs and
the unqualified candidate diff are in `evidence/mission12-reconnect-live/`.

The next correction must retire consumer-held references through PipeWire's
client-node and link removal sequence, or provide a stream lifecycle
transition proven safe under immediate repeated reconnect. It must pass
repeated GStreamer and native trials before production installation or long
endurance qualification. Mission 12 engineering remains blocked.
