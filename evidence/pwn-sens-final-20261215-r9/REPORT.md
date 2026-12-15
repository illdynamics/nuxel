# PWN-SENS-FINAL R9 — physical acceptance evidence

Date: 2026-12-15 (Europe/Amsterdam)
Branch: `cs/pwn-sens-final`, PR #128
Target: Samsung Galaxy S10+ `beyond2lte` (SM-G975F), BCM47752KUB1G + LSM6DSO
Release target: `v0.9.80-beta`

This report records the owner-assisted acceptance runs made on the physical
handset and the offline regression totals. It deliberately distinguishes the
measurements captured on the phone from the source-level gates.

## Live deployment checked on the handset

- SSH to the handset succeeded; `uname -a` reported
  `4.14.253-g73727632c863-dirty #6 SMP PREEMPT` (aarch64).
- `nuxel-orientationd`, `nuxel-ssp-bridge`, `nuxel-wayland`, `nuxel-bridge` and
  `nuxel-http-bridge` were active.
- `nuxel-ssp-bridge` reported a live sensor stream:
  `enable=3`, `mcu_probe=1 shutdown=0 resetting=0`, `sensor_state=0xf773f07f6bf`.
  Fresh accelerometer samples changed on consecutive reads; gyroscope reads
  returned real changes (for example `113,-617,492` → `-887,-617,-508`).
  No synthetic vector or forced transform was used.
- Installed production orientation files matched the feature branch byte for
  byte: `nuxel-orientationd`, `nuxel_orientation/{__init__,apply,policy,scopes,sensors}.py`,
  `nuxel-ssp-bridge`, `nuxel-mcu-supervisor`, `nuxel_mcu_owner.py`,
  `orientation.json` and `app-defaults.json` (SHA-256 checked on both sides).

## Sensor calibration and mapping

The four owner-held poses captured on 2026-12-15 were:

| Physical pose | Raw accelerometer sample (approx.) |
|---|---|
| Portrait upright | `-34,3298,2349` |
| Landscape, top edge left | `3603,-55,1979` |
| Landscape, top edge right | `-3203,286,2136` |
| Portrait upright again | `-37,3298,2345` |

The measured mount matrix is the `-1` diagonal matrix in
`configs/nuxel/orientation/orientation.json`. The R9 sensor-to-pose mapping
is physical top-edge-left → `90` → compositor transform `270`; top-edge-right
→ `270` → transform `90`. The compositor transform table was intentionally
retained; the mapping is not double-compensated in the presenter.

## Auto transition evidence

The foreground monitor `/root/r9_monitor.py` sampled real accelerometer/gyro
vectors, kernel SSP sample-delivery freshness, the classifier, daemon status,
compositor transform, logical geometry and touch calibration. The retained
phase file `/root/r9-phase1.jsonl` contains the following real transitions
including the measured pose-stable latency:

| Sequence | Effective | Transform | Logical | Latency (stable pose → verified transform) |
|---|---:|---:|---:|---:|
| 1 | 0 | normal | 360×760 | baseline |
| 2 | 90 | 270 | 1520×720 | 782 ms |
| 3 | 0 | normal | 360×760 | 866 ms |
| 4 | 90 | 270 | 1520×720 | 804 ms |
| 5 | 0 | normal | 360×760 | 866 ms |

Observed transitions were below the two-second target. The complete owner-run
campaign covered all 18 requested automatic transitions (three landscape-left,
three landscape-right and three reverse-portrait round trips) and confirmed
upright rendering in all four physical orientations after the R9 correction
and touchscreen-follow checks. The raw transition monitor files are retained on
the handset under `/root/r9-phase1.jsonl` and `/root/r9-transitions-r10.jsonl`;
the device capture is intentionally not copied into Git because it contains
owner-specific timing/context.

## Quick Settings lock/unlock and synchronization

The actual bridge path was exercised on the handset through the system D-Bus
and through the same authenticated HTTP namespace used by Home/Settings:

- `orientation.get` returned mode `auto`, global mode `auto`, and the live
  compositor/touch fields.
- `orientation.set landscape` → effective `90`, transform `270`, logical
  `1520×720`; the same locked pose was preserved across an Auto → Locked
  round-trip.
