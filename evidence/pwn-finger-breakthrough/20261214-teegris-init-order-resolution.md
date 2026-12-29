# TEEGris initialization-order resolution (section 7)

Date: 2026-12-14. Branch: cs/pwn-finger-breakthrough. Read-only evidence
synthesis; no device mutation, no live storage write, no reboot, no flash.

## Question resolved

Prior docs contained a contradiction about the Normal-World service
startup order:

- Earlier stock-Samsung evidence: tzdaemon (trusted-storage relay) readiness
  precedes tzts_daemon (secure-driver loader) startup.
- One later breakthrough note asserted the reverse: "tzts_daemon loads
  SST/VLTKDV/Sboxdv driver TAs -> tzdaemon initializes storage".

## Decisive source

The original, version-matched Samsung service configuration is authoritative:

- G975FXXSEFUL1 vendor image (build fingerprint
  samsung/beyond2ltexx/beyond2:11/RP1A.200720.012/G975FXXSEFUL1:user/release-keys,
  Android 11 / SDK 30) — this exactly matches the target bootloader EFUL1.
- File: /etc/init/teegris_v3.rc (vendor image), byte-identical in the
  independently recovered
  nuxel-pwn-fp-work/extracted/teegris_v3.rc and
  G975FXXSEFUL1-analysis/vendor-extracted/etc_init_teegris_v3.rc.

## Authoritative ordering (verbatim semantics)

```
on post-fs
    mkdir /mnt/vendor/efs/tee 0700 system system
    mkdir /dev/socket/iwt 0770 system system
    mkdir /dev/socket/iwt/ca 0770 system system
    start tz_service                       # /vendor/bin/tzdaemon  (storage relay)
    start tz_msg_recv                      # /vendor/bin/tz_message_receiver (debug)
    wait_for_prop vendor.tzdaemon Ready    # storage-readiness gate
    setprop vendor.TEEGRIS.loaded true
    write /proc/iccc_ready 1
    start tzts_service                     # /vendor/bin/tzts_daemon (driver loader)
    wait_for_prop vendor.tzts_daemon Ready
```

Result: **tzdaemon (trusted-storage relay) starts and reports Ready FIRST,
then tzts_daemon (secure-driver loader) starts SECOND.** The later
"driver loader before storage" note was an unsupported guess and is corrected.

## Distinct milestones (must not be conflated)

These are NOT interchangeable stages:

| # | Milestone | Triggered by | Gate |
| - | --------- | ------------ | ---- |
| 1 | Android post-fs | kernel start, archive deploy of /system|/vendor | init rc runs |
| 2 | Secure storage init (srt) | tz_service (tzdaemon) | vendor.tzdaemon Ready |
| 3 | TEEGris loaded flag | setprop after (2) | vendor.TEEGRIS.loaded |
| 4 | ICC ready (SWd handshake) | write /proc/iccc_ready 1 after (2) | SWd observes |
| 5 | Secure-driver (TA) load | tzts_service (tzts_daemon) AFTER (2) | vendor.tzts_daemon Ready |
| 6 | Fingerprint TA availability | follows (5) secure-world verifier load | TA UUID open |
| 7 | Fingerprint session authorization | Keystore/secure-world policy | key auth proof |

## Implications for implementation

- A native tzdaemon must publish readiness BEFORE the driver-loader stage; the
  storage relay does not depend on the driver TAs already being loaded by
  tzts_daemon. Any implementation that unconditionally loads every driver TA
  before storage starts does NOT match stock and must not be treated as correct.
- tzts-loader.c (our experimental driver loader) is a LATER stage (milestone 5),
  not an early step. Its loop-over-directory behavior must be gated on storage
  readiness (vendor.tzdaemon Ready) before it is ever considered for a live run.
- The FINGERPRINT TA session (milestone 6/7) is downstream of both.

## Preserved invariants

No live run, no vendor mount, no storage write, no reboot. Production EFS
(/mnt/vendor/efs, /dev/sda3) remains ro and unmodified. This is documentation
+ evidence synthesis only.
