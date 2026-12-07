# Media player finalization — mission report (2026-12-07)

Branch `cs/bookplayer-live-audio-finalization` · PR #110 · Samsung Galaxy S10+
(Fedora 43 aarch64, kernel 4.14.253, GTK 4.20.4, libadwaita 1.8,
GStreamer 1.26.x, PipeWire 1.4.11, Python 3.14) · protected WebKitGTK build
`/work/perf18s` (`ninja -j2`) running throughout.

## Installed versions

| Item | Before | After |
|---|---|---|
| `nuxel-bookplayer` RPM | 1.0.0-1.fc43 | **1.0.1-1.fc43** (`rpm -V` clean) |
| `nuxel-amp` RPM | 0.9.10-1.fc43 | unchanged |
| `pipewire-gstreamer` | absent | 1.4.11-1.fc43 (73 KiB, `pipewiresink`) |
| Session bus (user) | `/run/user/1000/bus` | unchanged |

Source archive sha256 `dist/nuxel-bookplayer-1.0.1.tar.gz` and RPM sha256 are
committed in the release notes; installed `/usr/share/nuxel-bookplayer` sources
were compared file-by-file (41 files) against the archive: identical.

## Root causes and fixes

See `apps/nuxel-book-player/FINAL_REPORT.md` §"1.0.1 live audio and stability
qualification" and `CHANGELOG.md`. Summary:

1. No native PipeWire sink → UI "Playing" with no stream. Use `pipewiresink`,
   ship `pipewire-gstreamer`, initialise GStreamer first.
2. `set_state(READY)` on a live `pipewiresink` deadlocked the whole process
   (GDB: every thread in `pw_thread_loop_lock`). Pipeline is brought to NULL
   before sink/URI changes; DSP attached once per load.
3. Supervisor `/usr/libexec/nuxel/nuxel-bookplayer-supervise` keeps the player
   alive, recovers from a sink wedge in a fresh process, restarts after close.
4. CLI forwarded commands arrived as empty arguments → revision-ordered
   command queue; invalid numeric parameters rejected.
5. Rescan safety, incremental re-probe, embedded chapter/cover preservation.
6. Overlapping interruptions tracked as a set; manual pause cancels auto-resume;
   telephony uses `nl.nuxel.Radio1`.
7. GTK criticals (duplicated phone shell, dark-theme prop) removed.

## Build and tests

- `make check`, `make test`: **96 tests, OK** (4 engine tests skip off-device).
- On-device `rpmbuild`: RPM + SRPM 1.0.1; installed with `dnf reinstall`.

## Live qualification (measured)

- Library: `/home/nuxel/Audiobooks/No Place to Hide - Glenn Greenwald`,
  7 MP3 chapters, total 9 h 49 m, `PRAGMA integrity_check` = ok.
- MPRIS: `Playing`, metadata populated; pause/play/seek (±)/rate verified.
- Checkpoint: chapter 3 at 792.5 s restored exactly after closing and restarting
  the app.
- Audio: app node `python3.14` (application "Nuxel Book Player") linked to
  `alsa_output.hw_0_1` = `S10+ speaker (RDMA1, 48 kHz)`, FL/FR links active,
  sink unmuted at 80 %. This is a software-route proof; audible confirmation by
  the owner is **NOT TESTED**.
- Launcher: `org.nuxel.BookPlayer` in `/etc/nuxel/app-registry/`, original logo
  published to Home's asset tree, Home `apps.js` carries the tile.

## Limitations / deferred

- `Audiobooks.tar` is truncated (~31 MB missing from the last book); only the
  intact target book was extracted.
- Wired/USB-C/Bluetooth audio, real calls, suspend and 30-minute endurance were
  deferred (hardware absent or forbidden by the "no suspend / protect the
  WebKitGTK build" guardrails).
- Nuxel Amp was not fully re-qualified in this pass; coexistence fixes
  (separate IDs/MPRIS, session-user launch) are in place.

## Guardrail confirmation

Phone rebooted: NO · Phone suspended: NO · WebKitGTK build interrupted: NO ·
WebKitGTK processes modified: NO · Graphics stack modified: NO · Concurrent
agent disturbed: NO.

## Addendum — real-library audio stabilization

Root causes found with real audiobook playback on the device:

1. The PipeWire Pulse compatibility socket was unresponsive
   (`pipewire-pulse`: "socket ... is in use", client hangs in
   `pw_thread_loop_lock`). The player now uses GStreamer's native
   `pipewiresink` (`pipewire-gstreamer`, 73 KiB).
2. GStreamer bus messages were handled on the GTK main loop; the sink then
   received events from that thread and blocked on its own lock. Bus messages
   now run on a dedicated worker thread; UI callbacks are marshalled.
3. The sink clock can jump minutes; the controller ignores implausible steps.
4. Supervisor: `exec 9>>file` re-executed the script (restart loop); private PID
   namespaces broke PipeWire clients. Fixed to a flock-only lock, root start,
   player as `nuxel`, restart limits.

Live evidence: `--open` answers immediately, MPRIS `Playing`, pause holds the
position, +60 s seek lands exactly, stream linked to `S10+ speaker (RDMA1,
48 kHz)`, checkpoint matches MPRIS. Audible confirmation remains NOT TESTED
(owner). 30-minute endurance numbers are recorded below once complete.
