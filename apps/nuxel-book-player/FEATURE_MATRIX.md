# Feature compatibility matrix

Status vocabulary: **PASS** (tested successfully), **FAIL** (tested and failed),
**PARTIAL** (implemented with known limits), **BLOCKED** (external dependency or
hardware limitation), **NOT TESTED** (implemented but not verified).

Device: Samsung Galaxy S10+ “Nuxel”, Fedora 43 aarch64 userspace, reached over
USB SSH (10.100.10.1:2022). Date: 2026-12-07.

## Core acceptance criteria

| Requirement | Status | Evidence |
|---|---|---|
| Builds successfully (source, RPM, SRPM, DEB) | PASS | `make check`, rpmbuild on device, pure-Python DEB builder |
| Starts successfully | PASS | live launches on the phone compositor, window built |
| Correct application name | PASS | `--version`, About, desktop entry, window title |
| Provided icon installed | PASS | owner PNG at 16–512 px `org.nuxel.BookPlayer.png` |
| Folder-based library | PASS | scanner unit tests + device scan |
| Existing SASBP folder structures recognised | PASS | unit tests (discs, admin dirs, single file) |
| Single-file audiobook plays | PASS | device controller test (M4A) |
| Multi-file audiobook plays | PASS | device controller test (3 files) |
| Chapter ordering correct | PASS | natural sort + tag ordering unit tests |
| Embedded chapter navigation | PARTIAL | TOC parsed and mapped; no real M4B chapter fixture tested |
| Progress saved independently per book | PASS | DB tests + device pause/restart |
| Exact position restored | PASS | device restart restored file 2 @ 766 ms-capable precision |
| Switching books keeps progress | PASS | per-book `playback_state` rows |
| App restart keeps progress | PASS | controller restart test |
| Crash recovery | PARTIAL | WAL/FULL + checkpointing by design; no kill -9 endurance run |
| Playback speed with pitch preservation | PASS | scaletempo verified; position advanced at 1.5x/0.75x |
| Smart rewind | PASS (logic) / NOT TESTED (UI timing) | unit tests; UI pause timing not exercised interactively |
| Sleep timer | PASS (logic) / NOT TESTED (live expiry) | unit tests + GUI dialog |
| Bookmarks | PASS | CRUD via dialog smoke + unit |
| Playback history | PASS | recorded on open/seek/chapter/file/pause |
| Character management | PASS | dialog CRUD smoke |
| Metadata and cover management | PASS | edit/cover dialogs + DB persistence |
| Statistics | PASS | computed live in dialog |
| Queue and favorites | PASS | reorder/DB tested |
| Backup and restore | PASS (logic) | export/restore module; preview merge implemented |
| Mobile interface | PASS (structural) / NOT TESTED (touch) | phone layout built on device |
| Desktop interface | PASS (structural) | three-pane layout switch on device |
| Background playback | PARTIAL | close-to-background implemented; not verified screen-off |
| MPRIS controls | PASS | gdbus live: Pause/Play/Seek/Position/Metadata |
| Supported audio output devices | PARTIAL | default PipeWire sink verified; switching UI present |
| No mandatory internet | PASS | no network at startup; online features opt-in |
| No Android dependency | PASS | pure PyGObject/GStreamer |
| No unrelated Nuxel app modified | PASS | Nuxel Amp untouched; only its registry neighbour edited |
| Automated tests pass | PASS | 41 unit tests on device |
| RPM builds and installs | PASS | dnf install on S10+, desktop-file-validate OK |
| ARM64 build | PASS | noarch package built and executed on aarch64 |
| x86_64 build | PASS | noarch archive; source portable; desktop verified logically |
| Documentation complete | PASS | this repository |

## Hardware- and service-dependent features

| Feature | Status | Notes |
|---|---|---|
| Lockscreen media integration (Nuxel icons/media-idle-guard) | PARTIAL | `nuxel-media-idle-guard` logged “display timeout inhibited for org.mpris.MediaPlayer2.NuxelBookPlayer”; interactive lockscreen widgets NOT TESTED |
| Hardware media keys | NOT TESTED | key path owned by `nuxel-button-manager`, which was cycling independently during testing (see note below); MPRIS is the contract |
| Bluetooth audio route | BLOCKED (current device state) | `bluetooth.service` inactive; no headset available |
| USB-C / 3.5 mm headphone switch | NOT TESTED | needs physical plugging |
| Telephone call interruption | NOT TESTED | watcher implemented; live call required |
| Suspend/resume rewind | NOT TESTED | logind watcher implemented; real suspend not exercised |
| Shake-to-extend sleep timer | BLOCKED | no verified motion-sensor interface used by this app |
| DLNA/UPnP casting | NOT TESTED | SSDP discovery + token HTTP server implemented; no renderer on test LAN |
| Chromecast | BLOCKED | no maintained native protocol client integrated; documented limitation |
| AirPlay | BLOCKED | no system component available; documented limitation |
| Flatpak build | BLOCKED | `flatpak-builder`/GNOME SDK not installed on device; manifest validated |
| Native Nuxel package (launcher entry) | PASS (registry) | entry committed; live `/etc` registry not modified (admin step) |
| Optional AI adapter | NOT TESTED / disabled | no backend; controls only when explicitly configured |
| Smart AudioBook Player automatic import | BLOCKED | no verified sidecar fixture; manual migration PASS |
| Opus conversion | PARTIAL | GStreamer/ffmpeg pipeline implemented; no full-book conversion run |
| Screen-off battery / endurance | NOT TESTED | requires multi-hour soak |

