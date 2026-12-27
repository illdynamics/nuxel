# PWN FINGER FINAL — Samsung Secure World, Nuxel Normal World

Decision: retain Samsung TEEGris, signed firmware, existing trust and hardware-backed matching. Replace Android-side integration with legitimate native AArch64/glibc components. Direct normal-world acquisition/matching is not a demonstrated production interface and is retired as the primary route. No claim of physical impossibility, no attempt to defeat the boundary.

## Baseline and implementation

Reviewed branch 6753e1ae145b0e220b10b038babe80974684bb2c. EFUL1 evidence records official FUS acquisition, comparison against DTK9, and retrieval of LineageOS Gerrit 501326. Identical normal-world binaries are evidence of file equality only; changed signed components require separate compatibility qualification. The patch concerns the driver loader, not storage. A reviewer statement about 9925 is not a demonstrated Exynos9820 test. Historical tsdaemon naming remains uncertain beyond the two inspected firmware inventories. Exact secure OS image identity remains unproven.

The existing native context diagnostic now shares a reusable context lifecycle header with offline tests. It retains the same source-defined context/preparation requests, eliminates global context state, rejects malformed replies and invalid lifecycle transitions, and never retries a failed/uncertain exchange. Context success is not a storage or fingerprint success. Existing public biometric operations remain unavailable; the status document exposes specific implementation gaps without accepting external readiness claims. No new systemd service, storage daemon, trustlet importer, credential issuer or unlock authority is installed.

## Work remaining, in dependency order

1. Reconcile source, firmware component provenance and live device/kernel identity. Do not mix signed components. Check source/target parity and existing PIN/network recovery.
2. Obtain and qualify a supported native storage-service contract or compatible authorized native implementation. Use synthetic fixtures for normal-world tests, including malformed inputs, durability, interruption, cancellation and recovery. A fresh directory alone is not secure-world isolation. Do not initialize production storage to test an inferred protocol.
3. Integrate the authorized storage service and documented secure-driver lifecycle on a supported test target. Readiness requires actual secure-world acceptance, not service existence, an output string, a context result or a local config flag.
4. Implement the authorized fingerprint client and genuine trusted enrollment issuer using supported interfaces. Keep templates in secure world, and preserve authentication/rollback guarantees.
5. Connect authenticated, fresh, session-bound results through a private broker to existing Settings/Home/lockscreen; no public unlock-result endpoint or caller-supplied success. Separate enrollment authority, match authority, policy, cancellation and lock epoch. Never use ordinary Nuxel PIN verification as an emulated hardware token.
6. Only after offline qualification and approved safe deployment: owner enrolls physically in Settings, tests a match without unlocking, selects fingerprint plus PIN fallback, and performs physical lockscreen acceptance. Repeat fix/test for ordinary implementation failures with bounded attempts and safe recovery. No brute forcing, credential resets, blind protocol retries or unsupported secure operations. Ten genuine unlocks and negative tests; cold boot PIN-first/persistence separately approved.

## Operational constraints

Preserve network and independent PIN fallback. Do not restart the shared bridge until runtime lock state and rollback are reconciled; do not reboot/flash without separate necessity and approval. No Android compatibility dependency, no signed firmware changes, no arbitrary TA requests, no identity spoofing, no forged authentication material. No protected credential-store inspection or mutation during qualification. Keep PR #130 draft, no merge, version bump or release. Device and owner firmware packs are not accessible to this remote source review.

## Current gate

BLOCKED_STORAGE_ABI remains unresolved, as do service authorization, secure-driver lifecycle, fingerprint session and enrollment issuer. The native context code and offline tests are useful groundwork, not a fully functional replacement. The next agent should fix every actionable normal-world implementation issue, but stop live work at an evidenced unsupported trust boundary rather than invent a successful result.
