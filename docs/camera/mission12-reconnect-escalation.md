# Mission 12 final-artifact consumer reconnect regression

Status: **RESOLVED** on 2026-12-22. The installed native ISP is
`e7927f89cd7960412bfe3148518611572a6a86e33aa5d25787f6accd5380fe9f`.
Stock PipeWire core (`14f7aa4e2650f10b0e11a7442fc40f5a320fd1333f8caa1eaf9c4062a5ac8530`)
and the stock GStreamer pipewire plugin
(`7d0f31e195e027a524161640b8a6f001f56ca2cd9e3247d4ad2267433ecf499f`) remain
installed unchanged. A single targeted production module correction is
installed at `/usr/lib64/pipewire-0.3/libpipewire-module-client-node.so`,
SHA256 `743dccca05d1747d8d1bdebb755799cf7e659b14c5c4c59806d1f78e08f3df1e`
(tracked source: `shell/nuxel-camera-portal/pipewire/0001-client-node-retire-dead-consumer-busy.patch`,
built by `shell/nuxel-camera-portal/install-pipewire-client-node.sh`).
The escalation below is the historical 2026-12-21 record; the resolution
section at the end supersedes its BLOCKED status.

**2026-12-21 historical state (superseded, kept for traceability).**
The final installed native ISP is
`e7927f89cd7960412bfe3148518611572a6a86e33aa5d25787f6accd5380fe9f`;
stock PipeWire remained installed at SHA256
`14f7aa4e2650f10b0e11a7442fc40f5a320fd1333f8caa1eaf9c4062a5ac8530`.
No PipeWire patch or experimental publisher was installed on that date.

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

- Six distinct publisher-side remedies were built and live-tested against
  uniquely named isolated sources; all fail the 29.4 FPS gate and still leak
  busy references (27-393 EBUSY): in-place disconnect/connect, full
  teardown+rebuild (same node), the same guarded against a recreation storm,
  teardown+rebuild with a fresh distinct client name per rebuild (~4.7 FPS /
  393 EBUSY), and bare `pw_stream_set_active(false)/true` reactivation (which
  self-re-triggers into a 94-recreation storm at 4.9 FPS). A full rebuild does
  allocate fresh busy atoms on its first pass, but subsequent reconnects leak
  again, so renegotiation alone does not retire the reference.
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

## Resolution: server-side dead-consumer busy retirement (2026-12-22)

### Root cause restated

`spa_meta_busy.count` is shared-memory metadata owned by the producer's
MAP_BUFFERS export and written ONLY by the two client processes'
`libpipewire stream.c`.  On an unclean consumer exit (SIGTERM without
cleanup, SIGKILL) the consumer cannot run its final decrements, so the
reference it incremented in `impl_node_process_input()` is orphaned and the
surviving producer's `pw_stream_dequeue_buffer()` returns `EBUSY` forever.
The client-side `clear_buffers()` only decrements buffers still queued in the
dead client, and the server's stock `clear_buffer()` never touches
`spa_meta_busy`.  This is upstream PipeWire #5378, unchanged in 1.4.11/1.6.12.

### Correction

The server's `module-client-node` does hold the exact exported input mix
descriptor for the dying consumer: `client_node_resource_destroy()` runs when
a client's resource is torn down, *before* the node and its ports are freed,
while the shared buffer mappings are still valid.  The correction adds
`retire_dead_input_mixes(impl)` to `client_node_resource_destroy()` in
`src/modules/module-client-node/client-node.c`:

- it walks only INPUT-direction ports and each mix's exported buffers;
- it finds `SPA_META_Busy` via the mix's copied `metas[]` (on the server those
  descriptors carry the real shared-memory mapping pointers, not the NULLs
  the protocol parser fills in for the proxy direction);
- it retires exactly a stable `count == 1` reference (that dead endpoint's own
  claim) with `SPA_ATOMIC_CAS(busy->count, 1u, 0u)`.

The CAS is deliberate.  A count > 1 means another live consumer still owns the
buffer on the shared output pool; the CAS fails and leaves the reference alone
so the producer's normal `EBUSY` contract (which is how the publisher knows a
buffer is in use) is preserved for live consumers.  Only a reference held
solely by the dead endpoint is retired.  The retirement is idempotent (once
retired the count is 0 and no earlier CAS can fire again) and never
underflows (it only converts 1 -> 0, never decrements).