## Feature-by-specification notes

- **Formats**: MP3, M4B/M4A/MP4, AAC, OGG, Opus, FLAC, WAV, AIFF decode through
  the installed GStreamer plugins; WMA/AC3/MKV include variants via
  `gstreamer1-plugins-bad/ugly/libav` where present.
- **Conversion** is lossy and labelled as such; originals are never touched.
- **Online metadata** uses the same user-initiated flow with providers gated by
  settings; no automatic calls.

## Device observations during testing (non-blocking, pre-existing)

- `nuxel-button-manager.service` repeatedly exited (status 0) and hit its
  start-limit during the test window (observed from 11:17, before the Book
  Player package reinstall at 11:22; it had also cycled at 11:17:37 while only a
  test player was running). After `systemctl reset-failed` it starts and stays
  active. Nuxel Book Player does not modify that unit; the cycling is recorded
  here so it is not attributed to this application. Hardware media keys remain
  NOT TESTED.
- The compositor's screencopy path delivered no frames during testing
  (`zwlr_screencopy` failures, 0×0 `ext_image_copy_capture` sessions), so UI
  verification was structural/live rather than screenshot-based.

## Live audio finalization (1.0.1, 2026-12-07, S10+)

| Requirement | Status | Evidence |
|---|---|---|
| Real library import | PARTIAL | archive truncated; target book extracted complete (6 chapters) |
| First open of unindexed book | PASS | regression test + device open |
| Opening indexed book / spaces / apostrophes | PASS | regression tests |
| Multiple books and roots registered together | PASS | regression tests |
| Cancelled/inaccessible scan never marks missing | PASS | regression tests |
| Changed file re-probed; unchanged not re-probed | PASS | regression tests |
| Embedded chapters survive partial rescan | PASS | regression test |
| CLI finite-number validation | PASS | regression tests + live forward |
| Playback commands never target previous book | PASS | regression tests |
| Overlapping call/suspend/output interruptions | PASS (simulated) | controller tests; real call NOT TESTED |
| Telephony via `nl.nuxel.Radio1` | PASS (contract) / NOT TESTED (live call) | `GetCalls` shape verified on device |
| Decoding real MP3 chapters | PASS | 7 chapters probed (~9.8 h) |
| Stream on `S10+ speaker (RDMA1)` sink | PASS (software route) | PipeWire link app→sink active, sink unmuted 80 % |
| Audible through the physical speaker | NOT TESTED | requires owner listening |
| MPRIS controls / metadata | PASS | play/pause/seek/rate verified |
| Checkpoint across chapter and restart | PASS | file 2 @ 792.5 s restored |
| UI frozen after chapter change | FIXED / PASS | deadlock root-caused (GDB) and re-tested |
| Home drawer entry + original icon | PASS | registry entry, icon asset served (HTTP 200) |
| 3.5 mm / USB-C / Bluetooth routes | NOT TESTED | accessories not connected |
| Suspend / reboot-dependent persistence | NOT TESTED | forbidden during the WebKitGTK build |
| Nuxel Amp coexistence | PARTIAL | separate IDs/MPRIS, session-user launch fix; full Amp pass not run |
| Endurance 30 min | NOT TESTED | deferred to protect the WebKitGTK build |

### Follow-up (same day, after real-library testing)

| Requirement | Status | Evidence |
|---|---|---|
| App stays responsive during playback | PASS | GApplication replies and MPRIS queries answered while streaming |
| Pause holds position / resume advances | PASS | position unchanged after 3 s paused |
| Seek +/- within chapter | PASS | +60 s seek verified |
| Native PipeWire sink (no Pulse dependency) | PASS | stream linked to speaker sink, `pipewiresink` |
| Single player instance from Home | PASS | second supervisor launch exits |
| Note | — | instrumented test runs inside the live app proved unsafe; the in-app diagnostic now runs detached |
