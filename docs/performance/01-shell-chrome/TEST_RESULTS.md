# Verification

Executed against exact initial commit source using isolated JavaScript mocks:
- PASS native template: no clone/insertion; template removed; native ownership class set.
- PASS browser template: one clone/insertion, no native class.
- PASS native navigation constructor: removes old DOM element, zero button bindings, zero status reads/intervals.
- PASS browser navigation constructor: preserves element, binds handlers, zero status reads/intervals.
- PASS service worker JavaScript parsing.

These are isolated mock tests, not browser/Wayland/handset tests. Reproducible Node test added at tests/performance/01-shell-chrome/test_navigation.js. Target Wayland concurrency, target C/GTK builds, existing source-contract suites, full security regressions, rootfs and GPU builds, live upgrade/rollback, and physical acceptance: NOT_RUN. Full git clone was blocked by sandbox network/DNS, and target Wayland/Pango build dependencies were unavailable. Do not interpret absence of tests as PASS.

Local Linux fixture validation: exact supervisor source blob `6af3aaf9e92d33ae5b183eceee2f9c02e0a9eb21` was reconstructed and verified with `git hash-object`, then `sh -n` passed. `python3 tests/performance/01-shell-chrome/test_supervisor.py <path-to-supervisor>` passed using disposable path-redirection and compiled process stubs: simultaneous acquisition, stale owner pointing at a live unrelated PID, one instance of each stub, renderer respawn, graceful TERM/direct-child reaping, no inherited FD 9, and lock release. This is not a real compositor, target renderer, SIGKILL recovery or device test. The committed JS test also passed via an isolated V8 harness with injected file/assert adapters; run it with Node in a real checkout.
