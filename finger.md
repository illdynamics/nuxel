# OPERATION PWN FINGER FINAL — BAD PARAMETER BAMAGEDDON

## MISSION: ACTION ONLY — COMPLETE NATIVE FINGERPRINT RECOGNITION AND PRODUCTION LOCKSCREEN UNLOCK

Repository: `illdynamics/nuxel`

Device: Samsung Galaxy S10+ / beyond2lte / QBT2000

Final feature branch: `cs/pwn-finger-final`

Final pull request: #130

Experimental breakthrough branch: `cs/pwn-finger-breakthrough`

Experimental pull request: #134

Execute the mission. Do not merely produce another plan, diagnostic report, implementation proposal or list of future actions. Perform all safe implementation, investigation, testing, deployment, integration and qualification work available.

The owner is present and available for legitimate physical fingerprint and PIN interactions.

## 01 — Preserve and consolidate all existing work

Immediately inspect all fingerprint-related local worktrees, branches, uncommitted changes, remote references and deployed runtime versions.

Known remote heads at mission preparation:

- `cs/pwn-finger-final`: `7d83af16`
- `cs/pwn-finger-breakthrough`: `379e7641`

Latest reported local commit: `a3c0ad8a`.

Do not assume the remote contains the latest implementation.

Preserve all unpublished changes and relevant evidence. Reconcile local and remote history without destructive resets, force pushes or loss of work.

Consolidate the breakthrough implementation into `cs/pwn-finger-final`, preserving all valid fixes.

Make PR #130 the single authoritative fingerprint PR. Resolve PR #134 through integration into the final branch. Retain recovery references until consolidation is verified.

Do not merge into main before final qualification.

## 02 — Retrieve the historical physical recognition failure

Before requesting another fingerprint verification, retrieve and examine:

`/var/lib/nuxel/security/fingerprint-events.jsonl`

Also inspect relevant historical journal entries, bridge events, existing evidence directories, driver diagnostics and previous mission ledgers.

The historical physical test at approximately 17:06 CET produced:

- `secure_world_identify_failed`
- Driver exit: `4`
- TEE result: `0xffff0006`
- TEE origin: `0x00000001`
- Status2: `0x00000000`
- Authentication granted: false

Standard interpretation: `TEEC_ERROR_BAD_PARAMETERS`, `TEEC_ORIGIN_API`.

Determine whether the historical telemetry still exists and correlate it with the exact implementation deployed during that test.

Establish whether the failure occurred during local API validation, authorization, recognition initialization, secure-world communication or another stage.

Verify that the reported result and origin are correctly propagated rather than synthesized or incorrectly translated by an intermediate wrapper.

Do not assume the historical failure is still present. Equally, do not assume newer regression tests have resolved it.

## 03 — Resolve confirmed software defects before physical testing

Review the current native fingerprint implementation against available legitimate API contracts, existing validated implementation evidence and regression coverage.

Investigate the historical error through source review, safe offline validation and mocked regression tests.

Correct confirmed API usage, initialization, lifecycle, error propagation, synchronization or integration defects.

Add a regression test covering the historical failure wherever reproducible offline.

Validate that legitimate authorization remains mandatory and that all unsuccessful or ambiguous results fail closed.

Do not experiment blindly against live authentication commands. Do not weaken credential checks or secure-world protections to obtain a successful result.

Run the complete existing regression suite, including the latest reported 64-test suite, native builds, Settings behavioral tests, packaging and source/runtime parity checks.

Deploy validated corrections persistently.

## 04 — Preserve existing enrollment and security state

The owner previously completed fingerprint enrollment successfully.

Do not delete or replace the existing enrollment merely because recognition failed.

Investigate the historical `enrolled: true` and `slots: []` discrepancy through truthful inventory reporting. An unsupported enumeration operation must not be interpreted as proof of missing enrollment.

Preserve:

- Existing owner PIN.
- Existing Gatekeeper state.
- Existing fingerprint enrollment.
- Trusted storage.
- Secure-world firmware and trusted applications.
- Independent PIN fallback.

No fabricated authentication results, synthetic matches, credential replay, throttle circumvention, secure-storage modification or authentication bypass.

Maintain zero Android userspace dependencies in the production implementation.

## 05 — Establish physical test readiness

Confirm the actual running device and deployed implementation.

Verify:

- Native fingerprint services are healthy.
- Required legitimate trusted-storage services are available.
- Current enrollment state is reported accurately.
- No known unresolved software defect invalidates the upcoming test.
- Persistent event monitoring is operational.
- Authentication remains fail-closed.
- No known active firmware throttle prohibits the test.

The owner reports that sufficient cooldown time has elapsed. Treat this as useful context, not independent proof of firmware readiness.

If throttling is explicitly reported, stop physical authentication attempts and respect the natural cooldown. Continue safe offline work where possible.

## 06 — Open the real Settings screen and monitor it

Open Nuxel Settings on the physical phone.

Navigate visibly to:

Settings → Security → Fingerprint.

Verify that monitoring corresponds to the actual active screen, current boot and current backend.

Establish durable, timestamped monitoring before requesting owner interaction.

Monitor relevant service events, driver status, legitimate authentication lifecycle events and UI state.

