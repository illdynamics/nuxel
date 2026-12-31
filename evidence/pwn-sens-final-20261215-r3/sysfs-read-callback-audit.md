# SYSFS READ/STORE CALLBACK AUDIT — deployed kernel 4.14.253-g73727632c863-dirty #6

Source tree: /root/usbc-kernel-candidate (deployed kernel, built Dec 5 17:07)
Reviewed on 2026-12-15 R3 before any live diagnostics.

## Attributes with SIDE EFFECTS on READ (must NOT be read casually)

| sysfs node | mode | actual behavior on READ | hazard |
|---|---|---|---|
| mcu_reset | 0444 | mcu_reset_show() sets data->intendedMcuReset=true then calls reset_mcu(data) | **READ TRIGGERS MCU RESET** |
| bcm_minidump | 0440 | bcm_minidump_show() memset(data->resetInfo,0,...) after formatting | READ DESTROYS accumulated reset info |
| reset_info | 0440 | reset_info_show() reads data->resetInfo (does NOT clear data->resetInfo, only local resetString) | safe read, but shares state with bcm_minidump |

## Attributes with SIDE EFFECTS on STORE (write-only or rw)

| sysfs node | mode | behavior |
|---|---|---|
| enable | 0664 | set_sensors_enable() adds/removes sensors via SPI |
| enable_irq | 0664 | set_enable_irq() reset_mcu() + debug timer, or ssp_enable(0) |
| ssp_flush | 0220 | set_flush() SPI flush write |
| mcu_test | 0664 | mcu_factorytest_store("1") does SPI MCU_FACTORY read |
| mcu_sleep_test | 0664 | store does SPI sync MCU_SLEEP_FACTORY w/ 10000ms |
| data_injection_enable | 0664 | store does SPI data-injection mode write |
| ssp_control | 0220 | set_ssp_control() SPI hall-ic / debug-time toggles |
| sensor_dump | 0664 | store requests sensor dump |
| nuxel_bringup | 0200 | set_nuxel_bringup("1") -> nuxel_ssp_bringup_hw() |
| nuxel_stream | 0200 | set_nuxel_stream("1") -> nuxel_ssp_start_stream() |
| mcu_power | 0664 | set_mcu_power() force-disable/force-enable vdd_mcu_1p8 |

## CRITICAL: nuxel_ssp_bringup_hw() has AUTOMATIC RAIL-CYCLE FALLBACK

File ssp_bbd.c:91-176. On initialize_mcu() != SUCCESS it AUTOMATICALLY:
  1. regulator_force_disable(vdd_mcu_1p8)   (RAIL DROP)
  2. msleep(120)
  3. regulator_force_enable(vdd_mcu_1p8)   (RAIL RAISE)
  4. msleep(300)
  5. retry initialize_mcu()

This is the "unapproved fallback behavior" the handoff warned about. It is reached
by the sysfs `echo 1 > nuxel_bringup` path (write-only 0200) and is NOT guarded by
any "owner authorized" flag. It force-cycles the shared GNSS rail automatically.

Writing nuxel_bringup while the MCU app firmware is absent (current state) would
guarantee a rail force-cycle. NEVER write nuxel_bringup without separate owner
authorization.

## CRITICAL: mcu_power write is also a rail force-cycle

ssp_sysfs.c:554-638 set_mcu_power(). `echo 0 > mcu_power` = regulator_force_disable
(rail actually falls). `echo 1 > mcu_power` = regulator_force_enable. This is reachable
by any root write. Do not use it during passive baseline.

## SAFE read-only attributes (no side effect)

- mcu_name, mcu_rev (0444) - pure reads
- sensor_state (0444) - sprintf of data->sensor_state
- nuxel_hub_diag (0444) - reads counters; calls nuxel_ssp_bcm_diag() which only pr_info
- enable (0664 read path) - show_sensors_enable() just reads atomic64
- enable_irq (0664 read) - show_enable_irq() reads !bSspShutdown
- mcu_power (0664 read) - show_mcu_power() reads regulator_is_enabled (logs too)
- mcu_test (0664 read) - mcu_factorytest_show() read-only; when bSspShutdown=true returns "NG,NG,NG" without SPI
- accelerometer_sensor/raw_data, gyroscope_sensor/raw_data - IIO reads

## Verified existing baseline bug

Previous sessions read mcu_reset (triggering reset_mcu) and bcm_minidump (clearing
resetInfo). The dmesg "[SSP]: reset_mcu" + "[SSP] lhd is NULL or resetting" lines in
the R2 baseline were CAUSED BY reading mcu_reset, not by the MCU spontaneously
resetting. This is an audit artifact, not device behavior. Confirmed by code read.
