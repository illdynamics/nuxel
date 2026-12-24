# OPERATION PWN FINGER FINAL
## THE LAST PENGUIN STANDING
### STRICT IMPLEMENTATION, INTEGRATION AND PHYSICAL ACCEPTANCE MISSION

## 1. PRIMARY DIRECTIVE

Complete the Samsung Galaxy S10+ QBT2000 ultrasonic fingerprint scanner integration for Nuxel.

This is an implementation mission, not a research mission.

Do not stop after reviewing code, compiling components, fixing minor defects, writing documentation or identifying a known blocker.

Continue through all viable legitimate implementation routes until the fingerprint subsystem is genuinely ready for the owner to physically test, or a specific indispensable external dependency prevents further safe progress.

Do not declare mission completion based on offline tests alone.

The required result is real hardware-backed enrollment and authentication through Nuxel.

## 2. REPOSITORY AND BRANCH

Repository:

https://github.com/illdynamics/nuxel

Working branch:

cs/pwn-finger-breakthrough

Draft PR:

https://github.com/illdynamics/nuxel/pull/134

Parent feature branch:

cs/pwn-finger-final

Parent PR:

https://github.com/illdynamics/nuxel/pull/130

Existing worktree:

~/x/nuxel-pwn-finger-final

Latest ChatGPT commit:

255b4b3fc2fbe0d62f9bdaecabd0d56c81aecb3e

Fetch the latest branch using a fast-forward-only update.

Preserve unrelated owner files and existing feature work.

Do not merge to main, version-bump or create a release.

## 3. NEW IMPLEMENTATION BASELINE

ChatGPT has completed another native C implementation round.

Review:

- tools/fingerprint/teegris-client.c
- tools/fingerprint/teegris-client.h
- tools/fingerprint/tzts-loader.c
- tools/fingerprint/storage-relay-fixture.h
- tests/pwn-finger/test_teegris_memory_lifetime.c
- tests/pwn-finger/test_teegris_client_rejections.c
- tests/pwn-finger/test_storage_relay_fixture.c
- evidence/pwn-finger-breakthrough/20261214-memory-lifetime-regression.md

Newly resolved issues:

- Correct page-aligned range calculation.
- Pre-device-I/O overflow validation.
- Double-allocation rejection.
- Owned memory mapping cleanup.
- Caller-owned buffer preservation.
- Failure cleanup.
- Repeated-release behavior.

The new exact source files have passed strict C compilation, AddressSanitizer and UndefinedBehaviorSanitizer testing.

The new memory-lifetime test uses GNU/Linux linker wrappers. Execute it on Linux or the native Linux target; do not mistake unsupported macOS linker options for a client defect.

## 4. EXISTING FIRMWARE — DO NOT DOWNLOAD AGAIN

All relevant firmware and previous research are already available.

Inspect:

~/x/nuxel/packs/G975FXXSEFUL1-analysis/

~/x/nuxel/packs/SAMFW.COM_SM-G975F_TNL_G975FXXS9DTK9_fac/

~/x/nuxel/packs/fp-extract/

~/x/nuxel/packs/fp-fw/

Reuse the original recovered artifacts where applicable.

Verify provenance and exact component compatibility. Do not mix firmware generations simply because individual filenames match.

Do not commit proprietary firmware, protected data or credentials.

## 5. DEVICE CONNECTION

Connect to the actual Nuxel device through the established ZeroTier SSH connection:

ssh -i ~/.ssh/wicked_wqn_id_rsa root@10.11.12.99

Target:

- Samsung Galaxy S10+ SM-G975F.
- beyond2lte.
- Exynos9820.
- QBT2000.
- TEEGris 3.1.0.0.
- Native AArch64/glibc Linux.

Reconcile current boot ID, kernel, device nodes, network state and deployed userspace before making changes.

Preserve:

- NetworkManager.
- ZeroTier.
- Wi-Fi.
- Mobile connectivity.
- Hotspot.
- Default routes.
- SSH.
- Existing credentials.
- Independent PIN fallback.

