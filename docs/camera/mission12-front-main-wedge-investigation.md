## 2026-12-20 — Astra async-ring experiment failed; stock restored

Mission 12 incomplete. Exact ISP executable/marker cleanup fixed and deployed;
consumer timeout cleanup added. Smoke: 300 frames/10 s, clean exit.
Stock front-main: 1752 buffers/60 s, 29.2 FPS, 68 source gaps.
Async-ring candidate built and tested: client-only 365 buffers before stall at
12.13 s (1829 captured, zero gaps); matched daemon/client 358 before stall at
11.90 s (1831 captured, zero gaps). Candidate is NOT a permanent correction.
First incorrect ownership transition remains unproven. Recovered 1.6.12 does
contain pw-link, contrary to previous notes.

Evidence: evidence/mission12-astra-ring/. Harness and experimental patch:
tools/camera/mission12/. Stock restored; override absent; WirePlumber and
pipewire-pulse running; zero failed units; no ISP worker; boot unchanged.
No reboot, partition write, optical acceptance or endurance breakthrough.
Audio playback/capture and remaining gates not rerun. No pass claimed.

# Mission 12 — front-main PipeWire stall: root-cause investigation (2026-12-20)

Status: **RESOLVED 2026-12-20** — the GStreamer `pipewiresink mode=provide`
publisher was replaced by the native `pw_stream` publisher already in
`shell/nuxel-camera-portal/nuxel-isp.c`; deployed as
`/usr/libexec/nuxel/nuxel-isp` through `install-camera-provider.sh`.
Repeatable 60 s front/rear delivery (~30 fps, ~1800 buffers), switching,
consumer disconnect/reconnect and a 600 s 1080p endurance run all pass on the
stock PipeWire 1.4.11 daemon without the wedge. See
`evidence/mission12-pipewire-exterminator/`.

Original investigation (below) documents the provide-mode stall and the failed
upstream backports.

## Symptom

`nuxel-isp` (GStreamer `appsrc ! pipewiresink mode=provide`, 8 PipeWire
buffers) delivering `org.nuxel.Camera.main` to a `pipewiresrc` consumer at
30 fps: the consumer receives ~30 fps for 5–30 s and then stops receiving
buffers for good, while the ISP keeps capturing/processing at 30.4 fps
(`isp: frames=... gaps=0`).  Not sensor-specific: front_main
(1824x1368) stalls, rear_main (2016x1512) stalls the same way
(`run_sensor_once.py` with `--ae` off).  First evidence of the day was the
front_main consumer stopping at 4.5 s / 12.1 s / 14.5 s / 18.2 s / 25.8 s
across repeated runs.

## Trace at the stall (front_main, native ISP + pipecount)

- `eu-stack -p <nuxel-isp>`: main thread in the capture loop (memcpy);
  GStreamer streaming thread `gst_pipewire_sink_render ->
  gst_buffer_pool_acquire_buffer -> acquire_buffer -> g_cond_wait`;
  PipeWire loop thread in epoll_pwait.
- Producer `GST_DEBUG` (pipewiresink/pipewirepool): last
  `queued pwbuffer` / `on_process signal` then silence;
  `WARN pipewirepool gstpipewirepool.c:180 failed to dequeue buffer:
  Device or resource busy` (errno EBUSY) right before the park.
- Consumer `GST_DEBUG` (pipewiresrc): `popped buffer (nil)` at the stall,
  then blocked in `pw_thread_loop_wait` (no EOS/ERROR, node state running).
- Instrumented libpipewire 1.4.11 (rebuilt from the 1.4.11 tarball in
  `/root/pipewire-1.4.11-patch`):
  `pw_stream_dequeue_buffer()` (OUTPUT) returns NULL/EBUSY because
  `spa_meta_busy.count` is already 1 on the popped buffer; snapshot at the
  stall shows `buf 0..7 busy=1`, `dequeued_flag=0`, `added=1`.
  Both sides' counters are balanced in the event log:
  provider `DEQO`==`QBUF` per id, consumer `impl_node_process_input` INC ==
  `queue_buffer` DEC per id, no `PIN-DOUBLE`, no underflow.  The extra
  reference is not attributable to either side's normal path.
