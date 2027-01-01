> Latest continuation: [2026-12-14 storage investigation](../evidence/pwn-finger-final-20261214-storage/findings.md).
> Real enrollment/unlock remains BLOCKED; exact OEM integration request prepared.
> Current-boot startup verified passively; no preparation retry or storage write.
> A80 is now fixed and passing. Candidate changes are staged, NOT activated live.

# PWN FINGER FINAL — next gate: trusted storage (2026-12-14)

Reviewed branch c27734439eebe3e87aa464b1d19d7ee39b526a5d, PR #130, preflight run 49239937402 (success). This is an offline handoff, not a new hardware experiment. Source and the supplied agent transcript agree: Samsung Secure OS 3.1.0.0, binary 6b39a86d; kernel startup.tzar driver completion; native glibc context initialize/finalize result 0, origin 3; fingerprint preparation 0xffff000d (BUSY), origin 3, secure-world "Trusted storage is not ready". No TA session acceptance, secure enrollment, match or deletion. PIN verification succeeded using the normal path; mode remained pattern. Exact artwork HTTP/hash and package manifest passed; shared bridge/source Settings changes were not activated. Six legacy A80 assertions/dependency failures remain. No flash or reboot.

## Priority and decision gates
1. Do not retry the failed preparation on the unchanged configuration. Reconcile boot/kernel/source, runtime bridge hashes and connectivity. Preserve the existing storage and credentials. The startup completion log is driver-observed, not independent signature attestation. The context probe is a diagnostic only; a process deadline is not a guarantee of secure cancellation.
2. Establish the exact supported TEEGris 3.1 native normal-world trusted-storage integration. Review owner-provided matching firmware metadata and init/service dependencies offline. The stock tzdaemon/tzts_daemon startup ordering and Android dependencies are evidence about stock behavior, not a supported native service contract. Determine what is public/authorized, what is missing, compatibility, licensing, ownership, readiness and recovery requirements. Do not infer the storage protocol from path names, substitute OP-TEE, impersonate a vendor service, or use a fabricated readiness response. CONFIG_TZ_NWFS being disabled is not proof that enabling it would solve this.
3. Obtain an authorized firmware-compatible service ABI/SDK or implementation from Samsung or a legitimately documented source. Request supported initialization, storage-preserving operation, exact interface/version and service authorization, failure/rollback semantics, supported fingerprint client and credential issuer. No secrets, templates, raw storage objects or device-specific key material in the request or Git. If unavailable, record the exact external dependency, continue offline integration/testing only, and leave the existing PIN authoritative. No unsupported experiments on live trusted storage.
4. Only with a verified compatible contract, design and test a native glibc implementation on isolated synthetic fixtures, including failure, restart, timeout, malformed input, and rollback safety. Use least privilege, independent recovery, documented readiness, no Android userspace, and no new raw storage authority exposed to applications. Have owner approve any actual storage-affecting procedure separately; do not reset, migrate, format or overwrite existing secure storage. Do not touch EFS/RPMB, firmware, bootloader or security checks.
5. On safe approved deployment, establish real storage readiness and a supported fingerprint session using the client's genuine identity. Keep context, preparation, session, capability, trusted owner enrollment authorization and real match distinct. A successful preparation is not a match. If TA authorization or trusted enrollment issuer is missing, stop at that gate; never forge tokens or use the Nuxel PIN as a hardware token.
6. Implement native broker and real enrollment/match/deletion only against the supported authorized interface. Owner reauthentication for management, private one-shot result channel, current lock epoch and session, cancellation, timeout, wrong/no-finger, stale/replay/duplicate rejection, independent PIN fallback, fail closed. UI reflects actual acquisition and secure inventory. No mock production matcher or public result-bearing RPC.
7. Deploy staged userspace only with file backups, verified source/runtime parity and independent PIN recovery. Shared bridge restart can remove runtime security state; inspect and test recovery first, not during a lock test. Preserve modem, hotspot, NetworkManager, ZeroTier and default route. No routine reboot or flash; owner approval and alternate connectivity before any essential reboot.
8. Foreground Settings > Security > Fingerprint; owner enrolls physically with existing credential and actual scanner feedback. Verify real inventory and non-unlocking positive/negative scan; then select fingerprint + PIN fallback. Normal lock, 60-second owner touch window, verify authoritative source of unlock. If timeout, cancel operation, use normal verified owner PIN flow privately (no credential in args, logs, repo), confirm connectivity, diagnose/fix/retest and repeat while owner available and safe. Stop if PIN recovery or secure authorization fails. Test ten genuine owner unlocks, negative cases, cancellation, independent fallback, approved test-slot deletion/re-enrollment, suspend/resume and network continuity. Reboot persistence/cold boot PIN-first pending until safe and approved. No merge or release bump.

## Sources and limits
- Samsung TEEGRIS overview: https://developer.samsung.com/teegris/overview.html — architecture and GlobalPlatform-derived Trusted Storage, not a version-matched storage daemon ABI.
- GlobalPlatform specification library: https://globalplatform.org/specs-library/ — storage confidentiality, integrity and rollback properties are normative security requirements, not Samsung wire compatibility.
- OP-TEE secure storage documentation: https://optee.readthedocs.io/en/latest/architecture/secure_storage.html — illustrates why storage is a security service, not an ordinary filesystem substitute; not compatible by assumption.
- Existing evidence: evidence/pwn-finger-final-20261214/native-teegris-findings.md and pwn-finger-final-teegris-research.md. Existing probe: tools/fingerprint/teegris-context-probe.c. Do not treat source-only tests as hardware acceptance.

## Offline review follow-ups
The status inventory previously opened its leaf path through ordinary Python open: a FIFO could block and a substituted symlink could be followed. Harden diagnostic inventory to reject nonregular leaf files/symlinks and add regression tests; this cannot affect biometric readiness. Review diagnostic process cancellation semantics, status latency (legacy Vault metadata calls), the distinction between ordinary Vault and TEE storage, and the six A80 failures against main with pinned jsdom. Do not change credential or lock state merely to obtain a passing test. Keep raw Codex transcripts out of Git because they can contain credentials and device/network identifiers. Use sanitized evidence only.

Current decision: keep PR draft and existing lock mode. Next round targets the supported trusted-storage integration, not kernel rewrite or another blind TA attempt. Zero verified physical unlocks.

## 2026-12-14 continuation outcome and next action

PASS: same secure OS/build and startup completion on a new boot; unchanged
connectivity across observations; exact artwork still HTTP 200. No active TEE
retry. Vendor startup/ELF metadata inspected without storage writes. Requested
packs absent from this workstation; their current location is still needed.

BLOCKED: no reviewed legitimate source supplied a compatible storage ABI and
authorized native implementation. [OEM request](../evidence/pwn-finger-final-20261214-storage/integration-request.md)
is ready but unsent; includes exact secure OS/kernel, compatibility, identity,
license, backing format, atomicity/recovery and later fingerprint issuer needs.

Independent work: removed Vault calls from status/refusals, corrected Settings
storage explanation, removed dormant fake-touch controls, pinned jsdom and
resolved A80 against main without weakening behavior. 28 Python tests/9 subtests,
A80/A84, 10 browser tests, C/native compilation, assets and package parity pass.
The extra PERF06 test has the same missing historical fixture failure on main.

PENDING: activate staged userspace after reconciling live UI differences and
safe shared-bridge state preservation. No runtime parity or biometric operation
claimed. All physical enrollment/verification/unlock gates remain blocked.
Full [sanitized evidence](../evidence/pwn-finger-final-20261214-storage/findings.md).
