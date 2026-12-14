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
