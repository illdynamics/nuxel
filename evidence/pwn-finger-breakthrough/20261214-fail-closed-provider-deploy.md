# Fail-closed fingerprint provider deployed to live bridge (2026-12-14)

Branch cs/pwn-finger-breakthrough. Authorized ZeroTier SSH. Normal-world
deployment only: a single Python file in the Nuxel bridge plus a bridge service
restart. NO protected/secure storage, credential, token, key, biometric material,
reboot, TWRP or flash was touched.

## What was found

The DEPLOYED bridge at /usr/lib/nuxel/nuxel-bridge/fingerprint_provider.py was an
OLDER, materially less-secure revision than the fail-closed version already in
the source tree (services/nuxel-bridge/src/fingerprint_provider.py, hashes
a6fe163c… deployed vs b5d22e62… source). The deployed revision:

1. Executed a probe executable (subprocess.run) and derived `healthy` from its
   stdout — i.e. trusted a probe process's output as a readiness gate.
2. Read a legacy Vault metadata record and reported `enrolled = _rec_ok(rec)`,
   fabricating slot inventory ([{id: "finger-1"…}]) from that metadata.
3. Set enrollment_supported/deletion_supported/test_supported = True
   unconditionally, and `ready = sensor.detected and ta.present and ta.healthy`.
4. Implemented a metadata-only "enrollment ceremony" that wrote a Vault record
   and reported `enrolled=True` — a local metadata record treated as enrollment.

All four violate this mission's explicit invariants (a local metadata record,
probe output, or process readiness must never be an authentication/enrollment
result). The source tree already hardens all four; only the deployment lagged.

## What was done

- Backup created: fingerprint_provider.py.bak-366142-20261214T220335 (cp -a).
- Deployed the source fail-closed revision (sha256
  b5d22e6276b178b0ea9491f0064a7c4447ba1aa88c27036a7699f92554efb77b).
- py_compile passed on-device.
- Restarted nuxel-bridge.service (active afterwards; listening 127.0.0.1:8080).

## Verified live (post-restart, direct module import)

status():  success True, ready False, supported False, enrolled False,
           enrollment_supported/match_supported/deletion_supported/unlock_supported
           all False, state BLOCKED_NATIVE_BACKEND, slots [].
enroll():  success False, authenticated None.
test():    success False, authenticated False.
delete():  success False, deleted False.

## PIN fallback preserved (verified)

/var/lib/nuxel/security/lock.json intact: mode "pattern",
fallback_pin_verifier present, failures 0. security_provider.status():
success True, fingerprint.provider_ready False, enabled False. Independent PIN
(pattern) authentication remains authoritative and unchanged.

## Non-claims

This is a fail-closed hardening of the normal-world provider. It does NOT enable
fingerprint authentication; it removes paths that could have falsely reported
readiness/enrollment/authentication. No biometric result, enrollment, match or
unlock was produced or claimed.