No routine reboot or TWRP flash.

If either becomes indispensable, establish alternate connectivity, recovery and obtain explicit owner approval.

## 6. STRICT EXECUTION RULES

For each recoverable engineering failure:

1. Reproduce the failure.
2. Identify its actual cause.
3. Implement a fix.
4. Compile.
5. Test.
6. Reevaluate.
7. Continue to the next unresolved dependency.

Do not stop after step 2.

Do not return another summary of facts already established in the previous missions.

Do not spend millions of tokens repeating the same firmware inventory, kernel configuration review or daemon-name research.

Do not create another superficial synthetic component and describe it as a working Samsung backend.

Work through independent tasks while an external dependency is pending.

Only claim success when supported by actual evidence.

## 7. PHASE A — COMPLETE NATIVE CLIENT QUALIFICATION

Finish all independently implementable native client functionality using established compatible interfaces.

Validate:

- Context lifetime.
- Session lifetime.
- Memory ownership.
- Shared-memory parameters.
- Request and reply validation.
- Error propagation.
- Cancellation.
- Timeouts.
- Concurrent operations.
- Failure recovery.
- Cleanup.
- Session invalidation.

Implement missing ordinary userspace functionality.

Use actual-client regression tests and mock transports.

Do not silently discard unsupported parameters, force security policy values or invent undocumented privileged commands.

The existing client is experimental. Successful compilation does not establish a working biometric session.

Do not stop the entire mission after completing this phase.

## 8. PHASE B — BUILD THE WORKING REFERENCE RUNTIME

THIS IS A MANDATORY ENGINEERING PHASE.

The previous agent identified the original Samsung normal-world components but failed to implement their compatibility runtime.

Build and qualify the smallest viable isolated compatibility environment for the original version-compatible Samsung components:

- tzdaemon.
- tzts_daemon.
- libteecl.
- libiwt.
- Required legitimate runtime dependencies.
- Authorized fingerprint client dependencies.

Perform actual offline staging, dependency resolution, compilation of ordinary compatibility components, and execution tests using isolated synthetic or non-sensitive fixtures.

Do not merely produce another dependency inventory.

Do not assume Bionic and glibc ABI compatibility based on symbol names alone.

Qualify the loader, runtime ABI, IPC behavior, service supervision and ordinary logging/configuration behavior.

Preserve original security behavior and genuine authorization requirements.

Do not fake readiness, impersonate trusted identities, fabricate authentication tokens or bypass Samsung's secure-world checks.

The fingerprint-specific compatibility route is an intermediate reference path. Native Linux remains the final destination.

Keep the reference implementation isolated from unrelated Nuxel services.

## 9. PHASE C — NATIVE TZDAEMON IMPLEMENTATION

Continue developing the native trusted-storage relay in parallel.

Reuse existing native client and transaction groundwork rather than rewriting the entire subsystem.

Separate:

- Service lifecycle.
- Transport.
- Supported request dispatch.
- Opaque storage operations.
- Transaction management.
- Durability.
- Recovery.
- Cancellation.
- Readiness reporting.
- Error handling.

Implement and qualify all components for which the required semantics are established.

Use synthetic fixtures and supported compatibility evidence.

Never confuse generic in-memory transaction behavior with hardware-backed secure-storage rollback protection.

If an essential Samsung-facing contract remains missing, do not stop all engineering work. Continue qualifying the original reference runtime, native components and independent integration tasks.

Do not guess secure storage commands or experiment against production credential state.

## 10. PHASE D — RESOLVE REAL SERVICE READINESS

The stock startup order is now established from the original version-matched teegris_v3.rc.

The trusted-storage daemon starts before the secure-driver daemon.

Do not invert this sequence.

Implement the supported lifecycle and preserve genuine readiness semantics.

Distinguish:

- Kernel startup archive completion.
- Trusted-storage readiness.
- Secure-driver readiness.
- Fingerprint TA availability.
- Authorized fingerprint session.
- Trusted enrollment authorization.

