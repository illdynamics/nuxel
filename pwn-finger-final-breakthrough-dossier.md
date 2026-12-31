# PWN FINGER FINAL — native trusted-storage decision and qualification dossier

2026-12-14; reviewed 7f785a2ef2898f328a768cff220c7f6bab889721, draft PR #130, preflight run 49282339206 success. This is offline planning, not a storage implementation or hardware result. Supersedes stale host/firmware and test status in earlier handoffs.

## Evidence baseline
- Original firmware recovered on Mac under ~/x/nuxel/packs (SAMFW G975FXXS9DTK9, fp-extract, fp-fw). Older/rebuilt vendor metadata is not qualified against the live secure OS. Byte equality is not compatibility.
- Historical native glibc context initialize/finalize succeeded, origin 3; preparation returned 0xffff000d (BUSY), origin 3, "Trusted storage is not ready". New boot reported in evidence/pwn-finger-final-20261214-storage/20261214-mac-verification.md; do not promote historical context results to new-boot tests.
- Latest read-only inventory reports vendor partition unmounted, no installed storage service/client runtime, existing protected credential storage. No protected object contents are needed for further research. Do not copy, enumerate further, modify, or expose them.
- Static imports/strings in firmware findings support a normal-world storage service hypothesis, not a verified wire contract, service authorization, signed TA acceptance or proof that starting a daemon resolves all gates. No proof that Samsung private signing keys are required for an authorized native client; equally no proof they are unnecessary.
- Source provider hardcodes readiness false and refuses all biometric operations. Offline tests establish fail-closed behavior, not a working matcher. Production activation and reboot acceptance remain pending.
- 31 pytest reported in Mac command (includes the three vendor-input tests; do not double count), A80/A84, C reply framing, syntax and diff checks pass. NODE_PATH change is not established as necessary: normal Node module resolution already traverses parents; no further test infrastructure churn. Earlier PERF06 missing fixture was also present on main.

## Decision
1. Preferred: request authorized native implementation, exact integration contract or SDK and support/partner routing from Samsung. Ask whether a supported non-Android service is possible at all for the exact build, and whether a licensed binary or source is available. SDK for writing a TA is not automatically an SDK for system storage integration. Use the existing integration-request.md for full technical details. No promise of a response or availability.
2. Independent, bounded route: review legally available source, released headers, vendor-supported integration documentation, public interoperability information and contributions from Exynos/mobile Linux maintainers. Only continue where a genuinely new supported input changes the evidence. A spare owned device on supported stock firmware can provide baseline normal enrollment/verification functionality and vendor-supported diagnostic observations, separately from the production phone. Do not extract credential data, reverse engineer access-control mechanisms, infer private secure-world commands or test unknown protocols against real storage. A separate device is not permission to bypass its protections. The purpose is to validate hardware and firmware baseline and supplier assumptions, not transplant secure state. Do not presume spare hardware or authorization is available.
3. Compatibility exception: a vendor-supported Bionic hardware adaptation is a possible *different* product design, not proven on this device. libhybris explicitly bridges glibc to Bionic. It violates the current zero-Android-userspace requirement even if isolated. No deployment, implementation or relaxation without explicit owner decision, licensing and supported compatibility/authorization.
4. If no compatible native integration is available, retain PIN-only on this device. Treat fingerprint as hardware-specific optional capability; select a future platform with documented supported native biometric integration, not merely a newer kernel or SoC. No trustlet patch, fake readiness, identity impersonation, token forgery, security bypass, secure firmware swap or speculative storage protocol.

Public source leads reviewed:
- https://developer.samsung.com/teegris/overview.html — external developer architecture and GP-derived features; not exact 3.1 storage ABI.
- https://developer.samsung.com/support — current 1:1 developer support route; focuses on Samsung SDKs and tools. Request technical routing, not a generic product suggestion.
- https://opensource.samsung.com/ — open-source releases and inquiries; not a claim that proprietary storage source is covered by GPL.
- https://globalplatform.org/specs-library/tee-client-api-specification/ — public client API, not private system-service contract.
- https://optee.readthedocs.io/en/latest/architecture/secure_storage.html — background on another implementation; not wire-compatible by default.
- https://docs.sailfishos.org/Tools/Hardware_Adaptation_Development_Kit/ — documents Bionic/glibc adaptation tradeoff, not proof of QBT2000 support.
- https://github.com/LineageOS/android_device_samsung_exynos9820-common/blob/lineage-23.2/proprietary-files.txt — proprietary dependency inventory; not an authorized standalone native service.

