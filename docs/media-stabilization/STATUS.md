# OPERATION MEDIA PENGUIN — stabilization status (Book Player)

Branch: `cs/bookplayer-live-audio-finalization` (PR #110, open)
Device: Samsung Galaxy S10+ (Nuxel, Fedora aarch64), reachable as `root@10.11.12.99`.

## Protection baseline (WebKitGTK build from the ButterSmooth mission)

| | start of session | last check |
|---|---|---|
| boot id | `7633c4dd-9036-48e8-9ff7-01be7b2d9cc3` | same |
| uptime | 28 816 s | 31 850 s (continuous) |
| ninja | pid 684494, `nice -n 10 ninja -C /work/perf18s/webkit-source/build-gtk4 -j 2` | same pid, progressed WebCore → WebKit (`UnifiedSource-Shared-23`) |
| log | `/work/perf18s/webkit-source/build-gtk4.log`, `.ninja_log` | progressed |
| memory | ~4.0 GB avail | ~4.7 GB avail |
| OOM | 0 | 0 |
| reboot / suspend / shared-service restart | none | none |

One transient SSH outage (~3 min) happened during a heavy compile phase;
reconnect showed the identical boot id, uptime and build leader, i.e. no reboot.
No shared service, compositor, D-Bus or audio daemon was restarted.

## Root cause — "Book Player hangs when launched" (fixed)

The app launched with `Gio.ApplicationFlags.HANDLES_COMMAND_LINE` and overrode
`do_handle_local_options`; its override returned `0` ("handled") for a bare
launch. On this GIO/PyGObject build that path runs
`command-line → handle-local-options → activate` **before** the app registers
its session-bus name. The override's early `self._raise()` hit
`g_application_activate: assertion is_registered failed`, the GLib loop had
nothing to iterate and the process exited 0 — no window, no activation (the
exact hang the owner reported; reproduced live with D-Bus + trace evidence).

Fix (`application.py`):
- the window app runs `Gio.ApplicationFlags.NON_UNIQUE | HANDLES_OPEN` and
  registers itself in `do_startup()` *before* `Adw.Application.do_startup()`;
- one window per user via `single_instance.py`: a per-user `flock` lock file
  and the `org.nuxel.BookPlayer.Control` D-Bus relay — a second launch relays
  `Command(argv)` to the running window and exits (no duplicate instances);
- MPRIS, interrupt watchers and playback restore start from idle calls after
  the window is presented; a 6 s watchdog surfaces a visible error dialog
  instead of a silent blank launch;
- the toplevel reports WM class `org.nuxel.BookPlayer`.

Verified live (launcher path, startup trace): `startup 0.005 s → activate
0.136 s → session_built 0.383 s → present 0.386 s → mapped 0.8 s`; a second
launch relays and the window is raised.

## Mobile layout (fixed)

Measured on the device: `GdkWaylandMonitor` geometry **360 × 760**, scale 2
(physical 720×1520). The 1.0.1 window minimum was **617 dp** — wider than the
panel. Causes found by walking the widget tree live:
1. `Adw.HeaderBar` added its packed button cluster to the minimum;
2. `Gtk.MenuButton` menu templates (popover menus) were measured into the
   minimum (e.g. a 490 dp quick-action menu);
3. label buttons (library filter tabs such as "STARTED", and the
   Chapter/File/Book switch) report their natural text width as a minimum;
4. `Gtk.ProgressBar` text imposed a 152 dp minimum;
5. the hidden desktop layout still contributed its 597 dp header.

Fixes: text-only phone header; a mobile toolbar (menu/title/search/settings)
with a zero-measured menu anchor; Library/Player bottom navigation; tabs and
the seek-mode switch drawn as fixed-size segments in a non-measured overlay;
shrinkable progress bars; the desktop shell is built lazily only when the window
is wider than 720 dp; `_pin_mobile_size()` pins the toplevel to the panel.
Result (live trace): window **360×760**, preferred minimum **360×760**.

## MPRIS / lockscreen (fixed in Book Player)

- `Position`, `mpris:length`, `Seeked`, `SetPosition` are per *chapter track*
  (the item being played); the chapter title is part of the metadata and the
  cover uses `mpris:artUrl = file://…`;
- `PropertiesChanged` is emitted only for real changes and no longer includes
  the dead `Position` property; `Seeked` is emitted after user seeks;
- identities are distinct and stable: `org.mpris.MediaPlayer2.NuxelBookPlayer`
  (Book Player) and `org.mpris.MediaPlayer2.NuxelAmp` (Amp).

## Tests

`apps/nuxel-book-player/tests/` — **119 tests pass** on the device
(aarch64, Python 3.14 + PyGObject), including new suites `test_startup.py`
(launch contract, single-instance relay, lock exclusivity, forwarded CLI
dispatch), `test_mpris.py` (track-relative position/length, SetPosition
validation, PropertiesChanged rules) and `test_layout.py` (the minimum-width
regressions above).

## Amp root cause (reproduced, fix pending live verification)

`MPRIS Player.Play`/`OpenUri` on the running Amp (pid 746045, listening on the
session bus) stops answering; a captured stack shows the GTK main thread
blocked synchronously inside
`gust_element_set_state → autoaudiosink → pulsesink → gst_audio_ring_buffer_activate`
waiting on a mutex.  Book Player's engine documents and avoids exactly this
pulse client deadlock on this image (it uses a native PipeWire sink instead).
Amp's `Engine` hardcodes `playbin3` with no sink choice and calls
`set_state(PLAYING)` from D-Bus/UI callbacks on the main loop.  Newer
standalone engine runs on the same image do reach PLAYING, so the target is the
app/engine wiring (sink selection + state change off the GTK main loop).  This
has not been deployed: the fix needs to replace the live Amp engine, which is
blocked while the WebKitGTK build (machine-wide sink) is running.

## Not completed (blocked by mission guardrails / inputs)

- **Amp playback + lockscreen**: the running Amp instance starts *Stopped* with
  `mpris:length 0` for the file. Amp's own `Gtk.ApplicationInhibitFlags.SUSPEND`
  calls are abandoned by GIO on this kernel session, and isolating the engine
  needs either an audio-sink swap in the live process or a second GStreamer
  singleton — not safe next to a machine-wide sink while the build is running.
  The CodeSeeq agent also recorded that it was already mid-work on that process.
  **Not deployed.**
- **Lockscreen widget live deployment**: the running Home PWA lives in the
  WebKit surface owned by the protected build; reloading it needs the graphical
  session, which is forbidden. Source work is documented, not deployed.
- **Audiobook "Hacker's Revolution"** does not exist on the device
  (`/home/nuxel/Audiobooks` contains only "No Place to Hide - Glenn Greenwald").
- Screenshots: `grim` reports "no supported format found" on this compositor
  build (screencopy unavailable).  GSK WidgetPaintable / CairoRenderer snapshot
  attempts produced empty or black frames on this build (see
  `apps/nuxel-book-player/tests/visual/snapshot_hook.py`); the layout evidence
  used instead is the live geometry trace (window and minimum 360×760) and the
  widget-tree minima above.  Real screenshots require a working screencopy or
  the owner's eyes on the device.
- Physical audible confirmation and physical lock/unlock require the owner.

The live phone was left with the pristine 1.0.1 Book Player running (original
files restored, byte-identical) and untouched shared services.
