# PWN-SENS-FINAL R6 — Phase 1 preflight & enforced exclusivity

Date: 2026-12-15 (Europe/Amsterdam)
Branch: cs/pwn-sens-final (PR #128), HEAD 5ce62114

## Identity / rollback anchor
- boot_id = 7d13c016-6180-4f02-98e6-f70dbf26cff5 (UNCHANGED since R2 — no reboot)
- uname   = 4.14.253-g73727632c863-dirty (hostname intentionally spoofed WIN-CLIENT)
- mcu_name= BCM47752KUB1G, mcu_rev=BR0121080900,BR010, mcu_test=NG,NG,NG
- nuxel_hub_diag = mcu_probe=1 shutdown=1 resetting=1 sensor_state=0x3feff enable=0x0
  (shutdown/resetting are STALE flags from an earlier R2 read; not re-read here)
- No side-effect sysfs reads (mcu_reset, bcm_minidump, nuxel_bringup) performed.

## Deployed R5 tool/watchdog hashes == qualified local source
| file | sha256 |
|---|---|
| /usr/libexec/nuxel/nuxel_bbd_flash | eb836cc42d0af93d9bb4174ffb2553c3516209e7c3f24fdf3dc8ebbc480866d4 |
| /usr/libexec/nuxel/nuxel_bbd_trial_watchdog.py | 5ecc98f1f1a842120b82b654a44e8b8842282b826f1c50e54deebe0db4f49f45 |
| /usr/libexec/nuxel/nuxel_bbd_trial_guard.sh | a11b6bc6ef00bc16f85197271e2c8b80212c02f81eacc6050acc790c8fc08cfc |
| /usr/libexec/nuxel/nuxel_bbd_trial_watchdog.sh | 2c3a5de97b052d0da746f15b7fb9d18a4aab6bafd55399e7d17b3b71394a1e7b |
- Local source hashes (commit 8fefc570) match the three script artifacts byte-for-byte.
- `nuxel_bbd_flash` no-args run on device: container 897113 B, 479 records, BCM47752,
  entry 0x00800161, exit 0 CONTAINER_STRUCTURE_VERIFIED_ONLY (not hardware first light).

## Rail / lease / containment baseline
- GPS_PWR_EN = 0 (gpio145 out lo)
- /run/lock/nuxel-bbd-trial.lease ABSENT (no unresolved recovery lease)
- No systemd unit nuxel-bbd-trial-guard enabled at boot (unit not installed; only
  qualified transient invocation via systemd-run --property=... with ExecStopPost guard)
- No process holds /dev/ttyBCM /dev/bbd_control /dev/bbd_sensor /dev/bbd_patch
- nuxel-gnss-lhd = inactive+disabled; nuxel-ssp-bridge = inactive+masked
- vdd_mcu_1p8 enabled (never touched by the trial)
- sshd.service active (independent of the trial unit)

## Enforced exclusivity (reversible)
Residual gap in R5 was confirmed live: `nuxel-http-bridge.service` (active, enabled)
hosts GnssProvider.power_rail() which can write GPS_PWR_EN via an explicit
`location gnss-power` API call requiring location:manage. Present inactivity is not
exclusivity.
Enforced before S1 through a reversible, dependency-checked mechanism:
- Saved original state under /run/nuxel-exclusivity-r6/ (bridge-was-active=active,
  bridge-was-enabled=enabled, copy of original unit)
- `systemctl stop nuxel-http-bridge.service`
- `systemctl mask --runtime nuxel-http-bridge.service` (runtime-only symlink to
  /dev/null in /run/systemd/system; disappears on reboot, no persistent change)
- Verified: bridge inactive, mask symlink present, rail still 0, sshd active,
  gnss-lhd/ssp-bridge inactive, no transport holders.
- No hard dependency: `systemctl list-dependencies --reverse` shows only Wants (web
  and multi-user); RequiredBy empty. Recovery path (SSH + manual rail=0 + guard) is
  independent of the bridge.
