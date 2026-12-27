> Latest continuation: [2026-12-14 storage investigation](evidence/pwn-finger-final-20261214-storage/findings.md).
> Real enrollment/unlock remains BLOCKED; exact OEM integration request prepared.
> Current-boot startup verified passively; no preparation retry or storage write.
> A80 is now fixed and passing. Candidate changes are staged, NOT activated live.

# TEEGris / QBT2000 native Linux feasibility review
2026-12-13 | SM-G975F beyond2lte, Exynos 9820 | reviewed branch head 99430cba7a5171d6cc34bb70dec2a32df3098239
Scope: legitimate interoperability with existing signed firmware, not modification of the trusted computing base. This review is source/document evidence, not a device experiment. It supersedes categorical impossibility claims in the preceding interim report; historical evidence is retained.

## Executive decision
Continue userspace-only investigation. There is a credible architectural distinction between a normal-world client and a signed secure-world trusted application (TA); no reviewed evidence establishes that all native clients need Samsung private signing keys. Equally, there is no verified public native client for the exact OEM fingerprint TA, no accepted native fingerprint session, no proven enrollment authorization path, no verified match or deletion. A native client may still be prohibited by genuine caller authorization or proprietary protocol constraints. Preserve every such restriction. Do not promise completion independent of OEM availability.

