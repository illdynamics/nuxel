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
