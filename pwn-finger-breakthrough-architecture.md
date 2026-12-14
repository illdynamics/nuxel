# PWN FINGER BREAKTHROUGH — architecture

Base: 7d83af16. Target: SM-G975F beyond2lte, Exynos9820, QBT2000 ultrasonic,
TEEGris 3.1.0.0 (6b39a86d / 2021-08-12).

## Verified data-flow (primary sources)

```
 QBT2000 hw  --spi(secure-mode)-->  Secure World (TEEGris)
                                       |
                          +------------+------------------+
                          | FINGERPRINT TA (FINGE\02)     |
                          |   TEES_SPI* acquisition,      |
                          |   enrollment, match, delete   |
                          +------------+------------------+
                                       | GP TEEC (invoke command)
                          +------------+------------------+
                          | SST storage driver TA         |  (secure storage,
                          | VLTKDV vault-key TA           |   encrypted obj_info/
                          | GATEKEEPER proxy TA           |   obj_attr/data_chunk)
                          +------------+------------------+
                                       ^
         /dev/tzdev + /dev/tziwsock    |  iw_messages.h wire ABI
                                       |
        Normal World (Nuxel glibc OR minimal Bionic compat)
                                       |
         +-----------------------------+--------------------+
         | tzts_daemon  -> TEECS_OpenSession(load signed TAs)|
         | tzdaemon     -> trusted-storage REE relay         |
         |                 (TS_CMD_* <-> srt files)          |
         | libteecl.so  -> GP TEEC/TEECS client over tzdev   |
         | libiwt.so    -> inter-world talk listener         |
         +------------------------+--------------------------+
                                  |
                    Native Nuxel Biometric Broker (fail-closed)
                                  |
                  Settings / Lockscreen (PIN fallback authoritative)
```

The normal-world QBT2000 kernel driver is a control/GPIO proxy only
(4-byte finger-up/down events, no image data). Raw acquisition and matching are
Secure-World-only. Confirmed by qbt2000_common.c compile structure (NO write/
mmap/read-image; ENFORCE_SENSORS_FPRINT_SECURE), secure-mode DTS, SMC fast-call
power/CS ownership, and the TA's TEES_SPI* imports.

## Component classification

| Component | Signed? | Worlds | Reuse | Deps |
| --------- | ------- | ------ | ----- | ---- |
| tzdaemon | no (normal) | REE relay | original OR glibc port | libteecl+uuid+log+Bionic libc |
| tzts_daemon | no (normal) | REE loader | original OR glibc port | libteecl+iwt+uuid+log+Bionic |
| libteecl.so | no (normal) | REE client | original OR glibc port | liblog+libc(Bionic)+dl |
| libiwt.so | no (normal) | REE socket | original OR glibc port | liblog+libc(Bionic) |
| SST/VLTKDV/GATEKEEPER TA | SEC2/SEC3 signed | Secure | MUST reuse (never patch) | loaded by tzts_daemon |
| FINGERPRINT TA | SEC3 signed | Secure | MUST reuse (never patch) | loaded/opened by UUID |
| Nuxel provider/broker | ours | REE | fail-closed | glibc/native |

## Two-stage plan

### Startup order (authoritative, teegris_v3.rc)

tzdaemon (trusted-storage relay) -> vendor.tzdaemon Ready ->
vendor.TEEGRIS.loaded + /proc/iccc_ready 1 -> tzts_daemon (secure-driver loader)
-> vendor.tzts_daemon Ready -> fingerprint TA availability. Storage readiness
precedes driver loading; do not invert this. See
evidence/pwn-finger-breakthrough/20261214-teegris-init-order-resolution.md.

### Stage 1 — Working reference (Route B, highest priority)
Run the original tzdaemon + tzts_daemon + libteecl/libiwt inside a minimal,
isolated Bionic compatibility environment hosted by Nuxel. Establish storage
readiness + secure-driver load + fingerprint TA acceptance as a working
reference. Only then is secure enroll/match/unlock genuinely reachable.

### Stage 2 — Native migration (Route A/E)
Reimplement libteecl + tzts_daemon + tzdaemon in glibc against the GPL wire
ABI (drivers/misc/tzdev). The native probe already proves context
init/finalize/prepare transport. Replace compatibility components incrementally,
preserving authorization + security, with regression tests at each step.

## Invariants (non-negotiable)

- Never patch/downgrade signed trustlets or disable signature verification.
- Never impersonate a trusted identity or forge attestations.
- Preserve existing /mnt/vendor/efs/tee/srt content and Secure-World keys.
- No storage-reset, no credential mutation as a shortcut.
- Production provider stays fail-closed until a genuinely qualified backend.
- PIN fallback stays authoritative; network + SSH preserved.
- No routine reboot/flash; isolated deploy + owner approval for any live run.

## Update — 2026-12-14 (night, enrollment authorization resolved)

### Verified authorization chain (primary, non-mutating RE)

The FINGERPRINT TA (SEC3-wrapped ELF, partially plaintext) discloses verbatim
that it binds enrollment/authentication to a 69-byte AOSP `hw_auth_token_t`
whose HMAC key is minted/held only in Secure World:

```
FINGERPRINT TA --dev://gatekeeper_driver--> GATEKE (Gatekeeper TA)
                 GetKey -> CreateAuthToken/IntegrityCheckAuthToken (HMAC+memcmp)
```

Consequently the authorization chain is now fully characterized (was previously
only "Gatekeeper dependency"):

```
owner PIN (private) -> GATEKE verify (hal_pwd_hmac, KEYMST-derived key)
                        -> hw_auth_token_t (69 B, HMAC'd)
                        -> FINGERPRINT TA BAuth_Enroll_Init (IntegrityCheckAuthToken)
                        -> genuine enrollment
```

The GATEKE TA is a standard AOSP H/W Gatekeeper (`gk_enroll`/`gk_verify`,
`TEES_DeriveKeyKDF`, KEYMST-backed) and registers as a Secure-World driver via
`SEC_FRgk_drv_open`/`gk_reg_drv`; the compatibility chroot currently loads only
the four driver TAs (SST/VLTKDV/Sboxdv/MST), so the GATEKE driver path is the
missing runtime component for `GetKey`.

### Correction to prior uncertainty

The earlier note "the exact binding of the fingerprint TA's token HMAC secret is
the remaining RE target and must not be guessed" is now RESOLVED: the HMAC key is
obtained live from the GATEKE driver inside Secure World, not replicated in the
normal world.