These are separate gates.

A process merely running is not proof of readiness.

A property reporting Ready without the corresponding verified service state is not proof of readiness.

Successful context initialization is not proof of storage readiness.

## 11. PHASE E — SAFE LIVE QUALIFICATION

Once a compatible implementation has been established, prepare the live deployment.

The existing secure EFS and trusted-storage state must remain intact.

A filesystem backup or empty backing directory alone cannot guarantee rollback of TrustZone persistent state, provisioning or hardware-backed counters.

Establish a supported safe test and recovery procedure.

Request explicit owner approval for the specific storage-affecting deployment when it is genuinely ready.

Do not request approval prematurely as an excuse to stop offline implementation.

Do not use the owner's protected credential storage as a development fixture.

Do not reset, replace or manipulate protected storage to manufacture readiness.

After approved qualification, obtain genuine evidence of:

- Trusted-storage service acceptance.
- Stable storage readiness.
- Secure-driver lifecycle.
- Authorized fingerprint TA initialization.
- Preserved credentials.
- Stable networking and device operation.

Fix supported recoverable failures and continue.

## 12. PHASE F — COMPLETE FINGERPRINT BACKEND

After the underlying secure services are qualified, implement the actual authorized fingerprint backend.

Support:

- Hardware capability discovery.
- Genuine trusted enrollment authorization.
- Enrollment start.
- Physical acquisition feedback.
- Progress.
- Cancellation.
- Completion.
- Template enumeration.
- Hardware-backed verification.
- Authorized deletion.
- Timeouts.
- Backend crash recovery.

Keep secure acquisition, templates and matching inside the legitimate Samsung secure infrastructure.

Do not implement an insecure software matcher as a replacement.

Do not fabricate hardware authentication results.

## 13. PHASE G — NUXEL INTEGRATION

Complete integration with:

- Fingerprint provider.
- Security provider.
- Nuxel Settings.
- Native biometric broker.
- Lockscreen.
- Independent PIN fallback.

Ensure the private authentication result path is bound to the current operation and lockscreen session.

Reject stale, replayed, malformed and unauthorized results.

Retain public biometric-result injection denial.

Until backend qualification succeeds, keep the production provider fail-closed.

Do not enable unlock merely because the scanner detects finger-down events.

## 14. PHASE H — REGRESSION AND BUILD TESTING

Run all relevant tests, including:

python3 -m pytest -q tests/pwn-finger/

python3 -m pytest -q tests/pwnage110000/test_security_provider_pin_fallback.py

python3 -m pytest -q tests/v086/test_lock_security.py

python3 -m pytest -q tests/perf02/test_lock_state.py

python3 tests/pwnage_a80/test_a80_lockscreen.py

python3 tests/pwnage_a84/test_a84_security_presets.py

Run the context lifecycle, ABI, UUID, client rejection, memory lifetime and storage fixture tests.

Use the current release-preflight workflow for exact compilation commands.

Compile the native client with strict warnings.

Run sanitizers where supported.

Perform browser, Python and JavaScript regression tests.

Fix every fingerprint-related failure.

Do not execute the experimental secure-driver loader simply because its compilation succeeded.

## 15. PHASE I — GET THE PHONE READY FOR RICKY

Once a genuine qualified backend is safely deployed:

Open Nuxel Settings in the foreground.

Navigate directly to:

Settings → Security → Fingerprint

The page must be genuinely functional and ready to begin physical enrollment.

Inform Ricky:

FINGERPRINT SCANNER READY FOR PHYSICAL ENROLLMENT.

Allow Ricky to physically enroll his finger.

Observe genuine progress and completion.

Do not simulate enrollment.

Perform a genuine non-unlocking fingerprint verification before enabling biometric lockscreen authentication.

## 16. PHASE J — PHYSICAL LOCKSCREEN LOOP

After genuine enrollment and verification:

1. Enable fingerprint authentication with independent PIN fallback.
2. Verify ordinary PIN recovery.
3. Lock the screen normally.
4. Inform Ricky that the scanner is ready.
5. Allow 60 seconds for physical fingerprint authentication.
6. Observe the actual result.
7. If unsuccessful, cancel the pending operation.
8. Recover through normal private PIN authentication, with Ricky entering the current PIN when necessary.
9. Verify networking and SSH.
10. Diagnose the failure.
11. Implement a fix.
12. Rebuild and rerun tests.
13. Redeploy safely.
14. Lock the screen again.
15. Repeat.

Continue for recoverable implementation failures until genuine fingerprint authentication succeeds.

Never force an unlocked state, inject a biometric success result or weaken authentication.

Never store the owner's PIN in Git, logs, command arguments or evidence.

## 17. PHASE K — FULL ACCEPTANCE

After first successful physical authentication, verify:

- Ten consecutive genuine fingerprint unlocks.
- Rejection of an unenrolled finger.
- Rejection when no finger is presented.
- Timeout.
- Cancellation.
- Stale-result rejection.
- Replay rejection.
- Backend failure behavior.
- Independent PIN fallback.
- Authorized test-enrollment deletion.
- Genuine re-enrollment.
- Suspend/resume.
- Normal screen locking.
- Network continuity.
- No unrelated Nuxel regressions.
- CPU, memory and authentication latency.

Reboot persistence must be tested separately with owner approval and verified recovery.

## 18. DEFINITION OF DONE

DO NOT CONFUSE THE FOLLOWING WITH SUCCESS:

- Compilation.
- Offline ABI assertions.
- A synthetic storage fixture.
- A daemon starting.
- A finger-down event.
- A readiness property.
- A Settings button becoming enabled.
- Another research document.

Physical-test readiness requires a real supported backend, genuine secure-service readiness, authorized enrollment capability, safe deployment, functioning Settings integration and preserved PIN fallback.

Full completion requires actual owner enrollment and actual fingerprint authentication.

These are the acceptance conditions.

## 19. STOP CONDITIONS

You must not stop merely because one implementation route fails.

You must not stop merely because the native ABI is incomplete if another legitimate reference implementation route remains available.

You must not stop after fixing a minor defect when larger independent tasks remain implementable.

If one route fails, proceed to the next viable route.

The only legitimate unresolved stop conditions are:

- A required physical owner interaction.
- Explicit approval required for a genuinely necessary sensitive deployment.
- A demonstrated indispensable external compatibility or authorization dependency after viable alternatives and independent work have been exhausted.
- An actual device-safety or connectivity risk that cannot be safely resolved.

For any such condition, identify the exact dependency, evidence, remaining alternatives and smallest next actionable step.

Do not manufacture success or compromise protected state to avoid reporting a blocker.

## 20. GIT DELIVERABLES

Commit and push actual implementation milestones to:

cs/pwn-finger-breakthrough

Update draft PR #134.

Keep PR #130 intact.

Update the existing state and test documentation with exact observed results.

Keep proprietary binaries outside Git.

Provide sanitized evidence and the tested commit SHA.

Do not merge or release prematurely.

## FINAL DIRECTIVE

IMPLEMENT.

COMPILE.

QUALIFY.

FIX.

RETEST.

CONTINUE.

NO MORE REPETITIVE GENERAL RESEARCH LOOPS.

NO PREMATURE MISSION COMPLETION.

GET THE REAL QBT2000 FINGERPRINT SCANNER READY FOR RICKY'S PHYSICAL TEST.

The ultimate destination is native Linux fingerprint authentication using the original Samsung ultrasonic hardware.

OPERATION PWN FINGER FINAL — THE LAST PENGUIN STANDING.

BAAAAAAAAAAAAAAAAAAAAAAM.

if you need anything from the original samsung firmware check out ~/x/nuxel/packs
fallback pin to get lockscreen unlocked is 3838
please connect to nuxel over SSH over zerotier via ssh root@10.11.12.99 using key ~wicked/.ssh/wicked_wqn_id_rsa
