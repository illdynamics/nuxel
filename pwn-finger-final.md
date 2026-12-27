# OPERATION PWN FINGER FINAL
## TRUSTED STORAGE FINAL BOSS — FROM RESEARCH TO REAL FINGERPRINT UNLOCK

### 1. PRIMARY MISSION

Finish the complete, genuine, hardware-backed ultrasonic fingerprint scanner integration for Nuxel on the Samsung Galaxy S10+ SM-G975F beyond2lte, Exynos 9820.

Repository: https://github.com/illdynamics/nuxel

Feature branch: cs/pwn-finger-final

Existing PR: #130

Working directory:

    /Users/wicked/x/nuxel-pwn-finger-final

We are running on my MacBook, where the original Samsung firmware is available.

Our estimated engineering maturity is now approximately 72%. However, genuine fingerprint enrollment, matching and unlocking remain unverified.

Your mission is to resolve the remaining legitimate integration dependencies, implement the actual native fingerprint backend, complete Settings and lockscreen integration, and continue physical owner-assisted testing until I successfully unlock Nuxel using my actual fingerprint.

ZERO Android userspace runtime dependencies remain mandatory.

Do not simulate success or weaken security to achieve the objective.

### 2. REVIEW THE LATEST BRANCH AND EVIDENCE

Fetch the latest feature branch and inspect all recent commits and PR #130 comments.

Preserve existing local changes.

Read all fingerprint-related documentation, including:

- pwn-finger-final-current-state.md
- pwn-finger-final-implementation-plan.md
- pwn-finger-final-teegris-research.md
- pwn-finger-final-trusted-storage-next.md
- pwn-finger-final-firmware-recovery.md
- evidence/pwn-finger-final-20261214/native-teegris-findings.md
- evidence/pwn-finger-final-20261214-storage/findings.md
- evidence/pwn-finger-final-20261214-storage/integration-request.md
- All newly committed evidence from the most recent MacBook investigation.

Do not restart the investigation from scratch.

The existing test infrastructure is now passing:

- 31 Python tests.
- A80 lockscreen tests.
- A84 security tests.
- C reply framing.
- Python compilation.
- JavaScript validation.
- Git diff checks.
- Previous GitHub release preflight.

Do not spend substantial time fixing unrelated tests or housekeeping.

### 3. CURRENT TECHNICAL BASELINE

Device:

    Samsung Galaxy S10+
    SM-G975F
    beyond2lte
    Exynos 9820
    QBT2000 ultrasonic fingerprint sensor

Secure-world environment:

    Samsung Secure OS 3.1.0.0
    Build: 22355051
    Binary: 6b39a86d
    Build date: 2021-08-12
    Bootloader: G975FXXSEFUL1

Previously verified:

- QBT2000 kernel driver available.
- TZDEV kernel transport available.
- TZIWSOCK available.
- Kernel startup.tzar deployment reports completion.
- Native glibc TEE context initialization succeeds.
- Native context finalization succeeds.
- Native diagnostic directly links only libc.so.6.
- Samsung fingerprint trustlet candidate identified.
- Original firmware recovered on the MacBook.
- Fail-closed authentication architecture implemented.
- PIN fallback independent of fingerprint availability.
- Fingerprint artwork installed.
- Offline security and UI regression suites passing.

Current first observed secure-world failure:

    TEEC_ERROR_BUSY
    0xffff000d
    Origin: TEE
    Trusted storage is not ready

This failure is historical evidence. Do not repeatedly issue the same preparation request against an unchanged configuration.

### 4. INCORPORATE THE LATEST STORAGE RESEARCH

The previous MacBook session reported the following static firmware findings:

- libteecl.so is a normal-world TEE client library.
- Its direct dependencies include liblog, libc and libdl.
- It exposes GP client functions and Samsung-specific TEECS extensions.
- The observed stock architecture uses TZDEV and normal-world socket communication.
- tzdaemon participates in trusted-storage integration.
- tzts_daemon participates in the wider secure service startup architecture.
- Ordinary vendor storage paths and storage-related secure driver components were identified.
- The stock trusted-storage service is not currently running on Nuxel.

Treat these findings as evidence to verify, not as proof that an independently built service is automatically authorized.

The absence of an Android runtime does not necessarily mean native integration is impossible.

Equally, the absence of an obvious signature on a normal-world executable does not prove that secure-world client authorization is unnecessary.

Maintain these distinctions throughout the implementation.

