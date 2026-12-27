# ONYX Mission 11 — camera switching and shared-resource arbitration (PASS)

Date: 2026-12-19 (Europe/Amsterdam)  
Branch: `cs/pwn-cam-final`, PR #126 open/unmerged  
Target: Samsung Galaxy S10+ beyond2lte SM-G975F rev26, kernel
`4.14.253-g73727632c863-dirty #16 SMP PREEMPT Fri Dec 18 16:44:50 CET 2026`

## Result

**MISSION_11_PASS.** Mission 10 PASS is the verified prerequisite. The final
recovery/arbitration stack was validated on the live handset without rebooting
or flashing this completion pass. The accepted physical evidence includes the
earlier 60/60 directed five-sensor switching run and the final concurrency,
crashed-client, control and regression runs recorded below.

The bounded live test process temporarily created a stray worker when its
first concurrency harness used a `/proc/.../children` path unavailable on this
kernel. That test process exited without cleanup; the worker completed its
fixed 300-frame run and released its inherited flock naturally. The harness
was corrected to inspect `/proc/*/stat` PPid/cmdline, and the full concurrency
and crash tests were rerun cleanly. No resource remained held and CMA returned
to baseline (`11631`).

## Implementation

- `drivers/s10-camera-v4l2/s5k-cis.c`
  - protects the global stream owner with a mutex for acquire/release;
  - final synchronous sensor shutdown (`pm_runtime_put_sync_suspend`) releases
    power, I2C pins and mux before an endpoint can rebind;
  - checks the exact live compatible/adapter/address endpoint at stream start;
  - only stream-qualified modes may start; full-size entries remain TRY-only;
  - validates mode timing and makes control-range updates transactional;
  - supports only link/pixel/rate, hblank/vblank, exposure and analogue gain.
- `drivers/s10-camera-v4l2/exynos9820-csis.c`
  - single receiver stream-owner arbitration and handoff fence;
  - waits for sensor shutdown before releasing the shared route;
  - enables the selected multi-endpoint sensor link, creates one notifier per
    alternative CSIS2 endpoint, and preserves the media bridge across reloads;
  - uses canonical `video_device.pipe` and the upstream media-core pipeline
    storage/unwind;
  - reports a failed sensor shutdown and keeps handoff fenced until recovery.
- `drivers/s10-camera-v4l2/s10-compat.h`
  - pipeline wrapper delegates to `media_pipeline_start/stop` without copying
    or clearing live entity graph ownership.
- `services/nuxel-s10/bin/nuxel-camera-runtime`
  - `--switchable` clean-boot load arms all five qualified sensor policies;
  - exclusive root-owned `/run/nuxel-camera/switch.lock` lease held across
    selection, capture and teardown;
  - live lease conflict returns `camera busy`; stale owner records do not
    falsely block an unused lease;
  - only runtime-authorized bind/unbind paths are used; conflicting clock,
    mux and CSIS2 peers are moved under the lease plus kernel handoff fence;
  - `--switch <sensor> --command ...` passes the inherited lease descriptor to
    the capture worker so child death, parent death and stale owner records
    cannot bypass exclusive ownership;
  - old restore flags are fenced through the same lease path;
  - failed bind rolls back the exact inactive endpoint and leaves streams
    fenced only if rollback itself fails.
- `tools/s10plus/camera-switch-test.py` and
  `tools/s10plus/camera-controls-check.c`
  - native only acceptance harness: 20-edge Euler switching route, 12-frame
    directed captures, CMA/receiver/regulator idle assertions, concurrent
    client and crash-recovery checks, five-sensor control matrix;
  - control checker verifies only the qualified writable controls, round-trip
    and restore, clamping behavior, and absence of unsupported AF,
    stabilization, flash and dynamic orientation controls.

## Physical acceptance (live, #16)

Earlier accepted switch matrix (before the final completion pass):

```
{"captures": 63, "directed_switches": 60, "rounds": 3,
 "cma_used": 11631, "result": "PASS"}
```

Each replacement capture completed 12/12 frames with zero gaps, zero
timeouts/badbuf/errbuf, and all four receiver instances returned to
`running=0 fatal=0 dma_errors=0 receiver_errors=0`.

