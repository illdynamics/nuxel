# PWN-SENS-FINAL R4 — S1 preparation (w0 gate fix + deployment)

Date: 2026-12-15 (Europe/Amsterdam)

## Critical correctness fix: --rom-probe w0 identity gate

Audit of nuxel_bbd_flash.c found that --rom-probe returned ROM_IDENTIFIED
(exit 10) for ANY CRC-valid RPC id=3, len=12 GetVersion reply, WITHOUT
comparing w0 against the pinned ASIC (EXPECT_ASIC 0x004775B0). This could have
produced a false first-light claim from a wrong-version hub reply.

FIX: the shared ROM phase now requires sess.version_w0 == EXPECT_ASIC before
--rom-probe returns EXIT_ROM_IDENTIFIED (10). A CRC-valid id-3 reply with a
wrong w0 returns EXIT_VERSION_MISMATCH (8). S2 confirmation already enforced
the same gate; S1 now matches the documented success criterion.

Added regression: test_rom_w0_identity_gate() in
tests/test_nuxel_bbd_negative.c. Full `make clean check` remains green.

## Rebuilt + redeployed aarch64 binary

- Rebuilt nuxel_bbd_flash (aarch64, /opt/homebrew/bin/aarch64-linux-gnu-gcc).
- New SHA-256: acfa1524e19060d673d4cade23e2809ef4d0d784232d541d0b347aac608c09ca
- Old (pre-fix) SHA-256: a3e47e9fbf629d9d68804f110f88155dba285ff0d33969c5e38126adeb521178
- Deployed to /usr/libexec/nuxel/nuxel_bbd_flash; old preserved as
  nuxel_bbd_flash.bak-r4-pre-w0fix.
- On-device no-args run: container 897113 B, 479 records, BCM47752,
  entry 0x00800161, exit 0 CONTAINER_STRUCTURE_VERIFIED_ONLY (no hardware I/O).
- GPS_PWR_EN remained 0 across deployment (no side effects).

## Watchdog/guard deployment (reversible userspace)

Installed to /usr/libexec/nuxel/:
- nuxel_bbd_trial_watchdog.sh (entry point)
- nuxel_bbd_trial_watchdog.py (lease-writing supervisor)
- nuxel_bbd_trial_guard.sh (ownership-gated ExecStopPost recovery)

Smoke-tested on-device with mock rail: energize -> child exit 7 -> rail
restored 0 -> lease removed; guard NO_ACTION without lease. No hardware touch.

## Ready for S1 authorization

All trial prerequisites from Phase 2 (containment) + Phase 3 (rebaseline) +
this w0 fix are now GREEN. S1 remains separately owner-authorized.