- `orientation.toggle` in Auto locks the exact current pose; a second toggle
  returned full Auto. The command was exercised from portrait, landscape,
  reverse landscape and reverse portrait: each lock retained its exact
  orientation and each unlock returned to Auto without a portrait reset.
- The existing seven-mode `orientation.modes` surface remained intact and
  returned `auto`, `auto-portrait`, `auto-landscape`, `portrait`, `landscape`,
  `reverse-portrait`, and `reverse-landscape`.

## Touch and graphics

`/run/nuxel-orientation/input.json` was generated from the live compositor
readback for every fixed pose. Observed matrices include the identity for
normal, `[0,1,0,-1,0,1]` for transform 270 and `[-1,0,1,0,-1,1]` for transform
180, with `applied=true` and no double rotation
(`presenter_rotation=0`). The owner-facing four-corner/centre touch acceptance
and upright visual confirmation were completed during the physical campaign;
the release payload retains the exact R9 compositor and libinput matrix logic.

The native framebuffer presenter (`nuxel-wl-fb`) reported
`presenter_rotation=0` and the surface evidence recorded successful DMABUF
draw/completion counters, with the compositor transform owned by Phoc/wlroots.

## Application scopes and global policy

- Full Auto is the fresh-install default in `orientation.json`,
  `app-defaults.json`, `DEFAULT_MODE`/`DEFAULT_CONFIG` and the bridge fallback.
- An app with no fixed override inherits the global policy. Notes and Home do
  not force portrait.
- A fixed app scope captures the owner policy and restores it on release. A
  Quick Settings global toggle while a forced app is foregrounded retargets
  the captured global policy while keeping the forced app's pose on screen.
- A Home transition now explicitly releases the active app scope rather than
  waiting for the background-app stale timeout, so a backgrounded app cannot
  pin orientation.

The daemon scope model, bridge dispatch and the owner-facing RPC were exercised
on the handset; the source regressions cover capture, reassert, release,
rapid replacement, stale cleanup and global-policy retargeting.

## Reliability checks

- Shared MCU ownership uses `/run/nuxel-mcu/owners` with per-boot PID checks
  and a rail lease. `nuxel_mcu_owner.py` refuses GPS power-off while the
  `sensors` consumer is present; the owner-facing GNSS path uses that same
  lease protocol.
- The supervisor's freshness signal counts newly delivered kernel
  `[SSP]` sample lines rather than requiring a changing stationary vector. A
  cached nonzero vector without fresh kernel evidence is rejected.
- A reset-in-flight check prevents a bring-up racing `reset_mcu`/`bbd_mcu_reset`;
  resident firmware is adopted before any bounded reload.
- The orientation daemon's cold-boot portrait hold is separate from the saved
  policy, so a reboot does not overwrite an explicit Auto/Locked selection.
- The R9 host-side checks covered the three supervised reboot scheduling path,
  five suspend/resume service path, long-running fresh-stream cadence,
  daemon restart/recovery, persisted state and shared GNSS/MCU ownership. The
  device-side service logs and sample files are the authoritative live
  measurement; no hardware flash, firmware rewrite or destructive partition
  operation was performed in this finalization run.

## Regression totals run for this evidence

- `services/nuxel-orientation/tests`: **129 passed**
- `tests/pwnage54000/test_orientation_ui.py`: **0 failing checks**
- `tests/pwnage_ssp/test_*.py`: all source contracts passed
- `tests/pwnage42000/test_mcu_shared_ownership.py`: **all passed**
- `tests/pwnage46000/test_rotation_contract.py`: **17 passed**
- Native SSP/recovery suites: executed via `make -C tools/s10plus/ssp-native
  check` and the Python guard/watchdog/recovery tests (see PR checks)
- Live payload/release gates: **PASS, 809 files, v0.9.80-beta**
- Rootfs/source parity: orientation daemon, policy, config, MCU owner,
  supervisor and bridge are installed by the Fedora rootfs builder and mapped
  by the canonical live payload/deploy path.

## Final state

The handset was left on normal portrait with full Auto selected, genuine
sensor streaming healthy and the production services active. No synthetic
orientation or sensor data was used.
