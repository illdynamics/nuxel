# PWN FINGER FINAL — native integration next (justified by EFUL1 evidence)

Date: 2026-12-14. This is the concrete next implementation plan, justified by the newly
acquired EFUL1 firmware evidence. It supersedes the earlier "Android-loader impossibility"
framing in favor of a precise, bounded native plan. No storage write, flash, reboot or
on-device execution is authorized by this plan.

## What changed with EFUL1 evidence

1. The strongest firmware cohort candidate is EFUL1 (Android 11), not DTK9 (Android 10). The live bootloader
   G975FXXSEFUL1 and target TEEGris identifiers (3.1.0.0 / 22355051 / 6b39a86d / 2021-08-12)
   belong to the Android 11 generation. A correct component comparison is now possible.
2. `tsdaemon` is resolved: it is not a separate service; it is the `ts` trusted-storage
   subsystem inside `tzdaemon`. `tzdaemon` = storage init; `tzts_daemon` = secure-driver
   loader. No phantom daemon dependency remains.
3. tzdaemon's storage backing command set (TS_CMD_*) and two-sided loop are now visible,
   and its dependency surface is confirmed near-portable (libteecl + libuuid + liblog +
   libc/libdl), so a native glibc service is technically expressible in GP TEEC + TEECS +
   ordinary file I/O.
4. The LineageOS tzts_daemon reimplementation is Apache-2.0 but is the wrong service
   (driver loader, not storage) and a reviewer reports failure on 9925; this is not target-specific proof of failure on Exynos9820. It is not a storage implementation.

## Concrete next steps (in dependency order)

### N1. Finish EFUL1 extraction + comparison (offline, now)

- Decrypt the .enc4, extract AP/BL/CP/CSC, convert vendor.img (sparse -> raw), and read
  the vendor filesystem read-only with debugfs.
- Run tools/fingerprint/compare-vendor-inputs.py against the DTK9 and EFUL1 vendor trees.
- Record EFUL1 component hashes, build.prop identity, teegris_v3.rc diff, and ELF
  dependencies into the evidence JSON. Produce the DTK9-vs-EFUL1 matrix.

### N2. Characterize the version-specific storage ABI difference (offline, now)

- Diff DTK9 vs EFUL1: tzdaemon, libteecl, teegris_v3.rc, storage driver TAs, fingerprint TA.
- Byte-identical tzdaemon/libteecl establish equality of those files, not the
  complete storage ABI or secure-world compatibility. If they differ,
  record the exact changed symbols/strings.
- This either (a) narrows the missing contract to a stable, characterizable ABI, or
  (b) proves a real ABI change that requires the version-matched contract. Either is a
  concrete, verifiable result.

### N3. Obtain the supported native storage contract (BLOCKED external)

- The remaining blocker is the official TEEgris 3.1 native storage-service contract
  (framing, metadata layout, interleaving, rollback/recovery) OR owner-provided matched
  firmware + native storage-service specification with synthetic fixtures.
- The prepared integration request (evidence/...storage/integration-request.md) remains
  unsent; it is owner-submitted only.
- Do NOT write a service against blindly-inferred TS_CMD_* framing against the live store.

### N4. If a supported contract arrives: qualify, then integrate (offline-first)

- Implement the native glibc trusted-storage service against the contract, with synthetic
  fault-injection fixtures only (no live store): malformed input, interruption, durability,
  cancellation, restart, recovery, rollback safety.
- Preserve the existing fail-closed provider; readiness and all biometric ops remain false
  until the storage service is qualified.

### N5. Fingerprint TA client + trusted enrollment issuer (later)

- Only after storage readiness: supported fingerprint session acceptance, client
  authorization (real process identity, never impersonation), and a trusted enrollment
  credential issuer. Keep context, preparation, session, capability, enrollment and match
  as distinct gates.

### N6. Broker + UI + physical owner test (later, separate approval)

- Private epoch-bound result channel, independent PIN fallback, real Settings enrollment,
  owner physical enroll/match/unlock, negative tests, secure deletion. All live actions
  are deferred until offline qualification completes and deployment is approved.

## What remains blocked (exact)

- Storage ABI contract (external Samsung; safe live use requires it; blind inference is the
  forbidden unsupported experiment).
- Fingerprint session acceptance + trusted enrollment issuer (follow storage readiness).
- Physical enrollment/unlock (cannot be fabricated).

## Explicit non-goals

- No placeholder readiness. No speculative secure-storage responder. No undocumented private
  TA requests. No firmware swap. No trustlet patch. No identity impersonation. No Android
  userspace (Bionic/Binder/Halium/libhybris) as a Nuxel dependency.

## Verification gates (unchanged, from the breakthrough dossier)

G0 baseline -> G1 supplier -> G2 isolated qualification -> G3 deployment -> G4 storage ->
G5 fingerprint -> G6 broker -> G7 physical -> G8 persistence. Only proceed through G4-G7
with an actual authorized backend. Keep draft PR #130; no merge, no version bump, no release.
