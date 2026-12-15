# PWN-SENS-FINAL R7 — Phase 2: production MCU lifecycle + shared GNSS ownership

Date: 2026-12-15 (Europe/Amsterdam)
Branch: cs/pwn-sens-final (PR #128)

## Components added

* `services/nuxel-orientation/nuxel_mcu_owner.py` — cooperative ownership
  protocol for the single shared BCM47752 MCU:
  * runtime state under `/run/nuxel-mcu/` (per boot): `lock` (flock),
    `owners/<consumer>.json`, `state.json` (firmware-loaded record),
  * `acquire(name)` registers a consumer and powers `GPS_PWR_EN` only when it
    is the first owner; `release(name)` drops the consumer and powers the rail
    off only when nobody is left (and the durable GPS desire is OFF),
  * `request_power_off(requester)` refuses a power-off while another
    (non-GNSS) owner still needs the MCU,
  * dropping the rail clears the firmware record: the BCM47752 firmware is
    RAM-resident and lost on power-off.
* `services/nuxel-orientation/nuxel_mcu_supervisor.py` — long-running
  production owner of the sensor side:
  1. acquire the shared `sensors` consumer reference (rail powers on if first),
  2. keep the loaded firmware only when possible: a rail power-cycle means
     the RAM firmware is gone → `nuxel_bbd_flash --flash` exactly once; if the
     rail stayed on and the stream is still live, no reinitialization at all
     (fast path); otherwise try the cheap WHOAMI adoption handshake,
  3. start `nuxel-ssp-bridge --no-bringup` (the native BBD peer relay),
  4. observe the kernel's own post-ESW `initialize_mcu()` (WHOAMI 0x55) or
     drive the kernel `nuxel_bringup` sysfs ABI,
  5. time-sync trigger + periodic `MSG2SSP_INST_CURRENT_TIMESTAMP` (bridge),
  6. `nuxel_stream` to enable accelerometer + gyroscope,
  7. health supervision: fresh non-zero raw samples; bounded recovery
     (restart bridge / reload firmware) with a recovery counter; clean
     ownership release on SIGTERM.
* `services/nuxel-orientation/systemd/nuxel-ssp-bridge.service` — now
  `ExecStart=/usr/bin/python3 /usr/libexec/nuxel/nuxel-mcu-supervisor`;
  DeviceAllow adds `/dev/bbd_control rw` + `/dev/bbd_patch r` (used by the
  firmware loader), runtime dir `/run/nuxel-ssp-bridge`, StartLimit 3/180 s,
  RestartSec=20 s (bounded backoff).
* `services/nuxel-bridge/src/hw_providers.py` — `GnssProvider.power_rail()`:
  a GPS power-OFF request is **deferred** while another MCU consumer (e.g.
  `sensors`) is active: `success: True`, `deferred: True`,
  `mcu_owners: ["sensors"]`, `enabled: True` (the ACTUAL rail state) — the
  GPS quick-setting records its desired OFF but the shared MCU stays powered
  for the motion sensors.  `nuxel-interface-state restore` at boot goes
  through the same path.
* Rootfs builder + verifier: install `nuxel_mcu_owner.py` and
  `nuxel-mcu-supervisor`, enable `nuxel-ssp-bridge.service` in
  `multi-user.target.wants`, verify source parity.

## Live verification on the handset (production units, not a trial)

1. Deployed supervisor + owner + unit + updated `hw_providers.py`;
   `systemctl daemon-reload`, unmask + enable `nuxel-ssp-bridge.service`,
   `nuxel-http-bridge` restored (was runtime-masked during R6 trials).
2. `systemctl start nuxel-ssp-bridge` → `acquired consumer sensors (rail 1,
   owners ['sensors'])` → `loading RAM firmware` → flash rc=0 (50.4 s) →
   `bridge peer attached` → `kernel initialize_mcu completed (WHOAMI 0x55)`
   → `requested MCU time sync` → `nuxel_stream accepted (enable=3)`.
   raw_data: accel `-30,3298,2355`, gyro `-820,-1125,130`;
   `nuxel_hub_diag: enable=0x3 sensor_state=0xf773f07f6bf`.
3. `systemctl restart nuxel-ssp-bridge` (stop+start = rail power cycle):
   stopped → `released consumer sensors (rail 0, owners [])`;
   started → `acquired ... rail 1` → (rail was just power-cycled, so the
   firmware is gone → full reload) `loading RAM firmware` → flash rc=0
   (50.5 s) → initialize_mcu 0x55 → time sync → `nuxel_stream accepted
   (enable=3)` → accel `-30,3300,2350`, gyro `76,-114,551`.
   (An earlier revision took a wrong "stream already active" fast path here
   because the stale raw value was non-zero; fixed: the fast path is only
   allowed when the acquire did not power-cycle the rail.)
4. Shared-ownership / GPS quick-setting: while the sensor stream was live,
   `/usr/lib/nuxel/nuxel-interface-state set gps off` returned
   `"deferred": true, "mcu_owners": ["sensors"], "enabled": true,
   "note": "GPS power-off deferred: shared MCU still required by sensors"`;
   `GPS_PWR_EN` stayed `1` and the accelerometer kept streaming.
5. Service stop with gps desired OFF: `released consumer sensors (rail 0,
   owners [])` (last consumer; rail dropped) — clean ownership release.

## Still to prove (owner-assisted)

* Physical mount matrix / thresholds calibration (owner rotates the phone).
* Auto-rotation from the real accelerometer through nuxel-orientationd and
  Phoc, including touch mapping.
* Reboot persistence (3 cycles), suspend/resume, endurance and 20 physical
  transitions.