### 5. RESOLVE THE EXACT REMAINING DEPENDENCY

The remaining primary dependency is a supported, firmware-compatible native trusted-storage integration for Samsung TEEGris 3.1.

The original firmware is available under:

    /Users/wicked/x/nuxel/packs/

Known directories:

    SAMFW.COM_SM-G975F_TNL_G975FXXS9DTK9_fac
    fp-extract
    fp-fw

Use these recovered inputs for legitimate compatibility and integration research.

Establish:

- Exact firmware and secure OS compatibility.
- Supported native Linux client and storage service interfaces.
- Documented initialization and readiness requirements.
- Supported service identity and authorization.
- Storage format compatibility.
- Storage integrity and rollback guarantees.
- Supported recovery and restart behavior.
- Available official SDKs, headers, source packages or licensed native components.
- Whether Samsung provides an authorized standalone Linux integration package.
- Whether the remaining Android dependencies are ordinary platform services or genuine secure-world authorization requirements.

Research Samsung's official developer resources, open-source releases, legitimate SDK distribution channels, published security targets and relevant upstream Linux integrations.

Relevant public references:

    https://developer.samsung.com/teegris/overview.html

    https://developer.samsung.com/support

    https://csrc.nist.gov/projects/cryptographic-module-validation-program/certificate/4577

    https://csrc.nist.gov/projects/cryptographic-module-validation-program/certificate/3606

Use the existing Samsung integration request to identify exactly what is missing.

Do not merely produce another generic research document repeating previous conclusions.

Your output must identify a concrete supported implementation path, an obtainable dependency, or a precisely evidenced external blocker.

### 6. NATIVE TRUSTED-STORAGE IMPLEMENTATION

If a legitimate, compatible storage integration contract or authorized native implementation becomes available, proceed immediately with implementation.

Build a production-quality native Linux service with the following properties:

- Native aarch64/glibc.
- No Android runtime.
- Minimal dependencies.
- Least privilege.
- Explicit lifecycle management.
- Documented readiness reporting.
- Correct error propagation.
- Safe cancellation and timeout behavior.
- Concurrency handling.
- Safe service restart.
- Preservation of existing secure storage.
- Preservation of secure-world authorization and rollback protection.
- No access to biometric templates from ordinary applications.

Qualify the implementation using isolated synthetic test fixtures before considering live activation.

Include tests for malformed inputs, unavailable dependencies, interrupted operations, service failure, restart and recovery.

Do not invent private secure-world commands, impersonate authorized vendor identities, fabricate readiness responses, forge authentication tokens or bypass security checks.

Do not reset, format, migrate or overwrite existing secure storage as an experiment.

Do not access device-specific secrets, private signing keys, raw biometric templates or protected storage contents.

Any actual storage-affecting procedure requires separate owner approval, documented compatibility and a supported recovery procedure.

If the required supported ABI or authorization is genuinely unavailable, do not implement a speculative replacement against the live secure store.

Continue all independent product integration and test preparation that can be completed safely.

### 7. DEVICE ACCESS AND SAFETY

Use the existing authorized SSH connection:

    ssh -i ~/.ssh/wicked_wqn_id_rsa root@10.11.12.99

My internet connection may depend on this Nuxel phone.

Before making live changes, verify:

- Boot ID.
- Running kernel.
- NetworkManager.
- ZeroTier.
- Current default route.
- Existing hotspot/tethering connectivity.
- Current authoritative lock state.
- Current production file hashes.
- Existing recovery options.

Do not:

- Reboot routinely.
- Flash through TWRP.
- Flash the kernel.
- Flash DTB or DTBO.
- Flash the bootloader or secure firmware.
- Restart networking, modem or tethering services.
- Reset Vault.
- Change my PIN.
- Modify existing secure storage without separate approval.

The previous session staged candidate files without production activation.

Reconcile these candidates with the current live source and runtime.

The shared bridge service cannot reload and restarting it may remove runtime lock state.

Design and verify safe activation and rollback before any necessary restart.

Do not replace unrelated live changes.

If a reboot is absolutely necessary, explain the exact technical reason, arrange alternate internet connectivity and obtain my explicit approval first.

Our objective remains Operation ZeroFlash Penguin.

### 8. ESTABLISH GENUINE SECURE FINGERPRINT OPERATIONS

Once supported trusted-storage readiness is genuinely established, continue with the actual fingerprint TA integration.

