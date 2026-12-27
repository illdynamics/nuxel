# PWN-SENS-FINAL R6 — Phase 4 status: SSP transport handoff / sensor streaming gate

Date: 2026-12-15 (Europe/Amsterdam)
Branch: cs/pwn-sens-final (PR #128)

## Proven on real hardware this session
- S1: BCM47752 boot-ROM first light, exit 10 ROM_IDENTIFIED, w0=0x004775b0
  (see phase2-s1-success.md).
- S2: RAM firmware download (479/479 MemoryWrite ACKed) + StartScratchApp +
  ServiceStart + post-start autobaud/sync + confirmation GetVersion
  w0=0x004775b0, ESW:READY, exit 0 (see phase3-s2-application-first-light.md).

## Phase 4 — what still has to be built/qualified (NOT yet achieved)
Genuine accelerometer/gyroscope streaming and Auto rotation are not yet proven.
The remaining work is the native SSP transport handoff that bridges the kernel's
SSP state machine and the running application firmware:

1. **Owner/rail lifetime.** `nuxel_bbd_flash --flash` runs under the bounded
   watchdog which restores GPS_PWR_EN=0 on exit (the app firmware is RAM-only
   and is lost at power-off). For streaming, the powered session must persist
   across: firmware download → app start → kernel SSP init → sensor enable →
   sample capture, within one bounded supervisor run.
2. **Kernel SSP initialization needs the peer handoff.** After ESW:READY,
   `callback_bbd_on_mcu_ready(true)` queues `bbd_mcu_ready_work_func`:
   - `ssp_enable(data, true)`;
   - `wait_for_completion_timeout(&mcu_init_done)` — the app sends
     `MSG2AP_INST_SENSOR_INIT_DONE` (observed in S2: "[SSPBBD] Sensors of MCU
     are ready!");
   - `initialize_mcu()` sends AP→MCU `ssp_msg` frames via `bbd_do_transfer()`.
   In **peer mode** (`/dev/bbd_sensor` held open) the kernel pushes
   `[u16 total][9-byte ssp_msg][payload]` to `/dev/bbd_sensor` for the peer;
   in non-peer mode it queues `[u16][9B ssp_msg]` to `/dev/bbd_sensor` for lhd.
   With no userspace peer reading that node, the AP→MCU `ssp_msg` never
   reaches the app → S2 logs showed `bbd_do_transfer(): completion is timeout!`
   and `initialize_mcu - MCU is not working` right after the rail was restored.
3. **Peer → transport.** In the deployed kernel, `/dev/bbd_sensor` peer writes
   feed `bbd_nuxel_peer_rx()` → `callback_bbd_on_packet()`; MCU→AP arrives by
   `bcm_on_packet_received()` → (peer active) `bbd_nuxel_peer_rx()` or
   (non-peer) ttyBCM read buffer → `bbd_parse_asic_data` → TL -> RPC id 33
   (IRpcSensorResponse_Data: u16 size + data) → `parse_dataframe`.
   The AP→MCU direction (peer frame to `ssp_msg` over `/dev/ttyBCM` with the
   correct TL/RPC envelope) must be completed/qualified in the bridge. The
   currently deployed `nuxel-ssp-bridge` writes raw peer frames; the repo
   version does not forward bytes. Neither is yet verified against a live app.
4. **Sensor enable.** After a successful `initialize_mcu`, write `1` to
   `/sys/class/sensors/ssp_sensor/nuxel_stream` (enables ACCELEROMETER_SENSOR +
   GYROSCOPE_SENSOR through the normal enable path and arms shub-int).
5. **Fresh-sample proof.** Read `/sys/class/sensors/accelerometer_sensor/raw_data`
   and `/sys/class/sensors/gyro_sensor/raw_data` (and IRQ/counter state) across
   physical poses; verify hardware timestamps/counters, units (accel LSM6DSO
   1g scale, gyro 0.07 dps/LSB), mount matrix, then calibration and the Auto
   rotation acceptance in a separate owner-supervised test.

## Device state after R6
- boot_id unchanged (no reboot), GPS_PWR_EN=0, no trial lease, 0 failed units.
- nuxel-http-bridge restored (active/enabled); nuxel-gnss-lhd disabled/inactive;
  nuxel-ssp-bridge still masked/inactive (unchanged from baseline).
- Deployed tool `/usr/libexec/nuxel/nuxel_bbd_flash` sha256 cd971697… (S2
  success build); prior builds preserved on device (.bak-r6-*).
- Repo: S1/S2 fixes + offline tests + evidence committed and pushed to
  cs/pwn-sens-final (PR #128 kept draft).