No busy counter is zeroed by hand; no live consumer's reference is reclaimed;
the stock core `libpipewire-0.3.so.0`, the GStreamer pipewire plugin, all
other modules, the native ISP and the still library are untouched.

### Artifact and packaging

- Upstream tree: pristine PipeWire 1.4.11, libpipewire-0.3.so.0.1411.0 ABI,
  from the hash-recorded upstream tarball
  (`pipewire-1.4.11.tar.gz`, sha256
  `49a6cf6ea7a34acd3a9dd05e0758ce5831f1918e1ce47b7ab66662a357045504`).
- Patch: `shell/nuxel-camera-portal/pipewire/0001-client-node-retire-dead-consumer-busy.patch`.
- Builder/installer: `shell/nuxel-camera-portal/install-pipewire-client-node.sh`
  (meson, same `buildtype=debugoptimized` ABI configuration as the stock
  module; builds only `libpipewire-module-client-node.so`; backs up the prior
  module under `/root/nuxel-camera-rollback/`; atomic replace; restarts
  `nuxel-audio-session.service` for daemon pickup).
- Installed module: `/usr/lib64/pipewire-0.3/libpipewire-module-client-node.so`,
  sha256 `743dccca05d1747d8d1bdebb755799cf7e659b14c5c4c59806d1f78e08f3df1e`,
  Build ID `ae6a6de745e3409974c02e0f8e67d5fb4c6cb43e`.
- Stock rollback module: `/root/nuxel-camera-rollback/libpipewire-module-client-node.so.stock-2d573667`
  (sha256 `2d5736670a9a2d25d2ada53b40aa708dc5c8598104c6c560c86036d909ce8f9d`).
- Verified: the running `pipewire` daemon maps the installed module inode
  and the Build ID matches the build output; stock core/libpipewire and the
  stock GStreamer plugin hashes are unchanged.  .text of a rebuild from the
  same source is byte-identical (only Build ID / build paths differ).

### Qualification

All below were run on the installed final artifacts on boot
`acc5a30a-2d49-4a83-9819-2b08867fb0f9`, kernel `4.14.253-g73727632c863-dirty #18`.

Product reconnect matrix (isolated uniquely-named per-role source, 3
SIGKILL-equivalent consumer terminations per physical camera then a fresh
10-second GStreamer consumer):

| Camera | Reconnect buffers / 10 s | FPS | Busy | dup/invalid/backward PTS |
| --- | ---: | ---: | ---: | ---: |
| Rear main S5K2L4 | 300 | 30.0 | 0 | 0/0/0 |
| Rear ultrawide S5K3P9 | 300 | 30.0 | 0 | 0/0/0 |
| Rear telephoto S5K3M3 | 299 | 29.9 | 0 | 0/0/0 |
| Front main S5K3J1 | 302 | 30.2 | 0 | 0/0/0 |
| Front auxiliary S5K4HA | 240 | 24.0 | 0 | 0/0/0 |

Buffer-ownership safety (`qual-final/multi-consumer.py` and
`qual-final/link-removal-test.py`, evidence in `evidence/mission12-solargeddon/runs/`):

- two concurrent consumers (native + GStreamer) on one physical source;
  SIGKILL one, the survivor keeps full-rate clean delivery across and after
  the kill (native 354/12 s @ 29.5 FPS, gst 359/12 s @ 29.9 FPS, 0 busy);
- five alternating hard kills then a fresh GStreamer consumer: 360/12 s
  @ 30.0 FPS, 0 invalid/dup PTS, 0 busy;
- graceful SIGTERM consumer then fresh native consumer: 358/12 s, 0 busy;
- link removal while the client stays alive (`pw_stream_disconnect()`), caps
  renegotiation (`pw_stream_update_params`), 4 reconnect generations all
  receiving clean frames with 0 invalid PTS / 0 busy, and a fresh GStreamer
  consumer afterwards at 300/10 s @ 30.0 FPS, 0 busy.

The 50-cycle and 600-second matrices were re-run on these final artifacts;
see `docs/camera/mission12-capability-matrix.md` and the run ledger for the
exact figures.  The `EBUSY` default path is still intact for genuine
multi-owner contention: with two live consumers, the publisher still sees the
busy reference (count 2) and waits, as shown by the survivor-rate test.
