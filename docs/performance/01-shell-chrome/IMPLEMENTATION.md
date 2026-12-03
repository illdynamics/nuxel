# Implementation (partial)

Initial code commit: `e381abd6316c4899789c8a63aedecb71b01c329d`.

- Home index uses an inert browser navigation template, cloned only without the native host message handler.
- navigation.js no longer polls navdock-state or interprets NAV_DOCK_READY/HIDE; native-mode code removes cached DOM navigation and binds no buttons.
- CSS no longer has pending ownership and native-OSK-based navigation suppression rules. A stable native ownership selector remains for stale HTML protection and browser-only immersive affordance.
- Service worker namespace and changed CSS/JS URLs are versioned.
- Supervisor uses flock instead of PID-file check; workers close descriptor 9, wait on actual children and forward graceful TERM; bounded pgrep waits no longer authorize duplicate launches.
- Native renderers take exclusive nonblocking CLOEXEC locks before unlinking logs/FIFOs or connecting Wayland.
- No edits to status icon artwork, Quick Settings policy, networking, telephony/audio, app business logic, lock enforcement, kernel, partitions or recovery.

Not a complete implementation; no claim that code compiles on target or that native topbar parity has been achieved.
