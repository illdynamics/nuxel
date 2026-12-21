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

## Root cause: orphaned spa_meta_busy reference on unclean consumer exit (2026-12-21)

Definitive tracing on the approved #18 kernel, boot `acc5a30a…`, isolated
uniquely named rear-main sources, established the exact ownership transition:

- `spa_meta_busy.count` is a shared-memory atomic owned by the publisher's
  `MAP_BUFFERS` exported pool, written ONLY by client-side `libpipewire`
  `stream.c` at exactly four sites (stock 1.4.11):
  - `pw_stream_dequeue_buffer()` (OUTPUT) INC on dequeue, EBUSY if `INC>1`
    (stream.c:2469-2474);
  - `pw_stream_queue_buffer()` (any) DEC (stream.c:2498-2499);
  - `impl_node_process_input()` (INPUT) INC when a buffer arrives
    (stream.c:1042-1043);
  - `pw_stream_return_buffer()` (any) DEC (stream.c:2540-2542).
- The publisher (OUTPUT driver) balances INC(dequeue)/DEC(queue). The consumer
  (INPUT) balances INC(receive)/DEC(return). On a SIGTERM kill the GStreamer
  process dies before its `pw_stream_destroy`/`clear_buffers` runs, so the
  consumer's `impl_node_process_input` INC for every in-flight buffer is
  orphaned; `count` stays 1 (and reaches 2 when the publisher re-dequeues while
  the consumer claim is still outstanding, matching the observed `:2` entries).
- `clear_buffers()` in stream.c (client INPUT) only DECs buffers still sitting
  in the `dequeued` queue (stream.c:845-849), so it misses buffers already
  handed to the (now dead) application. The server-side counterpart
  `module-client-node/client-node.c` `clear_buffer`/`clear_buffers`
  (client-node.c:273-295) unrefs memblocks and clears datas only and never
  touches `spa_meta_busy`. Nothing ever retires the orphaned reference; the
  publisher then returns EBUSY from `pw_stream_dequeue_buffer` forever.
- The native control consumer returns each buffer synchronously in its process
  callback, so at most one buffer can be in flight at kill time, which is why
  it reproduces zero busy events while GStreamer (which parks many buffers in
  its pipeline and buffer pool) leaks many.

Publisher-side recovery experiments (this execution) were ruled out on
evidence:

- A full in-process exporter teardown+rebuild (destroy pw_stream/context/loop,
  recreate under the same node name) does allocate fresh `spa_meta_busy` atoms
  on the FIRST rebuild (addresses differ), but a second rebuild reuses the
  cached atom set; more importantly the reconnect STILL accumulates hundreds of
  EBUSY returns and ~9-27 FPS, so renegotiation does not retire the stuck
  reference. A naive `STREAMING->PAUSED` latch also produces a recreation
  storm (WirePlumber relink churn) unless guarded, and even a distinct-client
  reconstruction (fresh client name/session per rebuild) delivered only
  ~4.7 FPS with 393 EBUSY after the second/third reconnects.
- A server-side retirement in `module-client-node` is not reachable: the
  server's client-node is a transparent forwarding proxy that copies
  `struct spa_meta` descriptors but never dereferences `spa_meta_busy` (its
  `metas[].data` is null/unpatched; `clear_buffer` only clears datas and unrefs
  memblocks). The busy atomic is managed exclusively by the two client
  processes' `libpipewire stream.c`, so only a client can retire it — and the
  consuming client is gone on a hard kill.
- This is upstream PipeWire issue #5378, unfixed in both 1.4.11 and the 1.6.12
  tree present on the handset (stream.c and client-node.c are byte-identical in
  the relevant `clear_buffers`/`clear_buffer` paths).

The next correction must therefore live in client-side `libpipewire stream.c`
(the surviving publisher's copy) or in the GStreamer plugin's teardown, and
must retire the consumer-held busy reference through an ownership-correct
transition rather than zeroing the counter by hand. It must still pass
repeated GStreamer and native trials. See the run ledger for the live
measurements.