## Source and evidence ledger
1. [Samsung TEEGRIS overview](https://developer.samsung.com/teegris/overview.html): Samsung describes a TrustZone framework with GlobalPlatform-derived APIs, proprietary services, secure storage and hardware support. This establishes architecture, not permission to access an OEM TA.
2. [Samsung TEEgris 5.0 security target, 2023-08-09, pp. 16–17](https://messervices.cyber.gouv.fr/visas/ANSSI-CC-2023-71-cible.pdf#page=16): reviewed diagrams/text. A normal-world client uses a client API and POSIX operations through TZDev; trusted applications reside in secure world. The communication driver and shared memory mediate requests. This is Exynos 2200/v5.0, NOT the S10/9820 firmware certification and cannot establish the exact ABI or caller policy.
3. [GlobalPlatform TEE Client API](https://globalplatform.org/specs-library/tee-client-api-specification/): the 1.0 specification (2010) models REE-to-TA communication; the current 1.0.1 (2026) is a reference, not a guarantee of implementation compatibility. Client, context, session and operation lifecycle are distinct from TA installation/authorization.
4. [Linux generic TEE userspace API](https://docs.kernel.org/userspace-api/tee.html): generic /dev/tee* and supplicant interfaces are driver-specific in practice. Do not apply generic TEE ioctls, OP-TEE libteec or tee-supplicant to Samsung's /dev/tzdev by assuming wire compatibility.
5. [LineageOS exynos9820 proprietary inventory](https://github.com/LineageOS/android_device_samsung_exynos9820-common/blob/lineage-23.2/proprietary-files.txt): identifies Android tzdaemon, libteecl, tzts_daemon, libiwt and a set of OEM TAs. It is an inventory for an Android port, not a glibc SDK or permission grant; the extracted artifacts may have different release provenance.
6. [Android fingerprint security requirements](https://source.android.com/docs/security/features/authentication/fingerprint-hal): use as security reference (not an Android runtime dependency). Acquisition/matching and template protection must stay within the secure boundary. Owner-authorized enrollment and credential-bound tokens matter independently of successful transport.
7. [S10 TEE architecture background](https://www.keysight.com/blogs/en/tech/nwvs/2021/02/23/breaking-tee-security-part-1): confirms the kernel-mediated architecture and normal-world access restrictions on this family. Only architectural context is relevant; vulnerability exploitation, protection bypass and private asset extraction are excluded.

## Exact pinned kernel: important correction
Nuxel's kernel/s10plus/build-kernel.sh pins Linux4/android_kernel_samsung_exynos9820 at f7194c1d15eded1c2a1a4dc63825b26103435cc0. The live agent reports a different dirty kernel build; reconcile actual tree and patches before drawing a runtime conclusion. I read the following pinned source files directly, and also inspected newer LineageOS equivalents as comparison only.
- [tz_deploy_tzar.c](https://github.com/Linux4/android_kernel_samsung_exynos9820/blob/f7194c1d15eded1c2a1a4dc63825b26103435cc0/drivers/misc/tzdev/tz_deploy_tzar.c), blob fc16e191cddf3e88b560032924174219dc71d589, lines 36, 129–168: the kernel embeds startup.tzar and contains a kernel-thread deployment path with explicit response/failure logging. This directly contradicts the blanket claim that startup archive delivery necessarily requires a normal-world Android daemon or a file copied to /startup.tzar. It does NOT prove that deployment completed or that the separate fingerprint TA is authorized.
- [tzdev.c](https://github.com/Linux4/android_kernel_samsung_exynos9820/blob/f7194c1d15eded1c2a1a4dc63825b26103435cc0/drivers/misc/tzdev/tzdev.c), blob 4d4a25b13ffb09e2886503e7d3e79ef361523a2d, lines 135–137, 278–283, 355–356, 475 onward: secure-world version check, startup deployment and device open lifecycle exist. Review exact effective implementation and logs, not just device presence.
- [Kconfig](https://github.com/Linux4/android_kernel_samsung_exynos9820/blob/f7194c1d15eded1c2a1a4dc63825b26103435cc0/drivers/misc/tzdev/Kconfig), blob db68796dfbfb00446501c810a90c0e4ab6c7d551, lines 72, 207–211: startup deployment is a kernel option; a panic-on-close option exists. Opening/closing a device is not automatically a harmless diagnostic. Verify config, initialization, lifecycle and recovery before active testing. Never toggle panic/security policy to force progress.
- [tz_cred.c](https://github.com/Linux4/android_kernel_samsung_exynos9820/blob/f7194c1d15eded1c2a1a4dc63825b26103435cc0/drivers/misc/tzdev/tz_cred.c), blob 5b237fb6e2b817a9b1d8b4e77e718715bb84cc30: kernel derives client credentials from real process identity. This is a genuine authorization surface; do not impersonate a vendor client, falsify credentials or change checks. Obtain a supported authorized identity/interface if required.

## Separate the six gates
Gate | Current evidence | Pass condition
---|---|---
G0 hardware | agent reports QBT2000 nodes and sysfs identity | verified live inventory; no claim of acquisition
G1 TEE startup | CONFIG_TZDEV and DEPLOY_TZAR reported enabled | actual matching kernel provenance and successful secure initialization evidence, not just node registration
G2 TA image | agent reports OEM SEC3 candidate on vendor partition, size and digest | matching firmware provenance and normal secure acceptance; magic and strings alone do not verify a signature
G3 normal-world authorized client | no native implementation/accepted session | supported authorized glibc client, documented or legitimately supplied interface, explicit secure result
G4 biometric authorization | historical TA strings suggest enrollment challenge/HAT checks; no executed enrollment | genuine owner credential authorization via a supported trusted issuer, real acquisition, inventory, match and secure deletion
G5 Nuxel product | offline fail-closed code, UI artwork, CI | real Settings enrollment, independent authoritative unlock, PIN fallback, physical positive and negative tests

Do not conflate a TA import with a REE shared library; libtzld64 in a secure ELF is not interchangeable with an Android dynamic library. Do not infer that the Android HAL itself is cryptographically signed for this TA solely from Bionic imports, service labels or verified boot state. Anti-rollback is a real platform security feature but no current trace ties it to a failed authorized session. The exact owner-reported TPP error remains unestablished. Old G975FXXS9DTK9 firmware and current G975FXXSEFUL1 bootloader are not a validated pair; no downgrade or flashing.

## Branch code review at 99430cba
- fingerprint_provider.py inventories /tee using SEC3 magic and file size only. An offline vendor filesystem may contain the image even when /tee on the running root is absent. Treat present as candidate bytes only; distinguish unmounted/unreadable/missing/invalid and accepted; do not auto-mount or copy proprietary images in a status call.
- Current _ta().healthy and status().ready are hardcoded false. All enroll/test/delete operations refuse; this is intentional protection, not a functional provider. State BLOCKED_TEEGRIS_LOADER is an operational description, not a proven cryptographic root cause. The runtime note asserting a Bionic loader requirement is too categorical; revise during adapter work.
- Legacy Vault HMAC record authenticates normal-world metadata, not enrollment. Separate metadata from secure slot inventory; do not require Vault unlock on every lockscreen match or bind PIN fallback to broker availability. Review status latency and lock ordering; existing status calls perform filesystem/Vault operations under a lock.
- Settings pwange45000-settings.js has retired synthetic touchscreen enrollment. Replace with real secure acquisition progress only after G3/G4. Verify current PIN/owner reauthentication for management. Do not repurpose the old ceremony-touch UI as evidence of fingerprint capture.
- Home lockscreen-auth.js tries fingerprint/authenticate with unlock intent and polls while active. Make the actual match session cancellable, single-flight and server epoch-bound; browser generation checks are only UX guards. Audit direct PIN and host-action fallback to ensure genuine verification; never manufacture a successful result.
- security_provider.py refuses caller-provided biometric results and owns the lock transition. Preserve that boundary with a private authenticated broker result channel, independent PIN verification and atomic one-time authorization. Inspect app identity and RPC access controls; never expose a public result-injection API.
- Latest checked release preflight run 49156930803 completed successfully for reviewed head. Earlier agent reports 12/12 offline tests and read-only device checks; I did not repeat local or device tests. CI proves negative logic only.

## Implementation roadmap / go-no-go
A. On existing online device, collect passive boot logs (including early logs if retained), effective config, exact kernel tree/build ID, mounted filesystems and artifact metadata. Keep diagnostics read-only, scrub identifiers and secrets. Verify whether startup deployment success is evidenced. No new device-open probes before reviewing lifecycle/panic risk and recovery. No reboot to obtain missing logs during this internet-dependent session.
B. Confirm firmware/TA provenance using the owner's matching authorized artifacts and Samsung documentation. Obtain supported TEEGris SDK/client documentation or lawful OEM integration guidance for the exact release, including caller authorization and secure storage requirements. Inventory available SDK/API, supported identity and dependencies. A public GP API does not expose private TA commands. Do not guess commands, fuzz, replay messages, impersonate identities, access other TAs or attempt arbitrary secure calls.
C. Implement native aarch64 glibc adapter only where an authorized supported interface exists. First prove a non-mutating supported capability/health operation, with explicit secure response and bounded lifecycle. Capture sanitized failure category and origin: kernel access, initialization, incompatible ABI, TA loading, secure identity/permission, credential authorization, storage or unsupported capability. Separate API transport success from operation success.
D. Enrollment may require a trusted hardware authentication token (HAT), credential challenge, authenticator identity and secure lifecycle. Existing Nuxel PIN verifies the UI owner but is not automatically a valid trusted issuer. Obtain supported authorization through an approved TEE credential service if required; do not forge tokens, replay them, reuse Android enrollment material or weaken the TA. If no approved issuer or client identity is available, this is a genuine external dependency. Keep PIN-only.
E. Implement narrow native broker, actual inventory/enroll/progress/cancel/verify/delete, private authenticated epoch-bound match completion, strict peer/owner policy, independent PIN fallback, crash/cancel/timeout behavior and packaging. Update settings, lockscreen and tests. No Android runtime (Bionic, Binder, HAL, container), no software matcher, no fake success. No proprietary binaries or PIN in Git.
F. Follow the live owner test loop in the implementation plan. First verify fallback and network continuity. Deploy userspace-only scoped files with backups, open Settings and wait for physical enrollment. After real secure enrollment and positive/negative verification, select fingerprint + PIN fallback, lock normally, allow 60 seconds for real owner touch. If still locked, cancel pending biometric operation and use the existing owner PIN through the normal verified credential route (credential provided privately at runtime, never in Git/logs). Diagnose, fix, re-run tests, redeploy and repeat while owner available and safe. Stop for lockout/network/recovery risks or external authorization failure; keep PIN-only and report the exact blocker. No automatic reboot, boot/firmware writes or network service restart.
G. Acceptance: independent repeated real owner matches, wrong/no finger rejection, cancel/stale/replay rejection, PIN recovery with backend unavailable, secure slot deletion/re-enrollment with consent, network continuity, no regressions. Reboot persistence remains separately pending until owner approves a safe connectivity window. Do not label 100% complete without all applicable acceptance evidence.

## External escalation
If supported client/issuer authorization cannot be established, ask Samsung TEEGris SDK/support for the exact firmware-compatible authorized REE integration API and credential-enrollment authorization requirements. No need to ask for Samsung private keys. Report observed errors, firmware revision, kernel/driver identity and required supported interface, without sending secrets or biometric data. A refused secure authorization is a stop condition, not an invitation to bypass it.

## 2026-12-14 live native-client result (current authority)

See [native TEEGris findings](evidence/pwn-finger-final-20261214/native-teegris-findings.md).
Current-boot logs report kernel startup deployment complete. A native aarch64
glibc client successfully initializes and finalizes a TEE context using its own
identity. Fingerprint session preparation returns TEEC_ERROR_BUSY (0xffff000d),
origin 3, with secure-world log `Trusted storage is not ready`. This is the first
observed blocker; fingerprint TA acceptance and client authorization remain
unproven. The preceding categorical Android-loader/private-key conclusions are
superseded. No separate TPP-labeled error was observed.

Next requirement is the supported TEEGris 3.1 trusted-storage service integration
contract/implementation preserving existing storage, followed by the fingerprint
TA API and trusted enrollment issuer. No storage reset, identity impersonation,
private-command guessing, Android runtime, flash or reboot. Native context access
is proven; secure fingerprint enrollment/matching is not. Physical owner tests
remain BLOCKED, with zero claimed successful biometric unlocks.

The requested artwork was missing live (HTTP 404); it is now installed byte-exact
and served with HTTP 200, and included in the live payload manifest. Provider
status and Settings default corrections are committed source work, not an
activated biometric backend. Shared bridge was not restarted.

## 2026-12-14 storage contract review

The [new evidence ledger](evidence/pwn-finger-final-20261214-storage/findings.md)
records vendor build metadata, daemon hashes/dependencies and original startup
ordering from read-only vendor inspection. Stock readiness properties are
orchestration signals, not an accepted native-service identity. Android imports
do not prove Android is intrinsic to the secure service. NWFS remains disabled
and is not a proposed fix.

Reviewed Samsung overview/support, GP internal storage API, published Samsung
integrator-guidance reference, Lineage proprietary inventory and teegris source.
Lineage hermesd is an unrelated HwVault/SSP client, not storage service source.
Samsung's later certification target identifies confidential guidance and an SDK
contact; it is not a release-compatible 3.1 contract. OSRC access failed through
the web tool. No reviewed material supplies the needed ABI, compatibility,
identity, backing-format recovery semantics or license. Availability remains an
external question, not proven impossibility. No vendor message sent.

[Exact requested deliverables](evidence/pwn-finger-final-20261214-storage/integration-request.md)
include supported native identity, storage-preserving startup, atomicity,
rollback/recovery, synthetic qualification fixtures, and later fingerprint API
and trusted enrollment issuer. No service written against guessed commands.