Suspend screen capture during private PIN entry. Never capture, log, request or expose the owner's PIN, authentication tokens, biometric templates or other credential material.

Ensure monitoring survives an agent interruption or usage-limit exhaustion.

## 07 — Perform the owner-authorized recognition test

Once all preceding readiness checks pass, display exactly:

**PRESS VERIFY FINGER NOW AND ENTER YOUR PIN PRIVATELY. FOLLOW THE ON-SCREEN FINGERPRINT INSTRUCTIONS.**

Wait silently for up to 120 seconds or until a definitive result arrives.

Do not interrupt the owner with additional instructions while authentication is in progress.

Capture the sanitized outcome immediately.

Determine whether:

- Owner authorization succeeded.
- Recognition initialization succeeded.
- Physical acquisition occurred.
- A genuine trusted fingerprint match was returned.
- Authentication was correctly granted or denied.

If the historical error recurs, retrieve the complete sanitized event sequence and diagnose the actual failure stage.

Do not automatically repeat failed authentication attempts.

A further physical attempt is permitted only with owner consent after a confirmed software failure has been corrected and no active throttle or ambiguous authentication state remains.

Stop physical attempts immediately on firmware throttling, credential rejection or uncertain security state.

## 08 — Complete genuine fingerprint recognition

Require a genuine trusted recognition result from the enrolled owner's physical fingerprint.

A successful service response, sensor activation, UI animation or enrollment metadata alone is not sufficient.

Keep production fingerprint unlocking disabled until the recognition and authorization contract is qualified.

Fix confirmed remaining implementation defects and complete all relevant regression coverage.

## 09 — Finish Blue Pulse and Settings integration

Complete the existing Nuxel Blue Pulse fingerprint experience.

Ensure accurate visual states for:

- Ready.
- Awaiting owner authorization.
- Awaiting finger.
- Acquisition in progress.
- Successful recognition.
- Failed recognition.
- Cancellation.
- Firmware cooldown.
- Sensor or service unavailable.

The UI must reflect genuine backend events and must never display authentication success prematurely.

Ensure settings persist and remain truthful after service restarts and reboot.

## 10 — Finish production lockscreen integration

Integrate the qualified native fingerprint provider into the actual Nuxel lockscreen.

Require a fresh, legitimate trusted authentication result for the current unlock operation.

Preserve independent PIN fallback and first-unlock security policy.

Verify that cancellation, stale results, service failures, rejected fingerprints and invalid authentication states cannot unlock the device.

Do not weaken the existing security model.

Perform owner-assisted lockscreen qualification using the enrolled fingerprint.

Complete the existing ten-successful-unlock acceptance target where safely achievable within the device's authentication policy.

## 11 — Persistence, suspend and reboot qualification

Persist the complete implementation through normal Nuxel packaging and service configuration.

Verify operation after service restart and suspend/resume.

A normal reboot is authorized when recovery readiness and persistent deployment have been established.

Do not flash the device unless a demonstrated kernel-level requirement makes it necessary and a verified recovery path exists.

After reboot:

- Verify native services start correctly.
- Verify enrollment persists.
- Respect the existing first-unlock PIN requirement.
- Lock the phone again.
- Perform genuine owner-assisted fingerprint unlocking.
- Verify PIN fallback remains functional.

Complete negative security tests through safe regression testing and controlled owner-assisted qualification without deliberately exhausting authentication limits.

## 12 — Final regression, cleanup and merge

Remove temporary diagnostics, experimental deployment overrides and unnecessary debug instrumentation.

Close temporary trusted-storage lifecycle windows through the legitimate service mechanism.

Retain sanitized evidence and useful production diagnostics.

Verify:

- Complete regression suite passes.
- Native implementation builds successfully.
- Source/runtime/package parity passes.
- No Android userspace runtime dependency exists.
- No authentication bypass or fail-open path exists.
- Existing unrelated Nuxel functionality is preserved.
- Git diff is clean and contains no credentials or sensitive device data.

Commit and push all qualified changes to `cs/pwn-finger-final`.

Update PR #130 with actual physical evidence, security qualification results, persistence results and remaining limitations, if any.

Merge PR #130 into main only when all mandatory production acceptance criteria and required CI/review checks pass.

Do not merge an incomplete or unqualified fingerprint authentication implementation.

## DEFINITION OF DONE

The mission is complete only when:

- Historical BAD_PARAMETERS failure is resolved or demonstrated obsolete.
- Existing enrollment is preserved.
- Genuine physical fingerprint recognition works.
- Nuxel Settings verification works.
- Blue Pulse reflects real authentication events.
- Native production lockscreen unlocking works.
- PIN fallback works independently.
- Security rejection paths remain fail-closed.
- Suspend/resume works.
- Reboot persistence is physically verified.
- Zero Android userspace dependencies remain.
- All mandatory regression and qualification tests pass.
- One consolidated fingerprint PR is successfully merged into main.

Continue executing through intermediate milestones. Do not stop merely because an offline test passes or a service starts.

If a genuine security, hardware or firmware-throttle blocker prevents completion, preserve the device, complete all remaining safe work, and report the exact blocker with evidence.

No fabricated BAMs.

**FINAL TARGET: GENUINE NATIVE FINGERPRINT UNLOCK — 100% QUALIFIED.**
