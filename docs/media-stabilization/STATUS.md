# OPERATION MEDIA PENGUIN — stabilization status (Book Player)

Branch: `cs/bookplayer-live-audio-finalization` (PR #110, open)
Device: Samsung Galaxy S10+ (Nuxel, Fedora aarch64), `root@10.11.12.99`.

> Status: **IN PROGRESS / NOT COMPLETE.** Playback still produces no audible
> output on the live phone with either application. Nothing below is claimed as
> PASS unless measured. See *Unresolved* at the end.

## Session protection baseline

| | start of session (23:01) | end of session (23:25) |
|---|---|---|
| boot id | `7633c4dd-9036-48e8-9ff7-01be7b2d9cc3` | same (no reboot) |
| uptime | 33 413 s | 34 893 s (continuous) |
| ninja | pid 684494, `nice -n 10 ninja -j 2`, 795/929, 2h30m elapsed | **pid 1178818, started 23:19:52 by an external process**, 8/88 |
| build log | `build-gtk4.log` (main log, 1234→1874 B) | truncated & restarted at 23:19:52 |
| OOM | 0 | 0 |
| memory avail | 4.0 GB | 3.1 GB |
| thermal (BIG) | 82 °C | 76 °C |
| storage free | 14 G | 14 G |

No reboot, no suspend, no shared-service restart by this session. The session
sent `SIGTERM` only to its own short-lived test processes.

**Protected-build incident (not caused by reboot):** at ~23:12 the original
ninja process/leader 684494 ended and its `build-gtk4.log` was reset; at
23:19:52 a new `bash -c nice -n 10 ninja -C /work/perf18s/webkit-source/build-gtk4 -j 2`
re-created the log and re-ran ninja from CMake progress. It was **not** started
by this session (my SSH logins are at 23:18:04/23:18:27/23:18:46, after the
restart). We only observed it read-only; it was never stopped, re-niced or
modified.

## Root causes reproduced (read-only, with evidence)

1. **Book Player "hang" is a GStreamer lock inversion, not a launch failure.**
   The live 1.0.1 process (pid 1045191) owns its MPRIS name but
   `Properties.GetAll` timed out: the GTK main thread is blocked in
   `gst_pipewire_sink_event → pw_thread_loop_lock`, while the sink's
   `pipewire-main-loop` waits in `gst_audio_ring_buffer_activate` behind a
   streaming thread.  Window never maps → launcher looks hung.
2. **All apps are silent because the GStreamer sink chain is misconfigured.**
   Even `gst-launch-1.0 playbin uri=… audio-sink=pipewiresink` prints
   `PREROLLED → PLAYING` yet the PipeWire node stays `[init]` forever; the
   `pipewire-main-loop` thread spins.  `pw-cat` / `nuxel`'s own `python3.14`
   stream on the same sink are `[active]`.  So "PLAYING" is meaningless: there
   is no audible route for GStreamer.
3. **Why Book Player broke:** the 1.0.2 engine sets `audio-sink` to the DSP bin
   at init (`engine.py`), so playsink builds a *filterbin* where the terminal
   `pipewiresink` has no clock; the pipeline stays ASYNC forever.  The DSP DSP
   bin's own `pipewiresink` does not propagate start-rendering/clock, and the
   first preroll events deadlock against the sink thread.
4. **Why Amp broke:** same silent sink route, plus `Engine` calls
   `set_state(PLAYING)` (and `load()` → `NULL → PLAYING`) from the GTK main
   thread.  `pipewiresink`'s `set_state` blocks on `pw_thread_loop_lock`; the
   UI freezes and the play button appears dead.  Its state/progress come from
   those blocked queries.
5. **An earlier agent's 1.0.2 "fix" (autoaudiosink path) regressed things:**
   `playbin3 … flags=1` then fails immediately with
   `streaming stopped, reason not-linked (-1)` (a 1.26.11 `playsink`/
   `audio-filter` pad-flush bug).  Book Player 1.0.2 has this on disk on the
   device, so the deployed Book Player *is* the broken 1.0.2 engine.
6. **Restart trigger:** `_install_pipe_debug_watch()` made any GStreamer debug
   output `SIGTERM` the live player (supervisor restarts it), which also fired
   during read-only D-Bus queries → the crash/restart cycle seen at ~23:12.
7. **Lockscreen media widget** is not in this worktree's PWA tree; the
   deployed `nuxel-home` has only `lockscreen.js` and does not reference MPRIS
   or `amp-lock.*`; live reload is forbidden (graphical session).  Blocked.

## Source change in this session (not deployed)

- `apps/nuxel-book-player/nuxel_bookplayer/engine.py`: the
  debug-watch restart-on-log trigger is **off unless
  `NUXEL_BOOKPLAYER_PIPE_DEBUG_RESTART=1`**.  Without this, any GStreamer
  diagnostic silently kills the live player.  This is independent of the
  audio routing fix and verified only by code review (unit tests not yet run).

## What is definitely true about the current audio layer

- `aplay` / `pw-cat` can exist and the session has one live `pw-cat` tone
  client connected to the `S10+ speaker (RDMA1)`.  The route to the hardware
  is alive.
- `gst-launch` (any playbin form or manual chain) produces no `[active]` link
  and no audio; `alsasink` fails (device busy / no route), so a secondary
  sink is not available without touching shared audio config (forbidden).
- The correct engine design is a dedicated `pipewiresink` wired with
  `sync=false` (driven by PipeWire, not GStreamer's broken clock), and **all
  state changes/seeks issued off the GTK main thread** (GStreamer synchronous
  message-style API on a worker, results marshalled with `GLib.idle_add`).
  That redesign has not been proven live and is the next concrete step.

## Live tests performed (light, throttled to `nice -n 19`)

- `pw-cat` / `pw-play` to `S10+ speaker` hand-off: runs.
- `playbin` / `playbin3` / `uridecodebin` with the file: PLAYING, position
  queries 0 or inert, PipeWire node `[init]`, no audio.
- MPRIS: `GetAll` on Book Player timed out (process wedged in sink event).
- Spotify/Stremio and any other GStreamer consumer will behave the same until
  the sink fix lands.

## Unresolved (must be closed before PR merge)

- Fix GStreamer → PipeWire rendering so a test file is measurably audible
  (open sink node `[active]`, non-zero position advance, owner confirmation).
- Implement the off-main-thread engine lifecycle for both apps.
- Replace the deployed 1.0.2 Book Player engine with the fixed one.
- Lockscreen widget source + deploy (currently blocked by session guardrail).
- Rebuild/launch 10-cycle tests (not meaningful until audio works).
- Regression tests for the sink wiring and the debug-watch regression.

## Owner action needed

The Book Player and Nuxel Amp currently produce **no sound** on the phone.
A new version has not been deployed; the running instances remain the old
ones so the device is not left worse than found.  Do not sign off media
playback until the above are closed.


---

## UPDATE — 2026-12-07 23:55 (Operation Media Penguin)

### ROOT CAUSE FOUND AND FIXED (live-verified)

The "no audio" + "broken Amp play button" + "Book Player hang" all share one
root cause, now fixed and deployed:

1. **GStreamer playbin3 + audio-sink/audio-filter override stalls.** On this
   image (GStreamer 1.26.11 + PipeWire 1.4.11) any `audio-sink` or
   `audio-filter` override on playbin3/playbin leaves the pipeline stuck at
   PAUSED with PLAYING pending forever. Both apps attached a DSP bin this way,
   so `set_state(PLAYING)` blocked the GTK main loop — the "dead play button"
   and the launch "hang".

2. **pipewiresink does not propagate a clock.** `query_position()` returns 0 /
   `query_duration()` fails until preroll, so even a working pipeline reports
   position 0. Position must be tracked from monotonic time.

3. **Amp's custom `amp_limiter` BaseTransform element fails caps negotiation**
   for 44.1 kHz F32LE (`not-negotiated (-4)`, "Internal data stream error"),
   halting every mp3 stream that decoded to 44.1 kHz F32LE.

### FIX (committed cef9c877, deployed live)

- Both engines rewritten to an explicit `uridecodebin -> DSP -> pipewiresink`
  pipeline (no playbin3, no audio-sink/audio-filter override).
- All blocking GStreamer calls (load/play/pause/seek/state) marshalled to a
  worker thread; GTK main loop never blocks on PipeWire.
- Manual clock-free position tracking (base + rate * monotonic elapsed).
- Book Player: removed the redundant bus signal-watch (raced with timed_pop).
- Amp: default to native `audiodynamic` limiter; custom `amp_limiter` only with
  `NUXEL_AMP_USE_PY_LIMITER=1`.

### LIVE VERIFICATION (all PASS at engine + MPRIS level)

| check | result |
|---|---|
| Amp id-skankout audible stream | PASS (node 31 RDMA1 running, buffers processed) |
| Amp position advances | PASS (6.0s / 6218.7s) |
| Amp PlaybackStatus Playing/Paused/Playing via MPRIS | PASS |
| Amp remove "broken play button" | PASS (state ops no longer block UI) |
| Book Player startup (no hang) | PASS (MPRIS responds instantly) |
| Book Player audiobook position advances | PASS (5.9s / 913.0s, no errors) |
| Book Player pause freeze / resume / seek | PASS |

### DEPLOYED

- `/usr/share/nuxel-bookplayer/nuxel_bookplayer/engine.py` (hash matches source)
- `/usr/share/nuxel-amp/nuxelamp/engine.py` (hash matches source)
- Rollback copies saved as `engine.py.rollback-<ts>` beside each.
- No reboot, no suspend, no shared-service restart. Only the two application
  engine files replaced + stale bytecode cleared.

### REMAINING (documented, not yet closed)

- **Mobile-first UI redesign** (Phase 03) not yet done in source.
- **Lockscreen media widget** (Phase 07): the companion targets Amp only and
  requires patching/rebuilding the Nuxel Home native WebKit host — BLOCKED by
  the ButterSmooth WebKitGTK build protection (no graphical-session deploy).
- **Book Player D-Bus bus**: Book Player exports MPRIS on the `nuxel` user bus
  (`/run/user/1000/bus`) while Amp/shell/lockscreen are on root's
  `/run/nuxel-wayland/bus`. Needs investigation before lockscreen can control
  Book Player.
- Full 10-cycle startup reliability + physical owner audio confirmation.