Final completion-pass checks (same live boot
`452eb42e-efee-4e3f-ac35-e6388d14a240`, no reboot/flash):

- **Concurrent clients:** while `rear_main` streamed 300 frames, `--switch
  front_main` and `--rear-tele` were rejected with `camera busy`; duplicate
  direct `rear_wide` and `rear_main` captures were rejected with
  `STREAMON/REQBUFS: Device or resource busy`; the owner completed 300/300
  frames, zero gaps, 30.03 fps, then CMA returned to 11631.
- **Crashed client:** the exact parent lease process was terminated while the
  inherited worker stayed alive; a new `--switch front_main` was still
  rejected as `camera busy`; after terminating the worker the lease cleared,
  `rear_wide` captured 12/12 frames at 62.6 fps, and idle resources returned to
  baseline.
- **Supported controls:** all five sensors passed exposure and analogue-gain
  round-trip/restore and out-of-range clamp checks; only the three writable
  controls (exposure, analogue gain, vertical blank) are exposed; AF,
  stabilization, flash and dynamic-orientation controls are absent. Each
  control run also produced 120/120 frames with zero gaps.
- **Final regression:** one full 20-edge directed route passed 21 captures
  (including initial capture), 12/12 frames each, zero gaps, and CMA 11631.
  Final status: busy false, owner empty, bound `[front_aux, rear_wide]`;
  all receivers idle with zero errors; no camera-originated kernel WARNING/BUG.

## Artifact and source qualification

Installed live artifacts (from `/root/cam-m11-arb-5744e89b`):

| Artifact | SHA-256 |
|---|---|
| `s5k-cis.ko` | `55c3b031a8ebca266cdd9f11bac341534f9acff36440cdbb1899d7b32718bc0a` |
| `exynos9820-csis.ko` | `854db7db50021227507a16508e52aa91e45527dc969622e969d8a1089468f4e0` |
| `nuxel-camera-runtime` | `dffb65c1c063a3a9e5466667a5125f805fe0e3fe26e9f4bba861eeb81cbee32e` |
| `runtime-approved.json` | `d6a81b8870ab0bde07039e1aab2353df202fb6ded2df800aeea41ec89d842e54` |

Source SHA-256 values at final tree:

| Source | SHA-256 |
|---|---|
| `drivers/s10-camera-v4l2/s5k-cis.c` | `5a8e10a2fd66610ff375f686e1a79dba409317c7369584eed8a458830a2e097e` |
| `drivers/s10-camera-v4l2/exynos9820-csis.c` | `d572faca4a9962da8ea5a5761abd6cba61d1c51cd3bc9b6886542ba525b3e453` |
| `drivers/s10-camera-v4l2/s10-compat.h` | `f5b4148a6b949e541c2bd714e75f81faecf210218db717bb5a2114d86a1694ce` |
| `services/nuxel-s10/bin/nuxel-camera-runtime` | `dffb65c1c063a3a9e5466667a5125f805fe0e3fe26e9f4bba861eeb81cbee32e` |
| `tools/s10plus/camera-switch-test.py` | `ca26ca67f4b02b6fdbbc2d5514c8e195da2e9619608357c3913bb8449f54f5ac` |
| `tools/s10plus/camera-controls-check.c` | `4ce005705a1bdf7e6a9824bb80daaa276226b868e0ca49596d9afd478e92b5d8` |

Native build log: `/root/cam-m11-arb-5744e89b/build.log` — zero undefined
modpost entries, exact #16 vermagic on both modules, CRC imports checked
against the kernel and Mission 08 export tables. Offline final checks: **43
pytest passed**, **52 offline gate tests OK**, `git diff --check` clean.

## Resource cleanup and boundary

- Final CMA reserved/used: `11631`; no camera regulator users; all CSIS
  instances `running=0`, zero DMA/receiver errors; no stuck `s5k-cis` bindings.
- Reboots/flashes during this completion pass: **0/0**. Earlier preparation
  used the existing same-boot stack; no flash was performed.
- Mission 12 (colour/orientation) and Mission 18 (boot persistence) remain
  out of scope and are not started.

## Verdict

**MISSION_11_PASS — BAM-O-METER: 10/10.**
