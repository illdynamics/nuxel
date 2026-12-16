# PWN FINGER — physical acceptance and deployment gate

2026-12-14. Reviewed baseline `cf87af792259a30bcb7b4424fd5a75e1db2d052e` (draft PR #134, targeting cs/pwn-finger-final). This is an offline test handoff, not a deployment or authorization to mutate trusted storage.

## Evidence reconciliation

The live reference runtime evidence at evidence/pwn-finger-breakthrough/20261214-bionic-compat-runtime-live.md supersedes the earlier "storage not ready" and "session not established" historical records **for the tested compatibility configuration only**. Native glibc session-open result 0, origin 4, with matching Secure World open/version/close trace (5.1.0.2); original storage daemon reported initial readiness and original driver loader reported four loads. Neither result proves acquisition, enrollment authorization, matching, or sustained storage integrity. The reference runtime is not a wholly native userspace implementation. The full runtime provisioning/supervision and biometric backend are not present in the branch as an integrated product. Historical diagnostic output is not an authentication input.

## Release-blocking observations

- The committed propcore.c is a diagnostic stub: one read per connection, unconditional success for any positive read, no peer authorization, no demonstrated coherent property-area reads, property values logged, and a hard-coded socket unlink. It is not a verified Android property service. Do not rely on its ACKs, readiness strings or logs as authority. Retain the prototype as historical evidence only; use a legitimate, qualified property service/runtime with correct access controls and semantics before enabling any biometric operations.
- A chroot sharing host /dev, /proc, /sys and other mounts is not a security sandbox. Audit actual mount propagation, device and socket exposure, permissions, service identities, residual test processes, and cleanup. Read-only EFS does not isolate secure-world state, and filesystem snapshots do not establish secure counter rollback. Do not repeat exploratory live experiments or mutate credential storage.
- The experimental native client does not yet support all operation parameters or cancellation. Use an authorized vendor client or documented compatible interface; do not infer that a successful session open is permission for enrollment commands. Do not send guessed privileged commands or bypass client identity, trusted enrollment, or result validation.
- The production provider still fails closed, correctly. No enablement based on process presence, property strings, a successful session open, or a test double. Keep independent PIN fallback and public result-injection denial.

## Test matrix (all biometric rows pending unless fresh evidence is recorded)

| Gate | Required proof | Negative or recovery proof |
|---|---|---|
| A: reproduce baseline | pinned firmware provenance; boot identity; bounded service health; exact deployed source hashes | missing component, runtime failure stays unavailable |
| B: deployment isolation | qualified service lifecycle and access controls; documented storage safety/recovery; owner approval | unauthorized local client rejected; bounded cleanup; network and PIN preserved |
| C: legitimate client interface | supported non-mutating diagnostic succeeds through authorized backend | malformed/unsupported response fails closed; no speculative live commands |
| D: enrollment readiness | genuine supported enrollment authorization; cancel/timeout; non-unlocking verification path | absent, invalid or expired authorization rejected; test fixtures stay offline |
| E: owner enrollment | foreground Settings > Security > Fingerprint; actual owner touches; secure completion and slot confirmation | cancel, no finger, no simulated progress; no protected data exported |
| F: first match | genuine non-unlocking verification, tied to current request | unenrolled finger, no finger, cancellation, stale result rejected |
| G: first unlock | normal screen lock, current-session authorized match, owner physically touches | 60-second timeout, private normal PIN recovery, no injected result |
| H: repeatability | ten consecutive genuine unlocks; authorized deletion of test enrollment and re-enrollment | backend unavailable/crash, PIN independent, stale/replay rejection |
| I: sustained operation | suspend/resume, service health, latency, RAM/CPU/idle power, network continuity | no unrelated regression; cleanup and fail-closed recovery |
| J: reboot persistence | separate explicit owner approval, alternate connectivity and tested recovery; PIN first | cold boot unavailable backend retains PIN; no flash unless separately justified |

## Offline preflight

Use the repository release-preflight workflow for exact C compile and regression invocations. Run Python fingerprint, PIN and lock-state suites; A80/A84; browser tests; native C lifecycle, ABI, rejection, shared-memory lifetime and relay fixture tests with strict warnings and sanitizers on Linux. No CI test may open TEE hardware or become an unlock authority. Use mock data exclusively. Verify the current branch's CI run, not the previous commit's result.

## Evidence per gate

Record commit, boot ID (local sanitized evidence), monotonic elapsed time, backend implementation/version, tested gate, pass/fail/pending, authoritative observation, negative case, recovery result and network/PIN continuity. Report diagnostics and authentication separately. Never record raw credentials, authentication tokens, biometric material, storage contents or proprietary binaries. Do not capture private PIN requests. Record owner confirmation of physical tests without identifying biometric data.

## Definition of done

First physical enrollment, non-unlocking match and actual lockscreen unlock are separate milestones. Full functionality requires the acceptance matrix and secure failure behavior; a successful TA session is not the definition of done. Stop unsafe device actions when a specific approval, legitimate external interface or recovery prerequisite is missing; continue independent offline tasks. Preserve draft PR #134 and parent PR #130; no main merge, version bump or release.

## Update — 2026-12-14 (night)

### Physical acceptance gate: now precision-pinned

The previously-vague "Gatekeeper dependency" is resolved with verbatim
Secure-World evidence (see 20261214-enrollment-authorization-gate.md): the
FINGERPRINT TA mints/verifies a 69-byte `hw_auth_token_t` via the GATEKE driver
(`dev://gatekeeper_driver`, `GetKey`, `CreateAuthToken`,
`IntegrityCheckAuthToken HMAC Fail!!`, `memcmp not match`). No normal-world
forgery path exists.

Therefore gate D ("enrollment readiness") and every biometric row remain PENDING
until a legitimate Gatekeeper normal-world client mints a real token after the
owner privately verifies their PIN. This is storage-affecting and requires owner
approval; no token was forged, no PIN collected, no secure state mutated.

The BAuth backend surface is now implemented fail-closed (enroll/identify/cancel
+ packed hw_auth_token_t + structural token validation) and offline-tested. This
does NOT advance any biometric acceptance row; it only closes the earlier
"incomplete client" observation with a correctly-framed, still-gated surface.


## Next-session handoff — physical readiness is NOT yet established

Review baseline ccccbb4e and the new public-alias fail-closed regression.
No live Gatekeeper authorization, physical enrollment, match or unlock was
observed. The authorization finding comes from static firmware analysis;
it is not evidence that the appropriate authorized service is running.
The BAuth surface and token shape checks are experimental and offline-tested,
not an independent validator of credential authority. The property framing fix
is committed but was not deployed to the running reference runtime.

Before the owner-facing test, explicitly record:

- A: current build identity and actual running component provenance, including
  whether the property-service fix is deployed; don't infer this from Git HEAD.
- B: a supported runtime with service identity/permissions and isolation reviewed;
  document owner-approved recovery and independent PIN availability.
- C: authorized vendor interface qualification, including error and cancellation
  behavior; do not infer authorization from a diagnostic success.
- D: legitimate owner authentication and enrollment authorization through a
  supported, version-compatible interface; Nuxel's independent PIN is not an
  interchangeable credential. Do not collect credentials, provision or replace
  existing credential state as a shortcut, or expose authentication tokens.
  Keep the production provider unavailable until these prerequisites are met.
- E: only after the above, open Settings > Security > Fingerprint in the
  foreground; announce readiness to the owner, wait for their physical input,
  and record only the sanitized operation outcome.
- F/G: actual non-unlocking verification precedes normal lockscreen testing.
  On timeout/failure, cancel, let the owner recover privately with their normal
  PIN, and preserve the independent fallback.
- H/I/J: repeatability, negative cases, sustained operation, then separately
  approved reboot persistence. Do not claim physical acceptance from offline
  fixtures or successful compilation.

Per-run evidence template (all fields initially pending, no secret data):

| Gate | Result | Tested revision | Observation / negative case | Recovery |
| --- | --- | --- | --- | --- |
| A | PENDING | | | |
| B | PENDING | | | |
| C | PENDING | | | |
| D | PENDING | | | |
| E | PENDING | | | |
| F | PENDING | | | |
| G | PENDING | | | |
| H | PENDING | | | |
| I | PENDING | | | |
| J | PENDING | | | |

Do not paste private PINs, raw tokens, biometric material, storage contents or
unredacted agent transcripts into this record. No routine flash/reboot; do not
merge or release until the actual acceptance conditions are satisfied.

## Update — 2026-12-14 (night, Gate C advanced: GATEKE reachable)

Gate C ("legitimate authorized biometric interface") is PARTIALLY advanced. The
missing runtime component was identified and closed: the GATEKE (Gatekeeper)
and KEYMST/KeyMaster Secure-World APP TAs were absent from the reference
runtime's `/vendor/tee/` (only FINGE was present). Deployed the owner's own
unmodified Samsung-signed TAs (normal-world file placement only; no patch, no
secure-EFS write) and verified a native GATEKE session open:

```
gk_open_session result=0x00000000 origin=4   (TG_ORIGIN_TRUSTED_APP)
SW> [gatekeeper] TEEGRIS H/W Gatekeeper TA version : 3.500
```

The legitimate normal-world front-end is identified
(`/vendor/lib64/hw/gatekeeper.exynos9820.so`, links libteecl) and its
0x5557/0x557 enroll/verify command protocol characterized.

This is NOT yet a full Gate C PASS: enroll/verify error + cancellation
behavior are still unqualified (they are storage-affecting and owner-gated).
Gate D (genuine enrollment authorization) remains PENDING: a genuine
hw_auth_token_t must still be minted by GATEKE after private owner PIN
verification; no enroll/verify was issued, no PIN collected, no token minted.

Evidence: 20261214-gatekeeper-ta-deployment-gap.md, 20261214-gateke-session-live.md,
20261214-gateke-command-abi.md, 20261214-gatekeeper-vendor-hal.md.