## Concise supplier intake (NOT SENT)
Subject: TEEGRIS 3.1 native Linux integration inquiry — Exynos 9820 / SM-G975F

We maintain Nuxel, an independent native Linux mobile OS, and seek supported interoperability with Samsung's existing secure OS and QBT2000 fingerprint subsystem on owner-operated Galaxy S10+ hardware. Target: aarch64/glibc; Secure OS 3.1.0.0, build 22355051, binary 6b39a86d. Kernel startup delivery is reported complete and native context init/finalize succeeds; fingerprint preparation reports TEEC_ERROR_BUSY (0xffff000d), origin 3, "Trusted storage is not ready". The existing vendor image identifies G975FXXS9DTK9 and is not qualified as a matched pair.

Is there a supported native Linux normal-world trusted-storage integration for this exact platform (SDK, source, licensed component or integrator/partner program)? Can you route us to the TEEGRIS platform integration team? We require the supported service lifecycle, compatibility and authorization requirements, durable storage/recovery contract, test fixtures and licensing, followed by the supported fingerprint client and trusted enrollment credential interface. We will preserve existing storage, credential protections and signed firmware. No signing keys, templates, security bypass or confidential device data requested. If native integration is unavailable, an explicit compatibility/support statement would help us plan.

Full technical request: evidence/pwn-finger-final-20261214-storage/integration-request.md. Historical SDK contact listed there is unverified for current routing. Owner submits or explicitly authorizes external contact; do not send raw logs or proprietary images.

## Dependency intake and qualification gates
Keep acquired packages outside Git, confirm origin/license and exact target version, and independently review actual documentation. A candidate is not usable merely because it has GP headers, exports similarly named functions, or passes a source build. Record each gate as PASS/FAIL/BLOCKED/PENDING with evidence, boot scope and artifact provenance. No credentials in evidence. These are engineering review gates, not an authorization mechanism.

| Gate | Required evidence | Current |
| --- | --- | --- |
| G0 baseline | Exact device, current boot, kernel and secure OS; preserved connectivity | historical context PASS, new boot inventory reported |
| G1 supplier | Supported native service and storage contract, licensing, target version, legitimate service identity | BLOCKED |
| G2 isolated qualification | Supplier fixtures; malformed input, interruption, durability, cancellation, restart, recovery; no real store | BLOCKED G1 |
| G3 deployment | Owner-approved supported procedure, verified rollback/recovery, current source/runtime parity and independent PIN | PENDING |
| G4 storage | Supported readiness observation and preserved existing data via supported checks | BLOCKED |
| G5 fingerprint | Accepted signed TA, authorized client and enrollment credential issuer | BLOCKED |
| G6 broker | Private result path, operation/lock epoch, cancel/timeout/replay rejection, no public result RPC | PENDING |
| G7 physical | Real Settings enrollment, non-unlocking match, ten owner unlocks, negative tests, deletion/re-enrollment, suspend | BLOCKED |
| G8 persistence | Separately approved reboot, PIN-first, persistence, network and regression acceptance | PENDING |

G1 evidence must specify whether the authorized normal-world storage integration is separate from application SDK, support exact OS build, state permitted identity/provisioning and lifecycle, and include supported storage preservation/recovery. If a response addresses only a generic TA SDK, ask for system integration support. An absent supplier reply is not technical progress.

## Execution and owner test
Keep draft PR #130, no merge/version/release. Do not execute unchanged native preparation again. Do not activate staged source on production until shared bridge restart/state preservation and independent PIN recovery are qualified. No routine reboot or flash; preserve network and PIN. If the supported native contract arrives, implement and qualify with synthetic fixtures before approved live activation. Proceed through G4-G7 only with actual authorized backend. Open Settings > Security > Fingerprint in foreground, let owner physically enroll, verify match independently, choose fingerprint + PIN, normal lock, observe 60 seconds. On failure cancel and recover through ordinary owner PIN authentication privately; verify network, diagnose changed failure, retest while owner available. Stop if PIN recovery fails or genuine external dependency remains. No retry-limit bypass, no secrets in args/logs/Git. Reboot acceptance separate and approved.

No additional code can legitimately implement the missing storage ABI from the reviewed inputs alone. Avoid repeating large research sessions without new evidence. Keep independent work narrowly scoped to actual product defects, not placeholder protocol implementations or more percentages.
