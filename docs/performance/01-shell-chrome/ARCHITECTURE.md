# Architecture (PERF-01, v0.9.10-beta)

Canonical model flow:

```text
Existing system providers  ->  canonical status model (/run/nuxel/statusbar-model.json)
        ->  native nuxel-statusbar (sole native topbar renderer)
Authoritative security provider -> /run/nuxel/security/lock-state.json
        -> native topbar + navdock + Home + lock enforcement (fail-closed)
```

- The handset host message-handler capability fixes native navigation ownership
  for the page lifetime (not UA / OSK / lock state / FIFO / visibility).
- The browser navigation template is only instantiated in desktop/VM mode; cached
  pre-PERF-01 HTML is removed.
- The supervisor holds a lifetime-held `flock`; workers close FD 9 before exec and
  record their actual renderer child PID into `/proc`-corroborated pidfiles.
- Native renderers hold CLOEXEC locks before logs/FIFOs/Wayland.

Topbar is still hybrid on the Home surface: Home DOM model/presentation renders
while Home is foreground; the native bar now carries Bluetooth/sound/USB icon
parity with the exact Home design tokens, but has not yet been made the sole Home
renderer. That final consolidation, plus shared geometry and an authoritative
foreground visibility state machine, remain the outstanding RC01/RC07/RC08 work
for FULLY_COMPLETE.
