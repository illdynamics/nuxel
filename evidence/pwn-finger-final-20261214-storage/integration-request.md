# Samsung TEEGris integration request — prepared, NOT sent

Request routing: Samsung Developer Support https://developer.samsung.com/support
and the Mobile Security TEEgris SDK team identified in the published
[Samsung security target, page 13](https://messervices.cyber.gouv.fr/visas/ANSSI-CC-2023-71-cible.pdf#page=13):
m.sec.teesdk@samsung.com. The published contact is from 2023; current routing and
availability of a 3.1 package still need confirmation. No message was sent.

## Target and observed boundary

Owner-operated SM-G975F / beyond2lte, Exynos 9820, aarch64 Linux/glibc 2.42.
Samsung Secure OS 3.1.0.0, build 22355051, binary 6b39a86d, build date
2021-08-12 13:51:50. Kernel 4.14.253-g73727632c863-dirty #6; available TZDEV
source matches Linux4 f7194c1d15eded1c2a1a4dc63825b26103435cc0 for the reviewed
files. CONFIG_TZDEV and DEPLOY_TZAR enabled; TZ_NWFS disabled.

Kernel startup archive delivery reports completion. Native context initialize
and finalize previously succeeded. The first fingerprint preparation failure
was TEEC_ERROR_BUSY (0xffff000d), origin 3, with "Trusted storage is not ready".
There is no accepted fingerprint session or biometric operation yet.

The existing vendor image advertises G975FXXS9DTK9 / Android 10, security patch
2020-12-01, incremental eng.root.20211031.021211. It has NOT been qualified
against the running secure OS. We must preserve existing storage and firmware.

## Requested deliverables

1. Exact compatibility matrix and authorized distribution for this secure OS
   binary and Exynos 9820 platform: native Linux aarch64/glibc trusted-storage
   service source or supported implementation, matching SDK, headers and
   integrator guidance. Identify supported kernel transport revisions.
2. Normal-world storage service ABI: framing, service identifiers, version
   negotiation, initialization ordering, capability/readiness query, errors,
   concurrency, cancellation, timeout, reconnect and shutdown semantics.
   Public GP TA/client APIs and kernel transport headers do not supply this.
3. Authorized identity/provisioning for an independently built native service:
   real process identity, credentials, UID/GID, access-control and integrity
   requirements, and whether vendor authorization/certification is required.
   We cannot impersonate tzdaemon or change any checks.
4. Exact backing-store layout/version compatibility and ownership; role of
   tzdaemon versus tzts_daemon and secure drivers; supported alternatives to
   Android properties/init/logging. Identify any genuinely required secure
   authorization rather than Android orchestration alone.
5. Storage-preserving startup, atomic commit/durability ordering, interrupted
   operation recovery, restart recovery, rollback protection and documented
   recovery procedure. Identify all initialization steps that may write.
   No experiment may format, reset, migrate or overwrite existing stores,
   EFS/RPMB, calibration or device-specific key material.
6. Qualification fixtures/test vectors without secrets or existing device
   data. Expected outcomes for startup failure, malformed requests, timeout,
   cancellation, service death, interrupted writes, restart and recovery.
7. License terms allowing native porting, local use and any redistribution;
   exact package version/digest and provenance. Public kernel licensing does
   not automatically license the proprietary daemon/SDK.
8. Subsequently, the supported QBT2000 fingerprint TA API for UUID
   00000000-0000-0000-0000-46494e474502, authorized caller policy, secure slot
   inventory, enrollment/progress/cancel/verify/delete, and supported trusted
   enrollment credential issuer and challenge lifecycle. The Nuxel PIN is not
   assumed to be a Samsung hardware authentication token.

No keys, credential values, biometric data, raw trusted-storage objects,
signature bypass, firmware downgrade or Android compatibility runtime requested.

## Qualification after receipt

Record package provenance/license and validate compatibility first. Implement
only specified operations against isolated synthetic fixtures. A test must
assert preserved confidentiality/integrity and defined durable state after
failure, rather than only daemon exit status. Test all cases in item 6 before
owner-approved storage-affecting deployment. A process deadline alone does not
establish secure cancellation. Keep service startup, initialization, secure
acceptance, intact existing storage, fingerprint preparation, accepted TA and
actual authorized fingerprint operations as seven separate gates.

## 2026-12-14 supplement (firmware recovered, storage characterized)

Firmware inputs are NOT actually missing; the prior agent ran on a different
host. On the owner's Mac workstation the stock SM-G975F G975FXXS9DTK9 package
and extracted vendor/product/system images are present. NIST CMVP certificate
#4577 names Samsung SCrypto 2.4 (32-/64-bit) and TEEGRIS 3.1 on the Exynos9820
S10+; certificate #3606 covers the same configuration. These corroborate the
platform generation but do not provide the storage ABI.

Fresh binary analysis confirms the normal-world client is not an
"Android-only loader": libteecl.so is a non-signed Bionic-linked library that
exports the GP TEEC Client API plus Samsung TEECS_* storage extensions over
/dev/tzdev and SCM_RIGHTS fd handoff from tzdaemon (/dev/socket/tz). The
trusted-storage service (tzdaemon) uses only GP TEEC + TEECS + ordinary file
I/O against /data/vendor/tee/srt and /mnt/vendor/efs/tee/srt, with SEC2/3
storage-driver TAs (Sboxdv, VLTKDV, SST, MSTmst). The current "storage not
ready" occurs simply because that service is not started on the Nuxel rootfs.

The remaining requested deliverable is now narrowed and precise: the exact
version-matched normal-world storage ABI/contract (driver-TA command set,
storage metadata layout, init framing, rollback/atomicity semantics) plus the
authorized native service identity, so it can be implemented in glibc and
qualified against isolated synthetic fixtures WITHOUT touching the owner's
live secure store. The fingerprint TA API and trusted enrollment issuer remain
the next gates after storage readiness.
