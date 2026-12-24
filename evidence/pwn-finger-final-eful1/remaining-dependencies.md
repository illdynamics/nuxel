# Remaining dependencies — EFUL1 native trusted-storage integration

Date: 2026-12-14. This lists the exact missing dependencies to move from the current
fail-closed (PIN-only) state to a supported native trusted-storage + fingerprint path.
None of these can be satisfied by guessing, faking readiness, or writing against
blindly-inferred wire contracts.

## 1. Version-matched trusted-storage backing ABI (BLOCKED)

- What: the exact Samsung TEEgris 3.1 (EFUL1 generation) normal-world trusted-storage
  backing-store contract for tzdaemon's `TS_CMD_*` command loop, plus the storage
  metadata layout, object framing, interleaving and rollback/recovery semantics.
- Evidence we already have: the command vocabulary (TS_CMD_WRITE_DATA / OVERWRITE_DATA
  / READ_DATA / TRUNCATE_DATA / READ_OBJ_LIST / DELETE_OBJECT / DELETE_STORAGE /
  WRITE_OBJ_LIST), the two-sided CMD_WAIT_TEE_REQUEST / CMD_SEND_TEE_RESPONSE loop,
  the backing paths /data/vendor/tee/srt and /mnt/vendor/efs/tee/srt, storage ID,
  object-owner UUID and storage-metadata-offset strings. This is the shape, not the
  contract.
- Why still blocked: framing/layout/rollback are undocumented and blind reimplementation
  against the owner's live secure store is exactly the unsupported experiment the
  project forbids (and risks corrupting existing protected data).
- Unblocked by: the official TEEgris 3.1 SDK/native storage-service contract, or an
  owner-provided matched-firmware native storage-service specification with synthetic
  fixtures.

## 2. Authorized fingerprint TA client + session acceptance (BLOCKED)

- What: supported call parameter authorization for the fingerprint TA
  (UUID 00000000-0000-0000-0000-46494e474502), and acceptance of a session by the
  secure world. Native context init/finalize already succeeds (result 0, origin 3);
  a session has never been accepted.
- Why blocked: caller identity/authorization surface (kernel tz_cred derives credentials
  from real process identity) is not documented for a non-Android client; do not
  impersonate a vendor identity.

## 3. Trusted enrollment credential issuer (BLOCKED)

- What: a supported trusted issuer that authorizes genuine owner enrollment. The Nuxel
  PIN verifies the UI owner but is not automatically a valid hardware authentication
  token (HAT) / enrollment credential for the TA.
- Why blocked: no supported issuer contract; forging/replaying tokens is excluded.

## 4. Android dependency substitution decision (PENDING owner/licensing)

- tzdaemon dependency surface: libteecl (portable), libuuid (portable util-linux),
  liblog (Android logging — small shim feasible, glibc has no direct equivalent),
  libc/libdl (glibc equivalents exist).
- libbauthserver.so (biometric server) is NOT a port target: heavy Android deps
  (libbinder/libutils/libcutils/libcrypto) + sensor-test libs. Kept out of Nuxel.
- libuuid is util-linux (portable); a glibc build of libteecl's transport is already
  proven by tools/fingerprint/teegris-context-probe.c.
- Decision needed: whether a minimal logging shim is acceptable, and (separately and
  only with owner decision + licensing) whether a vendor-supported Bionic adaptation
  is ever a permissible product change. Neither relaxes the zero-Android-userspace
  requirement without an explicit owner decision.

## 5. Supplier routing (PENDING, owner-submitted)

- The prepared integration request (evidence/pwn-finger-final-20261214-storage/
  integration-request.md) asks Samsung for: supported native service lifecycle,
  compatibility and authorization requirements, durable storage/recovery contract,
  test fixtures, licensing, and the later fingerprint client + trusted enrollment
  credential interface. It is UNSENT; only the owner submits or explicitly authorizes
  external contact.

## Net position

- Storage ABI: BLOCKED (external Samsung contract; not inferable safely).
- Fingerprint session + enrollment issuer: BLOCKED (follows storage readiness).
- Native glibc transport/context: PROVEN (offline tooling exists).
- Fail-closed provider: intact; readiness and all biometric ops remain false.
- Zero Android userspace dependency requirement: UNCHANGED.
