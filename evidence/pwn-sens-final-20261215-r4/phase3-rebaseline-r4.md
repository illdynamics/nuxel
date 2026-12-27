# PWN-SENS-FINAL R4 — Phase 3 rebaseline (no side-effect nodes)

Date: 2026-12-15 (Europe/Amsterdam)
Method: SSH ZeroTier, source-audited read paths ONLY. Did NOT read mcu_reset,
bcm_minidump, nuxel_bringup, reset_info, mcu_sleep_test, ssp_flush, sensor_dump,
or any store attribute that could cycle vdd_mcu_1p8. No boot/rail action taken.

## Live state (captured 2026-12-15T12:33:50Z)

- boot_id=7d13c016-6180-4f02-98e6-f70dbf26cff5 (UNCHANGED since R2/R3 — no reboot)
- uname=Linux WIN-CLIENT 4.14.253-g73727632c863-dirty #6 SMP PREEMPT aarch64 (spoofed hostname)
- uptime=4243s (~1h11m)
- mcu_name=BCM47752KUB1G, mcu_rev=BR0121080900,BR010
- mcu_test=NG,NG,NG   <= application firmware ABSENT
- enable=0, enable_irq=0, sensor_state=(empty)
- nuxel_hub_diag=mcu_probe=1 shutdown=1 resetting=1 sensor_state=0x3feff enable=0x0 shub_irq=443
  (shutdown/resetting are STALE flags from R2 mcu_reset read side-effect, not live)
- accel raw_data=0,0,0 (vendor STM, cal -2 0 0 0) ; gyro raw_data=0,0,0 (vendor STM)
- GPS_PWR_EN=0 (out lo)
- /dev/bbd_patch sha256=0b53f3b04bfb3d5c19727aac1e33e7a44693a2c01be37bfd1ea3b0ef4e859d72 (matches pinned)
- services: orientationd=active, ssp-bridge=inactive(masked), gnss-lhd=inactive(disabled)
- nuxel-http-bridge=active BUT no rail lease, no ttyBCM/bbd holder (see below)
- holders on /dev/ttyBCM /dev/bbd_control /dev/bbd_sensor /dev/bbd_patch: NONE
- IRQ 441 ttyBCM=0 edges; IRQ 443 ssp-shub-int=1 edge
- tools hashes match pinned: flash a3e47e9f…, download b5ff92f5…, host 75867281…

## Exclusive ownership verification (including GNSS HTTP API)

- No process holds ttyBCM/bbd_control/bbd_sensor/bbd_patch (fuser empty).
- nuxel-http-bridge.service ACTIVE but has NO rail lease in /run, /var/run,
  /run/lock (grep for power_rail/GPS_PWR_EN/lease found none).
- GPS_PWR_EN value=0; no active GNSS rail assertion.
- Residual ownership gap (honest): nuxel-http-bridge can write GPS_PWR_EN via
  its GnssProvider.power_rail API under an explicit user lease. It does not hold
  one now, but the operator must not use location features during the trial.

## Hypotheses kept separate (as required)

1. ROM readiness timing — UNRESOLVED (no source-backed gating; autobaud is a
   bounded blind attempt, per SSP-06_01-TIMING-EVIDENCE.md).
2. SPI transport — reachable (prior R2/R3 TX observed), RX all ones not decoded.
3. Power domain — GPS_PWR_EN=0 at rest; vdd_mcu_1p8 enabled (untouched).
4. Application availability — ABSENT (mcu_test=NG,NG,NG; "MCU Bin is crashed").

## Conclusion

Same known-good MCU-crashed state as R3. No side-effect node read. Transport,
power, timing and app-availability are treated as independent hypotheses.
Watchdog/systemd containment is qualified (Phase 2). Ready to present S1.
