# PWN FINGER BREAKTHROUGH — route matrix

## Status summary (2026-12-14)

| Route | Hypothesis | Blocking dep | Evidence | Status |
| ----- | ---------- | ------------ | -------- | ------ |
| A native glibc | Reimplement libteecl+tzdaemon+tzts_daemon in glibc vs GPL wire ABI | full TEECS semantics (session-id, SCM_RIGHTS fd-pass, crypto-clk) | ABI headers on-device; probe proves transport | OPEN (unblocked at ABI level) |
| B minimal Bionic | Run original vendor daemons in isolated Bionic compat | Bionic libc+linker; liblog; property shim | deps enumerated (tiny); binaries recovered byte-stable | OPEN (priority) |
| C Linux phone ports | Reuse Ubuntu Touch/Halium/Droidian work | exact-device working impl vs compat table | UBports beyond2lte "working" claim, Halium-10; gang111 negative result | REFERENCE only |
| D isolated biometric runtime | Fuller isolated vendor-service env | container lifecycle + authorization + storage compat | not started | DEFERRED (fallback) |
| E working ref -> native | migrate after B/A works | (follows) | n/a | QUEUED after Stage1 |
| F Samsung assistance | owner already contacted | external SDK/contract | intake prepared, unsent | PASSIVE wait |

## Decision

Stage 1 = Route B (working reference). Smallest legitimate compatibility
exception, isolated to the fingerprint/trusted-storage subsystem, preserves the
original Samsung-signed secure chain. Stage 2 = Route A/E (native migration),
the destination architecture. Route C provides comparison/negative evidence and
portable-license leads; Route D is fallback if B's dependency surface grows.

## Gate tracking (from breakthrough dossier G0..G8)

| Gate | Meaning | State |
| ---- | ------- | ----- |
| G0 baseline | device/kernel/secure-OS reconciled, connectivity preserved | PASS (boot cc2d508c, kernel 4.14.253-g737..., S-OS 3.1.0.0) |
| G0b init order | storage-before-driver ordering reconciled | PASS (teegris_v3.rc: tzdaemon Ready -> tzts_daemon) |
| G1 supplier/contract | native storage contract OR vendor-provided | PARTIAL (ABI recovered from GPL + binaries, not a Samsung grant) |
| G2 isolated qualification | synthetic fixtures, no live store | OPEN |
| G3 deployment | owner-approved isolated rollback-safe deploy | PENDING |
| G4 storage readiness | live readiness observation, data preserved | BLOCKED (no service running yet) |
| G5 fingerprint TA | accepted signed TA + authorized client | BLOCKED |
| G6 broker | private epoch-bound result channel | PENDING (scaffolding exists) |
| G7 physical | real enroll + 10 unlocks + negatives | BLOCKED |
| G8 persistence | separate approved reboot, PIN-first | PENDING |

## Exact remaining blockers (honest)

1. Bionic runtime for original daemons (or glibc reimplementation) — engineering,
   not external. NOTE: initialization order is now resolved — storage relay
   (tzdaemon) starts FIRST, secure-driver loader (tzts_daemon) SECOND, per the
   version-matched teegris_v3.rc. Do not invert.
2. TEECS session-id/fd-pass semantics for tzdaemon<->libteecl (visible in
   libiwt/libteecl, must be exercised not guessed).
3. Secure-World acceptance of the loaded driver TAs under the Nuxel userspace
   (signature is Samsung's; loader identity/ordering must match stock).
4. Fingerprint TA session acceptance + trusted enrollment issuer (follows G4).
5. Physical enrollment + unlock (owner action; cannot be fabricated).
