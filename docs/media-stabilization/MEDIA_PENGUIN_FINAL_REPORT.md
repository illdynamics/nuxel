# Media Penguin — final stabilization report (2026-12-08)

Branch: `cs/media-penguin-final-stabilization` (from
`cs/bookplayer-live-audio-finalization`, PR #110 worktree
`/Users/wicked/x/nuxel-bookplayer`).

## Protected build check

There was **no WebKitGTK compilation running** when this session started. The
only active build was `/work/bench20261208` (GFXBench, another session); it was
never touched, no service was restarted and the phone was not rebooted or
suspended by this work. Only the two media application processes (transient
`systemd-run` units) were restarted. Boot id `00eeda9f-…` for the whole session;
uptime monotonic.

## Root causes found (live, S10+)

1. **Silent playback (both apps).** The DSP chain ended in
   `audiodynamic mode=1` (soft-knee "limiter"). On this GStreamer 1.26 image
   that element writes **digital silence**: MPRIS reported Playing and the
   position advanced, but the speaker received nothing. Measured on the
   speaker monitor (`PipeWire` `alsa_output.hw_0_1.monitor`) with a minimal
   pipeline: `mode=1` -> peak 0; `mode=0` (ratio 4, threshold 0.30) -> peak
   4095. Both engines now use the passing settings.
2. **Synced sink starved at start.** `pipewiresink` with `sync=True` can preroll
   "successfully" and then stay silent while the RDMA1 path warms. The Book
   Player now renders unsynchronised (position is tracked from monotonic time
   anyway).
3. **Amp in-chain `spectrum` element** stalled sink caps negotiation; removed
   (visualisation uses the PCM tap).
4. **Amp dead Play / duplicate queue.** Opening
   `/home/nuxel/Music/id-skankout338-2026-10-23.mp3` appended a duplicate queue
   entry that was never started; `play()` did nothing when a track was
   "loaded" but stopped. Both fixed (select-and-play existing entries; rebuild a
   torn-down pipeline).
5. **Book Player launch hang.** The single-instance control name was acquired
   *after* `GApplication.run()` started, so `startup()` pre-registered an app
   whose loop was not running and `run()` returned without `activate()` (no
   window). The control name is now owned before `run()`; forwarded commands are
   marshalled onto the main loop.
6. **Layout criticals / "stretched" UI.** Manual `set_parent()` on
   `Gtk.PopoverMenu`s raised `gtk_widget_set_parent` criticals plus "Child name
   'phone' not found in GtkStack", aborting layout passes. Removed. The phone
   shell is built once (no re-adding), `LibraryPane.set_view()` is no longer
   overwritten with layout names, and the build-lazy desktop shell is untouched
   on phones.

## Mobile-first Book Player

Measured live at the real logical viewport **360×760** (scale 2):

| element | allocation (dp) |
|---|---|
| cover | 336 × 246 |
| title + author + remaining | 336 × ~107 |
| chapter prev / title / next | 336 × 34 |
| summary (book % · remaining · seek mode · speed) | 336 × 18 |
| seek bar + times | 336 × 54 |
| speed / sleep pills | 336 × 34 |
| pinned transport (prev, −skip, play, +skip, next) | 360 × 66 |
| bottom navigation | 360 × 34 |

The content **fits without scrolling** at 360×760; the transport is pinned and
its buttons are 48–64 dp. A landscape split (cover beside metadata) replaces the
tall cover on short viewports. Screenshots: `/tmp/final-bp.png` (player) and
`/tmp/final-amp2.png` (Amp) captured live with `grim`.

## Verified live (speaker monitor, built-in speaker)

- Book Player ("No Place to Hide"): Playing, position advancing, peak
  4094–4095 sustained; Pause -> peak 0; Play -> peak 4095.
- Amp (`id-skankout338-2026-10-23.mp3`): Playing, peak rising 4 -> 511 (quiet
  intro) before the paused state; later runs 4092–4095; Pause/Play round-trip OK.
- MPRIS: both names present, all required methods/properties, distinct stable
  identities; a reference lock-screen card selects the playing app, switches
  when the other starts, never dispatches controls to the wrong player.

**Audible confirmation is the owner's call**: tap the screen four times while
the current playback runs to confirm sound reached the speaker.

## Calls (Flatpak, Flathub)

`org.gnome.Calls` **51.1** installed from Flathub (GNOME Platform 50 runtime
already present), exported, registered in the canonical launcher registry
(`pwa/nuxel-common/app-registry.json`, `docked: true`), the PWA launcher
(`pwa/nuxel-home/js/apps.js`), with bridge
`services/nuxel-s10/bin/nuxel-flatpak-calls` and desktop entry
`shell/config/org.gnome.Calls.desktop`. No "unauthorized" error: the install was
performed on the live phone. Its GUI needs the session display (a test launch
from an SSH-only shell logged "Failed to open display"; the launcher passes
`WAYLAND_DISPLAY=wayland-0`).

## Tests

- Book Player: **130 passed** on the device (Python 3.14, PyGObject 3.54.3),
  including `tests/test_media_root_causes.py`.
- Amp: **11 passed** on the device, including
  `tests/test_media_regressions.py`.

## Blockers / limits (honest)

- The monitor capture used here proves signal exists on the speaker stream; it
  cannot prove the speaker cone moved — physical confirmation is the owner's.
- A lock/unlock cycle was not performed (the compositor session is protected and
  the phone was not to be locked/suspended by this agent). MPRIS + active-player
  selection were verified end-to-end instead.
- `tools/s10plus/a33/verify-app-registry.py` fails on `KeyError: 'entry'` for
  PWA entries on the pristine branch too (pre-existing, not introduced here).
- `GH_TOKEN` was unavailable in this environment; the commit is on the feature
  branch, push/PR update pending credentials.
