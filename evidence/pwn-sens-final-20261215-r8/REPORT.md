# OPERATION PWN-SENS-FINAL R8 — four-pose penguin calibration, production orientation integration and Auto-rotation

Date: 2026-12-15 (Europe/Amsterdam)
Branch: cs/pwn-sens-final
Device: Samsung Galaxy S10+ beyond2lte (WIN-CLIENT), ssh root@10.11.12.99

## 0. Preflight — genuine sensor streaming

* `nuxel-ssp-bridge.service` (supervisor: `nuxel-mcu-supervisor`) active: after a bounded
  recovery flash it reported `flash rc=0 (50.5s)`, `bridge peer attached`,
  `kernel initialize_mcu completed (WHOAMI 0x55)`, `nuxel_stream accepted
  (enable=3)`.
* `/sys/class/sensors/ssp_sensor/nuxel_hub_diag`:
  `mcu_probe=1 shutdown=0 resetting=0 sensor_state=0xf773f07f6bf enable=0x3 shub_irq=443`
* `accelerometer_sensor/raw_data` and `gyro_sensor/raw_data` are live;
  kernel `[SSP_DEBUG_TIME]` lines show `diff: 180000000` ns (180 ms cadence) and
  latency ~5–13 ms; samples change with pose.
* During the long first phase a transient bridge kill (`rc=-9`) happened at
  15:59:11 after an SSPI TX FIFO overflow (`bcm_ssi_tx @ FD Nread 65535 ...
  hw overflowed`) produced an MCU_REQ_RESP timeout; the kernel's rate-limited
  `bbd_mcu_reset` reset the hub, the supervisor recovered (rebound firmware +
  bridge). The stream was live again by 16:01:31 and stayed up through every
  calibration pose and the Auto test (no supervisor recovery log after 16:01:31).

## 1. Notes title synchronization channel (read-only)

The Notes app runs inside `nuxel-pwa-host` (WebKit, root session). The live
title entry is exposed on the Nuxel session AT-SPI bus
`unix:path=/run/nuxel-wayland/at-spi/bus` as an `entry` named `Title` (depth 9,
FOCUSED+SHOWING+EDITABLE).  The calibration driver only *reads* its Text value
(`Atspi.Text.get_text`) — it never writes the Notes title.

Notes: the app's normal autosave (1 s debounce) did not land in `~/Notes/*.json`
nor in the nuxel-notes localStorage during the session (an app-side save path
observation, not used for synchronization); the AT-SPI Text value is the direct
live field.

## 2. Four-pose calibration

Per pose: wait for the exact title value, print `POSE N DETECTED — HOLD STILL`,
capture 10.5 s of fresh accel+gyro (50 ms sysfs polling), validate, print
`POSE N COMPLETE — DELETE MARKER AND PROCEED`, then wait for the marker to be
deleted before accepting the next one.  A stale-marker guard refuses a value
that was already present before arming.

Validation per pose: ≥100 samples; distinct accel ≥5; distinct gyro ≥3;
|accel| 3500–4600 LSB (LSM6DSO 8 g → 0.244 mg/LSB, ~1 g); dominant axis ≥60 %
of |mean|; tail (last 5 s) accel magnitude std ≤40 LSB; gyro stationary
(vec_mag median ≤1500, p90 ≤5000 LSB — the bypass stream carries sporadic
±1000 LSB steps at rest, observed verbatim on the wire); ≥40 fresh kernel
`SSP_DEBUG_TIME` lines for each sensor.

Poses (all `ok=true`, final captures `final_pose{1..4}.json`):

| pose | physical pose | accel mean (LSB) | |g| | std(tail) | dominant |
|---|---|---|---|---|---|
| 1 | portrait upright | (-34.8, 3298.2, 2349.4) | 4050 | 3.5 | +Y (81 %) |
| 2 | landscape, top edge LEFT | (3602.1, -55.2, 1979.2) | 4110 | 5.2 | +X (88 %) |
| 3 | landscape, top edge RIGHT | (-3203.0, 285.6, 2135.9) | 4122 | 3.1 | −X (78 %) |
| 4 | portrait upright again | (-37.1, 3298.5, 2344.6) | 4047 | 3.4 | +Y (81 %) |

Pose 1 and pose 4 agree to 0.1 % (same pose) — the closed-loop check.
Poses 2 and 3 are opposite in X — the 90° mirror pair.
(Notes from the attempts: an early pass had pose 3 recorded upside-down (top edge
down, −Y); the owner re-did 3/4.  The owner also re-did 1/2.  Those attempts
are kept as `pose*.json` / `pose*_redo.json`; the final captures above are the
ones used.)

## 3. Derived sensor mount matrix

Service convention (`nuxel_orientation/policy.py`): `gravity_reference` vector
for orientation 0 is (0,−1,0), 90 → (1,0,0), 180 → (0,1,0), 270 → (−1,0,0);
the transformed vector is compared by nearest dot.
The LSM6DSO bypass stream reports specific force (up), so the portrait-upright
reading is (0,+0.81,+0.58) — the sensor frame IS the display frame
(x=right, y=up toward the top edge, z=out of screen; the +0.58 z is the stand
lean), with the sign opposite to the gravity references.

Mount matrix (row-major, sensor → display-native "gravity"):

    [-1, 0, 0,
      0,-1, 0,
      0, 0,-1]

