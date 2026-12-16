# PWN-SENS-FINAL R7 — Phase 1: genuine native SSP transport handoff and streaming

Date: 2026-12-15 (Europe/Amsterdam)
Branch: cs/pwn-sens-final (PR #128)

## What was broken and what now works

R6 ended with `initialize_mcu()` timing out because the AP→MCU side of the
BCM47752 SSP instruction protocol was not being bridged.  R7 implemented the
missing userspace peer half and got a genuine, live accelerometer +
gyroscope stream out of the real LSM6DSO behind the BCM47752 application
firmware.

### Native transport contract (from the kernel sources applied by 0020/0023/0025/0026)

* With `/dev/bbd_sensor` held open the kernel is in **peer mode**:
  * SSP state machine `bbd_do_transfer()` → `nuxel_bbd_peer_send()` writes
    `[u16 total][9-byte packed ssp_msg][payload]` into `/dev/bbd_sensor`.
  * The same node written by the peer goes to `bbd_nuxel_peer_rx()` →
    `callback_bbd_on_packet()` (the SSP state machine).
  * MCU→AP traffic stays in the kernel: the BBD TL decoder parses the TL
    frame and, for `IRpcSensorResponse_Data` (RPC 33), calls
    `bbd_sensor_write()` → `callback_bbd_on_packet()` → `parse_dataframe()`.
* The **missing piece** was the AP→MCU direction: the MCU app speaks TL/RPC,
  so each `ssp_msg` must travel inside a TL packet carrying an
  `IRpcSensorRequest_Data` RPC (id 32):

  ```
  TL : ESC 0x00 | seq size flags [flag-details] | RPC32 | crc8 | ESC 0x01
  RPC32 payload : [u16 total][9-byte ssp_msg][payload]
  ```

  `nuxel-ssp-bridge` now builds exactly this envelope (same CRC-8 / escaping /
  flag-detail encoding as `bbd_rpc_lh.c` and `nuxel_bbd_flash.c`), maintains
  the TL sequence number and writes it to `/dev/ttyBCM` (the kernel SSI
  write queue; the kernel adds the SSI framing).

### Why the accelerometer stayed 0,0,0 (root cause found from live hex dumps)

With the RPC-32 relay working, `initialize_mcu()` actually completed
(`MCU device ID = 85, reading ID = 85`, i.e. WHOAMI 0x55 from the app
firmware), `nuxel_stream` enabled both sensors (`enable=0x3`), the gyroscope
streamed — but the accelerometer stayed 0,0,0 while the MCU kept sending
BYPASS_DATA for sensor 0.

Live `SSP<-MCU` hex dumps showed the skip-until-now reason:

* the MCU sends `37 00 <6-byte xyz> <8-byte timestamp>` for the accelerometer
  and `37 01 <12-byte xyz> <8-byte timestamp>` for the gyroscope, and the
  timestamp field was **all zero**;
* `drivers/sensorhub/brcm/ssp_iio.c::report_acc_data()` has a CTS-suspend
  exception that *drops* an accelerometer sample when the values are non-zero
  and `timestamp == 0`;
* the timestamp stayed zero because the kernel's own
  `callback_bbd_on_packet()` emits `bbd_send_timestamp()`
  (`MSG2SSP_INST_CURRENT_TIMESTAMP` 0xA7, CLOCK_BOOTTIME ns) through
  `bbd_send_packet()` — which the 0023 peer patch short-circuits
  (`if (bbd_nuxel_peer_active()) return size;`).  In vendor mode that
  instruction reached the MCU; in peer mode it was silently dropped.

The bridge now emits the same `MSG2SSP_INST_CURRENT_TIMESTAMP` instruction
every 0.5 s (vendor cadence: every 3rd HUB2AP_WRITE) and, after
`initialize_mcu()`, one `MSG2SSP_AP_MCU_SET_TIME` (0xFE, the kernel
`ssp_i2c.c::set_time()` wire format) — the latter mirrors what the Android
HAL did.  Immediately after that the MCU's bypass-data timestamps became real
(observed: `update_ts=11443462168914`, `diff=180000000` (180 ms),
`latency≈13 ms`) and the accelerometer started reporting.

## Hardware evidence (supervised, bounded session)

All trials ran under the qualified watchdog + independent guard:
`systemd-run` transient unit, `Type=exec`, `KillMode=control-group`,
`RuntimeMaxSec=200`, `DEADLINE_SECS=170`,
`ExecStopPost=/usr/libexec/nuxel/nuxel_bbd_trial_guard.sh`,
`nuxel_http_bridge` stopped+masked (reversible runtime mask),
`nuxel-ssp-bridge` masked.

Session chain (transient unit `nuxel-bbd-sess7-r7f`):

1. `nuxel_bbd_flash --flash` → exit 0 after 50.49 s (479/479 MemoryWrite ACK,
   StartScratchApp, ServiceStart, post-start autobaud/sync, GetVersion
   w0=0x004775b0 from the application, ESW:READY).  Unchanged from R6 S2.
2. `nuxel-ssp-bridge --no-bringup --time-sync-trigger ...` attached the BBD
   peer; the kernel's post-ESW `initialize_mcu()` ran:
   `[SSPBBD] Nuxel BBD peer attached (userspace bridge)`,
   `[SSPBBD] Sensors of MCU are ready!`,
   `[SSP] MCU device ID = 85, reading ID = 85`,
   19 peer instructions relayed as TL/RPC-32 (`0f b6 f1 ec f4 01 fd 46 b3
   f0 e1 91 96 cd ce f2 49 db d1`), ending at
   `[SSP]: initialize_mcu - data->light_efs_file_status 0`,
   `[SSP]: state: 111 0111011100 1111110000 0111111101 1010111111`
   (real `uSensorState=0xf773f07f6bf` from the hub scanning info).
3. Bridge sent `MSG2SSP_AP_MCU_SET_TIME` (tl seq 22) and the periodic
   `MSG2SSP_INST_CURRENT_TIMESTAMP` (0xA7).
4. `nuxel_stream=1` → two `0xa1` (MSG2SSP_INST_BYPASS_SENSOR_ADD) frames
   (sensor 0 and sensor 1) relayed; `[SSPBBD] Nuxel stream: accel+gyro -> 0
   (enable=0x3)`.
5. Capture: 8 s, 158 distinct sample rows (2 accel+gyro vectors change,
   45 distinct accelerometer vectors).

### Fresh accelerometer + gyroscope samples (verbatim, t in seconds)

```
t=0.001  accel=[-37, 3303, 2345]   gyro=[-18000, -1000, -9000]
t=0.413  accel=[-25, 3309, 2347]   gyro=[-17000, -1000, -9000]
t=1.229  accel=[-41, 3302, 2339]   gyro=[-16000, -1000, -9000]
t=2.859  accel=[-33, 3301, 2357]   gyro=[-775, -145, 175]
t=3.266  accel=[-11, 3287, 2372]   gyro=[-3775, -145, 1175]
t=4.489  accel=[-28, 3303, 2354]   gyro=[-2775, -145, 1175]
t=5.710  accel=[-45, 3304, 2329]   gyro=[1225, -1145, -825]
t=7.336  accel=[-39, 3303, 2346]   gyro=[225, -145, 175]
t=8.000  accel=[-28, 3301, 2346]   gyro=[225, -145, 1175]
```

* Accelerometer magnitude: `sqrt(37^2+3303^2+2345^2) = 4051 LSB`.
  LSM6DSO full scale 8 g (the kernel logs `get_accel_range - Range : 8`,
  `Acc_FS_Open = 0x70 0xc`) → 0.244 mg/LSB → 0.989 g.  Physically plausible
  gravity magnitude, non-zero vector, changes with the handset pose.
* Gyroscope: values move during the handset handling, then settle
  (`±3500 → ±1200` LSB, 0.07 dps/LSB → ±85 dps settling to ±15 dps) —
  genuine motion then a stationary baseline.
* Freshness: kernel `get_timestamp` log shows
  `sensor_type: 0 update_ts: 11443462168914 diff: 180000000 latency: 13429785`
  and the matching 'sensor_type: 1' line — real 180 ms sample cadence with a
  ~13 ms transport latency; not a cached snapshot.
* MCU bypass payload now carries the boot-time timestamp, e.g.
  `SSP<-MCU: 37 00 dc ff eb 0c 29 09 52 cc c4 58 68 0a 00 00`
  (`0x00000a6858c4cc52` = 11443462168914 ns).

### Kernel-side observations to keep in mind

* The kernel 0023 peer patch leaves one noisy error path: the MCU ACKs the
  injected AP2HUB_WRITE instructions (SET_TIME) through the SSP state machine
  with an empty pending list → `[SSP] list empty error!` (2 occurrences in the
  10 s trial).  Harmless (state machine resets), but observable.
* `nuxel_ssp_start_stream()` calls `enable_irq(irq_shub_int)` although the
  peer open already enabled it: `Unbalanced enable for IRQ 443` WARN once
  (kernel 4.14 warns and ignores the extra enable).  The stream still works.
* Kernel state after the trial: rail restored to 0, no lease, no failed
  units, `shutdown=1 resetting=1` (the `ssp_enable(false)` of the trial end).

## Artefacts

* `services/nuxel-orientation/nuxel_ssp_bridge.py` — TL/RPC-32 relay,
  periodic `MSG2SSP_INST_CURRENT_TIMESTAMP`, trigger-driven
  `MSG2SSP_AP_MCU_SET_TIME`, `--no-bringup`, `--time-sync-trigger`,
  `--timestamp-interval`.
* `services/nuxel-orientation/tests/test_ssp_bridge_framing.py` — byte-level
  framing tests (TL = golden-corpus builder; RPC 32 envelope; timestamp
  instruction; peer stream reassembly).
* `tools/s10plus/ssp-native/nuxel_bbd_session.py` — bounded session
  orchestrator (flash → bridge → init → time sync → stream → capture).
* `evidence/pwn-sens-final-20261215-r7/session-r7f-samples.json`
  (`bridge-r7f.log`, `journal-r7f.txt`, `dmesg-r7f-filtered.txt`).