Fingerprint trustlet candidate:

    00000000-0000-0000-0000-46494e474502

Establish the following independently:

1. Native context initialization.
2. Genuine trusted-storage readiness.
3. Supported fingerprint TA session acceptance.
4. Authorized native fingerprint client.
5. Supported trusted enrollment credential issuer.
6. Actual hardware acquisition.
7. Genuine enrollment.
8. Secure enrollment inventory.
9. Genuine hardware-backed matching.
10. Secure enrollment deletion.

Do not equate context initialization with session acceptance.

Do not equate session acceptance with successful enrollment.

Do not equate sensor touch detection with successful fingerprint matching.

Do not assume the existing Nuxel PIN can be substituted for a trusted hardware authentication token.

Obtain and use the supported enrollment authorization mechanism.

Implement actual secure biometric operations only through the legitimate authorized interface.

### 9. COMPLETE THE NATIVE FINGERPRINT BROKER

Implement the production native fingerprint service and broker integration.

The broker must support:

- Accurate hardware and backend status.
- Real secure enrollment.
- Enrollment progress.
- Owner-authorized enrollment management.
- Secure slot inventory.
- Actual fingerprint matching.
- Cancellation.
- Timeout.
- Secure deletion.
- Service failure handling.
- Suspend/resume.
- Restart recovery.
- Appropriate background power management.

The broker must not expose raw fingerprint images or templates.

Use a private, authenticated result channel.

Bind every successful authentication result to the active operation and current lock epoch.

Reject stale, replayed, duplicated, canceled or unauthorized results.

Only a genuine successful secure hardware match may authorize fingerprint unlocking.

Never expose a public caller-controlled biometric success endpoint.

Ensure the existing PIN fallback remains completely independent of fingerprint backend availability, including when the backend stalls.

### 10. COMPLETE NUXEL SETTINGS INTEGRATION

Review and integrate:

    services/nuxel-bridge/src/fingerprint_provider.py
    services/nuxel-bridge/src/security_provider.py
    services/nuxel-bridge/src/api.py
    pwa/nuxel-apps/settings/
    pwa/nuxel-home/js/lockscreen-auth.js

Use the existing artwork:

    ./assets/nuxel-fingerprint.png

Complete the actual Settings fingerprint setup interface with:

- Genuine scanner readiness.
- Add fingerprint.
- Real enrollment progress.
- Accurate scanner feedback.
- Secure enrolled-fingerprint inventory.
- Test fingerprint.
- Cancel enrollment.
- Delete fingerprint.
- Clear error and recovery messages.

Keep all controls fail-closed when the real backend is unavailable.

Do not use fake touchscreen enrollment, fake touch counters or ordinary Vault records as biometric enrollment evidence.

When the backend is ready, visibly open the Settings app in the foreground on my phone.

Navigate directly to:

    Settings > Security > Fingerprint

Tell me when I can start physically enrolling my finger.

Let me complete the enrollment using the actual ultrasonic sensor.

Observe genuine progress and completion.

If enrollment fails, diagnose the exact cause, fix the implementation, safely redeploy and reopen the setup page.

Repeat while a supported engineering path remains available and I am present to test.

### 11. COMPLETE THE LOCKSCREEN INTEGRATION

After genuine secure enrollment and a successful non-unlocking verification, configure the lockscreen authentication method through the normal Settings workflow:

    FINGERPRINT + PIN FALLBACK

The lockscreen must display the correct fingerprint artwork and support genuine ultrasonic fingerprint authentication.

Preserve:

- Existing PIN fallback.
- Existing lockscreen styling.
- Existing credential verification.
- Existing retry limits.
- Existing lock state authority.
- Existing notification behavior.
- Existing security policies.

Fingerprint matching must be scoped to an active lockscreen authentication operation.

Cancel pending operations when the screen unlocks, the lock epoch changes or the authentication operation expires.

Do not weaken the existing credential system.

### 12. PHYSICAL OWNER UNLOCK LOOP — KEEP GOING UNTIL IT WORKS

Once the legitimate backend is ready, real enrollment has succeeded and PIN recovery has been verified:

1. Set fingerprint + PIN fallback.
2. Lock the phone through its normal lockscreen action.
3. Tell me to place my finger on the scanner.
4. Give me 60 seconds to physically unlock the phone.
5. Observe the actual hardware-backed authentication outcome.
6. If it unlocks, verify that fingerprint matching was the genuine cause.
7. If it remains locked after 60 seconds, classify the attempt as failed.
8. Cancel the pending biometric operation.
9. Recover through normal verified PIN authentication using my existing owner-provided PIN privately.
10. Confirm the phone is unlocked and internet-connected.
11. Investigate the exact failure.
12. Fix the relevant implementation.
13. Run the relevant regression tests.
14. Safely redeploy.
15. Lock the phone and repeat.

Do not store my PIN in Git, source code, shell arguments, logs or environment variables.

If safe private credential submission is unavailable, ask me to enter it locally.

Do not stop after the first failed physical test.

Do not repeat unchanged failing configurations.

Do not bypass retry limits or credential checks.

If normal PIN recovery fails, stop and allow me to recover the phone locally.

Continue until I genuinely unlock Nuxel with my actual fingerprint, or until a precisely evidenced external dependency prevents further legitimate implementation.

### 13. FULL PRODUCTION ACCEPTANCE

The first successful fingerprint unlock is a milestone, not the end of testing.

Before declaring the integration complete, establish:

- Real enrollment through Nuxel Settings.
- Genuine secure enrollment inventory.
- Ten independent successful owner fingerprint unlocks.
- Rejection of non-enrolled fingers.
- No-finger rejection.
- Correct cancellation.
- Correct timeout.
- Stale authentication rejection.
- Replay rejection.
- Independent PIN fallback.
- PIN fallback when the fingerprint backend is unavailable.
- PIN fallback when the fingerprint backend stalls.
- Secure deletion of an owner-approved test enrollment.
- Successful re-enrollment.
- Safe suspend/resume.
- Correct fingerprint artwork.
- Stable Settings navigation.
- Acceptable background CPU and battery behavior.
- Continued networking and tethering.
- Zero Android userspace runtime dependencies.

Cold-boot PIN-first behavior and reboot persistence must be tested separately when I explicitly approve a safe reboot window.

Do not claim 100% completion while required acceptance tests remain pending.

### 14. TESTS, COMMITS AND PR

Run the complete relevant regression suites after each substantial implementation change.

Include:

- Fingerprint Python tests.
- PIN fallback tests.
- Native C tests.
- A80.
- A84.
- Browser regressions.
- Packaging and source parity.
- Release asset checks.
- Git diff checks.
- GitHub preflight.

Do not weaken assertions merely to obtain passing tests.

Keep proprietary firmware and sensitive device information outside Git.

Update the existing fingerprint research, current-state and implementation-plan documents.

Record sanitized evidence and actual milestone outcomes.

Commit and push all scoped changes to:

    cs/pwn-finger-final

Update existing PR #130.

Keep the PR draft and unmerged.

Do not version-bump or trigger a production release.

### 15. EXECUTION DISCIPLINE

This is an implementation mission, not another open-ended research session.

Prioritize work that changes the actual trusted-storage, authorized session or biometric implementation state.

Do not spend another 100,000 tokens repeatedly establishing that jsdom works, identical files have identical hashes, or the QBT2000 driver exists.

Those milestones are already established.

When a dependency cannot be resolved:

- Identify the exact missing component.
- Explain why it is required.
- Document what was actually checked.
- Identify the legitimate source or supplier.
- Specify the smallest concrete action needed from me.
- Continue independent implementation wherever possible.

Do not manufacture progress percentages.

Report each milestone as PASS, FAIL, BLOCKED or PENDING, with evidence.

### FINAL MISSION

Native trusted storage.

Authorized fingerprint TA.

Real ultrasonic fingerprint enrollment.

Real hardware-backed matching.

Real Nuxel lockscreen fingerprint unlock.

Existing PIN fallback.

No unnecessary reboot.

No flashing unless separately approved and demonstrably necessary.

No Android userspace.

No fake biometric results.

No security bypasses.

OPERATION PWN FINGER FINAL.

OPERATION ZEROFLASH PENGUIN.

LET'S FINISH THIS BIZZ.

BAAAAAAAAAAAAAAM.

if you need anything from the original samsung firmware check out ~/x/nuxel/packs
fallback pin to get lockscreen unlocked is 3838
please conenct to nuxel over SSH over zerotier via ssh root@10.11.12.99 using key ~wicked/.ssh/wicked_wqn_id_rsa
also please make sure you use this as fingerprint scanner image on the lockscreen as well as in settings to set it up: ./assets/nuxel-fingerprint.png
