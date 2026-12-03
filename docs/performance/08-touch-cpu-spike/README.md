# PERF08 — Touch/Home CPU spike: source audit and acceptance gate

Baseline: 2f1facf3be2689b00d33c9cbca5fd91162a74084 (PERF07 final report, v0.9.17-beta).

## Evidence and scope

Historical A50 measured phoc 31.4%, WebKitWebProcess 28.5%, nuxel-wl-fb 21.4%, host 5.0% of one core in a screen-on locked/idle sample. These are historical, not current touch samples. The later 15-idle-fps.conf records 30 FPS candidate p95 49–51 ms, so the active 20 FPS target is retained. The a67 framebuffer source already includes NEON conversion and row comparison. Do not infer the deployed binary from a source path alone.

The launcher previously registered the identical scroll guard on both document and grid capture; grid-descendant events reached both. Retain the document listener, its passive capture semantics, and 650 ms click suppression. On a drag the live tile bounds were read twice; reuse the first rect within the same event, with a fallback for callers without bounds. Folder-target styling is outline/shadow only. No drag thresholds, dwell timers, capture, cancellation, app launching, swipe or lock decisions change.

Scroll indicators already coalesced events into one animation frame. Now geometry is collected once before writes on either axis and unchanged styles/visibility are not rewritten. Existing formulas, 1px appearance and 1400ms hide remain. Expired indicators cannot reappear due to a delayed frame/resize; a new scroll re-arms them. The service worker cache epoch changes to ship the matching JS, not to change any fetch strategy.

Not changed: native input bridge, dual pointer/touch fallback (required for WebKit pointercancel), the 250ms drawer-opening guard, app frame diagnostics, lockscreen/auth, navdock, radio, Wi-Fi, Bluetooth, audio, kernel, systemd, FPS, GPU and power policy. No device performance claim without profiling. The likely dominant remaining cost is the software compositor/capture/scanout path; defer to a dedicated measured renderer mission.

## Validation

Run node tests/perf08/test_touch_hotpath.js and node tests/pwnage62000/test_drawer_gesture.js; run node --check on the three changed JS files. Run PERF02/03/07 and edge-panel, desktop drag/drawer tests available in the checkout. Tests use mock DOM and cannot prove real WebKit timing; do not mark live acceptance passed based on them.

Before deploying, record git baseline, installed hashes, active units, systemd failures, display bridge timing, radio/registration, routing and Wi-Fi, lock state without credential material. Use repository deployment tooling and back up exact installed files/cache epoch. Stage only the changed Home files; ensure the new cache takes control with the lockscreen intact. No kernel, boot image, systemd or modem changes. Keep SSH and rollback ready. Compare 3–5 repetitions each of idle, tapping, drawer open/scroll/close, Home/back/recents, page swipe, and optional drag; measure per-process CPU time deltas normalized to one core, frame p50/p95, event-to-visible feedback if measured, thermal state, and failed units. Compare the same gestures, brightness, resolution, refresh cap and network state. Never log credentials, PIN digits, or pattern paths.

Owner acceptance: pattern and PIN fallback, wrong credential rejection, screen-off/wake, boot unlock, locked app denial, native/Flatpak/PWA launch, touch/long-press/scroll without accidental activation, edge panel and QS, Phone/Messages/Contacts, SMS TX/RX, cellular data with Wi-Fi off, Wi-Fi with cellular separately verified, hotspot, calls and audio. No emergency test calls. If regression, restore the original files atomically, use a fresh rollback cache epoch if required, verify hashes and repeat checks. Do not reboot into recovery; a TWRP return is failure. Reboot only after live UI and networking pass and recovery is available.

Status: source change and regression test supplied; actual device profiling and validation pending. No claim that root cause of all CPU spikes is resolved.
