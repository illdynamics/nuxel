# PERF09 — JavaScript / GTK rendering efficiency

Baseline: 5f120dd7faf204a3fa009c42d13b71556fa8dd46 (main, PERF08 release evidence, v0.9.18-beta).

## Surgical changes
- Home: remove duplicate widget render calls on the normal grid path in reset, full refresh and drag edge page transition; retain explicit fallback for missing grid or open drawer. Widget content refresh on notes/calendar/storage events remains unchanged. Each duplicate call previously cleared/recreated the widget layer contents and could initiate another Calendar bridge request.
- Grid placement: compare each inline grid coordinate before writing it. No geometry, drag threshold, style policy or layout model changes.
- App search: scan the same two maps in insertion order, sort only matches once (same relevance/name ordering; stable equal-name ties), reuse the name match; compile a single escaped global highlight expression per nonempty result render.
- GTK Messages: suppress only the picker-render callback during programmatic clear, then explicitly refresh once. Typing still triggers the existing changed signal. No recipient normalization, SMS transport, send permission, D-Bus, poll cadence, or modem changes.
- Service worker and manifest cache epochs are identical (`v0918-perf09-jsgtk01`).
- Release: deployed and validated on the physical S10+, whole-repo version lockstep to `v0.9.19-beta` (see FINAL_REPORT.md).

## Audit decisions
The latest PERF08 report documents a software compositor/capture bottleneck and no proven touch-scroll improvement from discrete drawer toggles. Do not equate operation-count reductions with measured CPU improvement. Existing native GTK common topbar has unconditional draws but is not instantiated by current single-chrome phone apps; do not resurrect or optimize obsolete surfaces. GTK host focus/repaint/zoom/watchdog sequencing is correctness-sensitive; retained. Native statusbar/navdock, lock/auth, networking status/event paths, app launch permissions, systemd, radio/audio, kernel, DTB, GPU and Nuxel Amp unchanged. Polling policy deferred to PERF10. No aggressive compositor or frame-rate changes.

## Offline and live gates
Run node --check on modified JS and node tests/perf09/test_js_gtk_hotpath.js plus PERF02/03/07/08, existing widget, drawer, desktop, QS and status tests. The GTK assertion is source-only; build Messages using canonical native build scripts and installed GTK4/libadwaita/json-glib dependencies. Verify recipient picker open/reopen after nonempty input, typed contact search, valid typed number, selected recipient, cancellation and send gating before owner-authorized SMS. Keep native executable rollback and only replace the Messages binary, no mass reinstall.
Benchmark the same Home refresh/page transitions (with and without widgets), search strings and Messages picker sequence on baseline and candidate: at least five repetitions, CPU ticks per action and frame/input latency p50/p95 when available. Compare idle and boot as regression checks, not expected gains. Verify served cache/hash parity, app drawer, Home/settings, lock pattern and PIN fallback (owner), Wi-Fi and LTE independently with actual traffic, SIM, SMS RX/TX and voice (owner), audio, no new failed units, normal reboot and rollback path. Never mark owner-gated tests passed without evidence. Do not modify boot partitions or recovery. Report in FINAL_REPORT.md.
