# Gatekeeper TA deployment gap — decisive finding (2026-12-14)

Target: SM-G975F beyond2lte, Exynos9820, QBT2000, TEEGris 3.1.0.0. Read-only
reconciliation + non-mutating reverse-engineering. No credential, token, key or
secure-store mutation.

## Conclusion

The reference runtime's `/vendor/tee/` (compatibility chroot) contains ONLY the
FINGERPRINT TA (`00000000-0000-0000-0000-46494e474502`) and the four tzts_daemon
driver TAs. The Secure-World APP TAs required by the enrollment authorization
chain are NOT deployed there, although they exist unchanged in the owner's own
version-matched vendor image (`G975FXXSEFUL1`).

## Verified inventory (read-only)

Vendor image `/tee` (debugfs, G975FXXSEFUL1-analysis/files/vendor.raw.img):

| UUID tail      | role                 | size     |
|----------------|----------------------|----------|
| 46494e474502   | FINGE (fingerprint)  | 3,480,597 |
| 474154454b45   | GATEKE (Gatekeeper)  | 19,917   |
| 4b45594d5354   | KEYMST (KeyMaster)   | 412,993  |
| 000000534b4d   | SKM (Secure KeyM)    | 268,149  |
| 564c544b5052   | VLTKPR (VaultKeeper) | 248,521  |
| 5354494d4552   | STIMER (SecureTimer) | 109,953  |
| 505256544545   | PRVTEE               | 292,480  |
| 535355504341   | SSUPCA               | 142,397  |
| 50524f4341     | PROCA (process)      | 158,541  |
| ffffffff...0030 | ROOT TA              | 242,533  |
| ... others      | (SST/etc)            | ...      |

Device chroot `/root/fp-ree-shim/rootfs/vendor/tee/` (ls, today):

- 00000000-0000-0000-0000-46494e474502  (FINGE only)
- driver/ (4 SST/MST/Sboxdv/VLTKDV driver TAs)
- tui/ (EMPTY)

Missing from the runtime: GATEKE, KEYMST, SKM, VLTKPR, STIMER, PRVTEE, SSUPCA,
PROCA, ROOT, and the rest.

## Why this is the precise blocker

The FINGERPRINT TA (SEC3-wrapped ELF) discloses, verbatim, that it opens
`dev://gatekeeper_driver` in Secure World and calls GetKey/CreateAuthToken/
IntegrityCheckAuthToken on the GATEKE TA to mint/verify the 69-byte
hw_auth_token_t. The GATEKE TA registers `dev://gatekeeper_driver` via
TEES_RegisterDriver when it is opened (TA_OpenSessionEntryPoint -> gk_reg_drv
-> TEES_RegisterDriver, confirmed by disassembly of the GATEKE TA image).

The app TAs are loaded on demand by tzdaemon's image loader (verified live:
tzdaemon.log shows "name of requested image: .../46494e474502; cmd type 1;
Found file://vendor/tee/..."). Because GATEKE/KEYMST/etc are not present in the
chroot /vendor/tee, no normal-world session can open them, so
dev://gatekeeper_driver is never registered and the FINGERPRINT TA cannot obtain
a gatekeeper HMAC key.

## Smallest actionable next step

1. Deploy the owner's own unmodified, Samsung-signed app TA images (GATEKE, KEYMST,
   SKM, VLTKPR, STIMER, and any required dependencies) into the isolated chroot
   /vendor/tee/ (normal-world file placement only; no patch, no secure-EFS write).
2. Open a GATEKE TA session with the native glibc client; observe Secure World
   gk_reg_drv / TEES_RegisterDriver trace (non-mutating).
3. Re-open the FINGERPRINT TA and issue BAuth_Hat_OP / GetKey to confirm
   dev://gatekeeper_driver is now reachable (non-mutating), or observe the
   "GetKey Failed to connect to gatekeeper" diagnostic disappear.
4. Only after that, implement the legitimate Gatekeeper HAL client path
   (gk_enroll/gk_verify) to mint a genuine hw_auth_token_t after private owner
   PIN verification, behind the owner approval gate.

## Non-claims

No TA was patched, downgraded, or forged. No credential, key, token or secure
store was mutated. This is file placement + session-open qualification only.
