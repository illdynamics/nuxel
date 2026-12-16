# GATEKE Gatekeeper TA — session open + driver registration LIVE (2026-12-14)

Target: SM-G975F beyond2lte, Exynos9820, QBT2000, TEEGris 3.1.0.0. Authorized
ZeroTier SSH. Non-mutating session-open qualification.

## Summary

Deployed the owner's own unmodified, Samsung-signed Secure-World APP TAs to the
reference runtime's isolated `/vendor/tee/` (normal-world file placement, no
patch), then opened a session to the GATEKE (Gatekeeper) TA with the native
glibc client. The Secure World loaded the TA and printed its version banner,
confirming `TA_OpenSessionEntryPoint` ran (gk_reg_drv -> TEES_RegisterDriver ->
dev://gatekeeper_driver).

## What was done

1. Read-only inventory (debugfs) of the owner's version-matched
   `G975FXXSEFUL1` vendor image `/tee`: 23 APP TAs present, including GATEKE
   (474154454b45, 19917 B), KEYMST (4b45594d5354, 412993 B), SKM (534b4d),
   VLTKPR (564c544b5052), STIMER (5354494d4552), PRVTEE, SSUPCA, PROCA, ROOT.
   See 20261214-gatekeeper-ta-deployment-gap.md.
2. The reference chroot `/vendor/tee/` contained ONLY the FINGERPRINT TA
   (46494e474502). GATEKE/KEYMST/SKM/etc were absent, so the FINGERPRINT TA's
   `dev://gatekeeper_driver` could never be satisfied.
3. Extracted all 23 APP TAs from the vendor image (sizes byte-exact to the
   debugfs listing); deployed the 22 missing ones into the chroot
   `/vendor/tee/` (FINGE already present and byte-identical, md5 4ef21a10...).
   Snapshotted the prior tree to `<root>/vendor/tee.bak-20261214T222423`.
4. Wrote tools/fingerprint/gatekeeper/gk-probe.c (non-mutating session open
   only; no enroll/verify, no persistent-object access).
5. Built + ran natively (aarch64 glibc 2.42) against /dev/tziwsock.

## Live results (verbatim)

```
gk_initialize_context result=0x00000000
gk_open_session result=0x00000000 origin=4
```

`origin=4` = TG_ORIGIN_TRUSTED_APP (reply from the TA itself).

tzdaemon image loader:
```
INF[il] name of requested image: 00000000-0000-0000-0000-474154454b45; cmd type 1
INF[il] Found file://vendor/tee/00000000-0000-0000-0000-474154454b45 size:19917
```

Secure World (dmesg, fresh, per-session-open):
```
SW> [TEEgris:SCrypto] <INFO> SCrypto 2.4 is in FIPS approved mode
SW> [gatekeeper] TEEGRIS H/W Gatekeeper TA version : 3.500
```

The version banner matches the GATEKE TA image (TEEGRIS 3.500) and is printed
from TA_OpenSessionEntryPoint, confirming driver registration executed.

## What this is / is NOT

This IS: a verified non-mutating Gatekeeper session open + Secure-World driver
registration. It closes the "Gatekeeper TA absent from runtime" gap.

This is NOT: enrollment, token minting, PIN verification, or any biometric
result. No enroll/verify command was sent; no persistent Gatekeeper object,
fail counter, SID, or credential state was read or written. The GATEKE TA's
own SID anchor in secure EFS was not accessed.

## Next step (still owner-gated)

The remaining authorization gate is unchanged: a genuine hw_auth_token_t must be
minted by GATEKE after the owner privately verifies their PIN through the
legitimate gk_verify command. That verification is storage-affecting (fail
counter) and requires owner approval + private PIN entry. It must NOT be
performed without that approval, and the PIN must never be collected/logged.
