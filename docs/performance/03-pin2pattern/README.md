# PERF-03 — no guessed PIN at startup

Base: c2f81b11ba3a0a4e9662e112617ac99f821cb82c (main, PERF-02 merged, v0.9.12-beta).

## Cause
On transport failure the auth surface fabricated a PIN presentation, then the 3-second reconciler repainted the configured pattern. The same reconciler unconditionally reverted a user-selected PIN fallback. Multiple status paths (show, refresh, periodic reconciliation) could race and reset the panel.

## Change
- Unknown mode is a neutral existing lockhead, with no credential panel or direct swipe route. Only a successful security status with a supported mode and boolean locked flag determines the method. No new overlay or CSS mask.
- One active mode observation; boot, wake and periodic refresh share it. A tap/swipe before status is known queues panel opening, not authentication. Confirmed swipe mode requires a fresh gesture.
- Reconcile throughout the locked lifecycle, even with no visible credential panel; stop on hide. Ignore replies from older lockscreen generations and replies arriving during credential entry/submission or fingerprint matching.
- Explicit PIN fallback persists while selected and supported; cancel restores the primary surface. Same-mode refresh does not erase input. No credential provider, security policy, native transport, networking or chrome changes.
- Home static cache and script URLs bumped. The existing lockhead hint is neutral before JavaScript runs.
- Read-only mode observations have a 12-second deadline and abort on hide; cancellation is scoped to security/status, never credential submissions. Skip known-mode polls while the display is off.

## Verification
JS parse: lockscreen-auth.js, lockscreen.js, security-lock.js and sw.js passed; manifest parsed. New deterministic fixture: 23 assertions passed against candidate source (auth, lockhead callbacks, status cancellation; not a real WebKit device). Run node tests/perf03/test_mode_startup.js, existing jsdom lockscreen suites, PERF-02 tests and the phone acceptance gate. Real cold boot, lockhead touch, pattern, PIN fallback, PIN-only, swipe, fingerprint if supported, radio/audio, and rollback remain unverified. The fixture covers a hung mode observation and cancellation; prolonged bridge failure remains fail-closed. Never manufacture a mode or change the credential store to recover.
