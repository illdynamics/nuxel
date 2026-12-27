# PWN-SENS-FINAL R5 — Phase 3 rebaseline & exclusive ownership (read-only)

Date: 2026-12-15 (Europe/Amsterdam)
Branch: cs/pwn-sens-final (PR #128)
Method: SSH ZeroTier, source-audited read-only paths ONLY.

## Live identity (captured fresh, no reboot since R2/R3/R4)

- boot_id=7d13c016-6180-4f02-98e6-f70dbf26cff5 (UNCHANGED — no reboot)
- uname=4.14.253-g73727632c863-dirty (spoofed WIN-CLIENT hostname)
- mcu_name=BCM47752KUB1G
- mcu_rev=BR0121080900,BR010
- mcu_test=NG,NG,NG                        (application firmware ABSENT)
- nuxel_hub_diag=mcu_probe=1 shutdown=1 resetting=1 sensor_state=0x3feff enable=0x0
  (shutdown=1/resetting=1 are STALE flags from R2 mcu_reset read; not live)
- GPS_PWR_EN=0
- /dev/bbd_patch sha256=0b53f3b04bfb3d5c19727aac1e33e7a44693a2c01be37bfd1ea3b0ef4e859d72
- transport holders on /dev/ttyBCM /dev/bbd_control /dev/bbd_sensor /dev/bbd_patch: NONE

## Side-effect nodes deliberately NOT read
mcu_reset, bcm_minidump, nuxel_bringup, reset_info, mcu_sleep_test, ssp_flush,
sensor_dump, and any store attribute that could cycle vdd_mcu_1p8.

## Exclusive ownership (GNSS HTTP bridge)

- nuxel-http-bridge.service = ACTIVE; hosts GnssProvider.power_rail() which
  writes GPS_PWR_EN directly.
- Sandbox inspection: ProtectSystem=strict + ReadOnlyPaths=/ do NOT make /sys
  read-only (sysfs is a separate rw mount). So the bridge CAN write the rail in
  its namespace. The residual ownership gap in R4 is CONFIRMED, not just risk.
- Current quiescence: location policy = {"enabled": false}; interface state
  statusbar = location:false / location_state:disabled; gps rail = 0; no
  location consumer holds a lease; no /dev/ttyBCM holder. GnssProvider.acquire()
  returns LOCATION_DISABLED under this state, so no automatic power-on.
- Residual (honest): an explicit location:manage capability grant on
  location.gnss-power could still write the rail even with location disabled.
  Operator instruction for the trial: do not use any location feature.

## Coordination with GNSS PR #127 (cs/pwn-gnss-final)
PR #127 targets the same BCM47752 MCU / GPS_PWR_EN / /dev/ttyBCM. It carries its
own (R3-era) trial wrapper without a cross-process lease. This PR (#128) does
not modify the bridge; exclusivity for the single S1 trial is established by:
(1) the already-quiesced location policy + no location:manage consumer,
(2) no /dev/ttyBCM holder, (3) the supervisor's exclusive flock + pending-lease
refusal, and (4) owner-supervised single attempt. No permanent GNSS change.

## Readiness
Same known MCU-crashed state as R3/R4. Firmware and executable hashes match
pinned values. Ready to present S1 to the physically-present owner.