Validation with the actual `Orientator.classify` on the four captured poses:
pose 1 → 0, pose 2 → 270, pose 3 → 90, pose 4 → 0
(270↔wlr-randr transform 90 = top-edge-left landscape; 90↔wlr 270 = top-edge-right).

Two implementation issues fixed while validating on hardware:

* `configs/nuxel/orientation/orientation.json`:
  `sensor.mount_matrix.matrix = [-1,0,0,0,-1,0,0,0,-1]`,
  `mount_matrix.calibration_status = verified`,
  `gravity_reference.calibration_status = verified`.
  `policy.flat_gravity_ratio` raised 0.55 → 0.85.
  The old 0.55 meant a phone resting on the stand (measured |gz|/|g| = 0.58 at
  portrait, 0.48 in landscape) was classified **flat** — the automatic return to
  portrait could never happen.  0.85 (≈58° from vertical) still treats a phone
  lying flat on the table (|gz|/|g|≈1) as flat and holds the last pose.
* device `sensors.py` was stale (Nov 13, still wrote `ESW:READY` and OR-ed the
  enable bit) while the daemon was current — deployed the current
  `nuxel_orientation/sensors.py` (md5 9229ea01…) that only observes the kernel
  stream.

Both configs are installed in the repo and on the device
(`/etc/nuxel/orientation/orientation.json`), daemon restarted.

## 4. FINAL AUTO TEST (marker 5)

Marker 5 was typed in the Notes title (AT-SPI Title entry = "5") with the
phone physically sideways (accel 3528,102,1888).

1. `nuxel-orientationd set portrait --apply` → mode `portrait` (Locked (PT)),
   effective 0, transform `normal`; `PHYSICALLY SIDEWAYS CONFIRMED: True`
   (accel 3610,-12,1968).
2. `nuxel-orientationd set auto --apply` → mode `auto`, `auto_state=active`.
3. **AUTO SWITCH TO LANDSCAPE: True after 0.56 s** — effective 270,
   wlr-randr transform `90`, scale 1.0, logical 1520×720 (physical 720×1520).
   No manual landscape transform was issued.
4. Touch alignment state: `/run/nuxel-orientation/input.json`
   `{effective_orientation:270, transform:90, matrix:[0,-1,1, 1,0,0]}`;
   `/run/nuxel-touch-calibration.state` `applied=1`,
   `matrix=0.0000,-1.0000,1.0000,1.0000,0.0000,0.0000 transform=90`.
5. Stability over 5 s: orientation stayed 270 (1 distinct state, no flapping).
6. `grim` screenshot 1520×720 confirms the landscape logical frame
   (`auto_landscape.png`).
7. Owner was asked to confirm the visible result.
8. Automatic return to portrait: the phone was rotated back; auto switched to
   effective 0 / transform normal / 360×760 (`auto_return.json`) with no
   manual mode change.
9. Repeated transitions: 6 consecutive transitions observed
   0→270→0→270→0→270→0 with the right transform/geometry each time
   (`auto_cycles.json`).

## 5. Suspend/resume

`systemd-run systemctl suspend` started `PM: suspend entry (deep)` and the SSP
suspend/resume notifier path ran (`ssp_suspend` → `ssp_resume` → kernel peer
command `0xd3`), but the kernel aborted every attempt at
`PM_SUSPEND_PREPARE failed: 15 (abox_pm_notifier)` — the audio block refuses
suspend (`usage_count:3`, pcm1p running under pipewire), a pre-existing
platform/audio condition unrelated to orientation.  After the aborted
suspend/resume the sensor stream, supervisor and auto state stayed healthy (no
recovery, stream live, mode auto).
A panel-off/on cycle (`nuxelctl display off` … `on`, 8 s) was also exercised:
stream continuous, orientation service active, auto unchanged.

## 6. Reboot persistence + daemon-restart fix

Reboot #1: clean release at shutdown (`released consumer sensors (rail 0)`);
after boot state mode=auto restored, the supervisor re-loaded the firmware
(flash rc=0 50.5 s → WHOAMI 0x55 → nuxel_stream enable=3), `auto_state active`,
auto returned to portrait after rotation (transition 0→270→0 observed post-boot).

During the reboot test a daemon-restart defect was found and fixed:
after an explicit `set` (which clears the cold-boot hold by unlinking
`/run/nuxel-orientation/boot-id`), a `systemctl restart nuxel-orientationd`
re-triggered the cold-boot portrait hold (mode portrait, boot_previous_mode auto)
— so a service restart silently lost the owner's Auto mode.  Fix:
`BOOT_SEEN_PATH = /run/nuxel-orientation/boot-seen` records that the cold-boot
hold for this kernel boot was already processed; the hold is only armed when
`boot-seen != boot_id`; `clear_boot_portrait_hold` still unlinks `boot-id` /
`boot-previous` (hold state) as before.  Also in `_sensor_tick`, a successful
live read clears a stale `sensor unavailable…` / `sensor read failed…`
`last_error` (it contradicted `auto_state=active`).
111 orientation pytest tests pass.

Reboot #2 (after the fix): cold boot → portrait hold (boot_previous=auto) →
owner unlock → Home restores `auto` → `blocked_sensor_unavailable` until the
MCU firmware finishes (≈51 s) → `auto_state active` →
auto transition 0→90 and back 0 observed.  `last_error` is now empty.

Post-fix repeated-transition re-check (`auto_cycles_postfix.json`):
0 → 270 (transform 90, 1520×720) → 0 (transform normal, 360×760), 2/2 observed.