- `impl_port_reuse_buffer` is never called: in 1.4.11 the daemon-side
  `schedule_mix_reuse_buffer()` in `src/pipewire/impl-port.c` is an empty
  `/* FIXME send reuse buffer to peer */`.  `REUSEBUF` counter = 0.

## Upstream state

- pipewire issue **#5378** "pipewiresink mode=provide: node permanently stops
  producing after an unclean consumer disconnect (1.0.5 → git master)":
  the provider thread parks in `acquire_buffer()`, "the buffers handed to the
  server are never returned", "looks daemon-side", "also observed (rarely,
  hours-scale) with no disconnects at all under continuous streaming".  Still
  open as of 2026-12-20; no release tag contains a fix.
- Master-only stream fixes since 1.4.11 (Nov 2026, Viorel Cernateanu):
  `e0c984695` stream: return recycled output buffers to the producer,
  `f91b98a81` stream: check buffer_id in reuse_buffer,
  `dfbb263e7` stream: balance Busy references for input stream buffers.
  All three were backported into a device-built libpipewire 1.4.11 and
  **did not** remove the wedge (front_main still stalled at 22.9 s with
  `LD_LIBRARY_PATH=/root/pipewire-1.4.11-patch/build/src/pipewire`).

## Attempts and measurements (all reversible, no flash, no reboot)

| attempt | result |
|---|---|
| stock libpipewire 1.4.11, front_main | 858 buf / 28.6 s, then stall |
| patched libpipewire (+e0c984695, +f91b98a81, +dfbb263e7) | 688 buf / 22.9 s, then stall |
| `do_trigger_driver` second `call_process()` after recycle | still stalls (19.4 s) |
| bypass busy check (`PW_IGNORE_BUSY`, test only) | runs but 12.8 fps, 571 ms gaps (busy count inflates) |
| native `pw_stream` video-source publisher (DRIVER\|MAP_BUFFERS, thread loop) | no permanent wedge (59.9 s span) but 550 queued / 362 EBUSY drops → 18–21 fps, not qualified |

The experimental native publisher source is kept outside git at
`/root/cam-m12-final/onyx-wedge/nuxel-isp.pwstream.c`
(SHA-256 `5611d91b209a47d19c9ea5cfe15425ba3eafd74c0880a7444119f326ea416903`).
The repo `nuxel-isp.c` remains the committed `3c2555b6` version.

## Device hygiene after the investigation

- Upstream-equivalent rollback copy of the system libpipewire:
  `/root/cam-m12-onyx/rollback/libpipewire-0.3.so.0.1411.0.orig`
  (SHA-256 `14f7aa4e…`); the system library was **not** replaced.
- `nuxel-audio-session.service` restarted (active), daemon env clean
  (`PIPEWIRE_DEBUG` unset), `/run/nuxel-camera/owner.json` cleared,
  no `nuxel-isp`/`pipecount` processes, 0 failed units, `/dev/video0..3`
  present.
- `nuxel-ssp-bridge` busy-spins one core (`poller.poll(2)` in the GNSS
  Op XXXIV bridge, also present on `cs/pwn-gnss-final`) — untouched, owned
  by the GNSS work.

## Next options (for the continuation)

1. Run the same instrumented daemon (`impl-port.c` mix) against a fixed
   graph: find which daemon path leaves `spa_meta_busy.count` at 1 for all
   buffers (candidate: 1.4.11 `schedule_mix_input()` copies `*io =
   *mix->io[cycle]` and resets status but does not maintain `buffer_id`
   across the two-cycle io ring — master's `mix_process()` sets
   `mix->io[cycle]->buffer_id = buffer_id`).
2. Or patch the *daemon* side of the provide-mode mix to match master's
   `impl-port.c` semantics.
3. Optical / live-preview acceptance is still gated on a stable consumer
   stream (and on a lit scene for the colour evaluation).
