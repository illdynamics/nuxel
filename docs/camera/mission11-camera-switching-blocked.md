# ONYX Mission 11 — camera switching and shared-resource arbitration (BLOCKED)

Date: 2026-12-19 (Europe/Amsterdam)  
Branch: `cs/pwn-cam-final`, PR #126 open/unmerged  
Target: Samsung Galaxy S10+ beyond2lte SM-G975F rev26, kernel
`4.14.253-g73727632c863-dirty #16 SMP PREEMPT Fri Dec 18 16:44:50 CET 2026`  
Entry HEAD: `94fc497579e90d51d9312af8ed98cbc2042eec8e` (Mission 10 PASS verified)

## Result

**MISSION_11_BLOCKED.** Mission 10 PASS is verified. The source implementation,
native build qualification and offline fault tests were completed, but the
acceptance gate is not met: on the live handset, `video0` (S5K2L4), `video1`
(S5K3P9) in repeated runs, and the second `video2` start returned
`STREAMON: Broken pipe` after a fresh module load under the Mission 11 driver.
The failure is reproducible before any sensor switch. The FS health degraded
to SSH timeout/host-down during the bounded diagnostics, so the handset could
not be recovered or left in a verified normal state by this session. Treat the
device as needing an owner check/recovery and do not claim physical switching.

No flashing was performed. No boot/DTB/DTBO was changed. The deployed module,
manifest and runtime changes are session artifacts, not an accepted Mission 11
result; the exact pre-session rollback is `/root/cam-m11-pre/`.

## Prerequisite and baseline

- Mission 10 PASS: `docs/camera/mission10-s5k4ha-acceptance.md`,
  `pwn-cam-final-run-ledger.md` latest checkpoint at entry.
- Live entry: boot `258fb4b6-1a58-474c-bd22-7d4ce8473981`, uptime since
  14:33:27; `nuxel-camera-runtime` active, provider inactive; bound 2L4
  (`0-0010`), 3P9 (`1-002d`) and 4HA (`6-0010`), `6-002d` unbound due to the
  expected shared CIS_CLK0 pinctrl conflict during the initial multi-probe.
- Entry artifact hashes: `s5k-cis.ko b3daa3e1…`,
  `exynos9820-csis.ko cc00e8c2…`, `camera-runtime.dtbo 8a352a39…`,
  `runtime-approved.json 28a3bd21…`, `nuxel-camera-runtime e02e2254…`.
- Baseline `rawcap3` before Mission 11 driver work: 2L4 60 frames, 0 gaps,
  30.10 fps; 3P9 120 frames, 0 gaps, 60.20 fps; 4HA 60 frames, 0 gaps,
  24.05 fps. No switch or concurrent test passed at entry.

## Implemented source (unmerged)

### `drivers/s10-camera-v4l2/s5k-cis.c`

- Replaced the previous load-time shared clock lock with an explicit driver
  stream-owner mutex. The owner is acquired at `s5k_start_streaming()`, held
  across stream lifetime, rejected non-blocking with `-EBUSY` for a second
  client, released on every failed start and on confirmed `s_stream(0)`.
- Added exact endpoint validation at stream start using source-backed model
  IDs and board adapter/address tuples. This also preserves the 5-sensor
  allowlist without relying on static model-pointer equality after the
  firmware loader kmemdup.
- Added an explicit stream-mode allowlist. Only the physically qualified compact
  modes for 2L4, 3P9, 3M3, 3J1 and 4HA may stream; full-size format-only
  entries remain TRY/negotiation only.
- Power path now requires a mux exactly for the two sensors whose contract has
  one, and fixes the DFTMUX gate unwind so a failed `clk_prepare_enable()` does
  not call `clk_disable_unprepare()` on an unacquired handle. The source clock
  is released after a gate enable failure, and common unwind releases gate
  before source.
- Added `s5k_cis_shared_tele_front_armed()` so CSIS2 can parse both shared
  endpoints when the boot policy arms either; the inactive endpoint remains
  unbound and is not part of the media graph.

### `drivers/s10-camera-v4l2/exynos9820-csis.c`

- `running=false` is published under `qlock` after IRQ synchronisation on both
  normal stop and error unwind, before receiver/DMA resources are torn down.
- Added probe-time informational logging for the shared stream arbitration
  contract.
- Current diagnostic revision also logs the format mismatch at error level;
  a later diagnostic growth of the pipeline-start error was reverted.

### `services/nuxel-s10/bin/nuxel-camera-runtime`

- Added five explicit switch descriptors:
  `rear_main` (`0-0010`), `rear_wide` (`1-002d`), `rear_tele` (`6-002d`),
  `front_main` (`2-0010`), `front_aux` (`6-0010`), with the shared clock class
  and mux state.
- Added a root-owned lock directory/`flock` switch lease (`/run/nuxel-camera/`)
  and an audit owner record. The runtime checks the loaded kernel/config and
  approved manifest, rejects unarmed endpoints before unbinding, moves the
  inactive clock/mux peer on both switch edges, and verifies that the active
  rear/front pairs are never simultaneously bound.
- The sysfs writer is allowlisted to the established `s5k-cis` bind/unbind
  paths and exact five qualified I2C devices. No permission relaxation,
  chmod/chown, raw I2C, GPIO or regulator sysfs access was added.
- Added `--switch <sensor>` and `--status`; old one-shot restore paths remain
  for rollback/testing. The `--switch` path is a lease wrapper; no
  application/provider integration was claimed or deployed in this mission.

## Local / offline verification (passing)

Commands run on the Mac worktree at the final source SHA:

```
git diff --check
python3 -m pytest tools/s10plus/tests/test-camera-runtime.py   tools/s10plus/tests/test-camera-csis-irq.py   tools/s10plus/tests/test-camera-first-light.py   tools/s10plus/tests/test-camera-handoff.py   tools/s10plus/tests/test-camera-dtbo-pack.py -q
python3 tools/s10plus/tests/test-camera-offline-gates.py -q
```

Results: **38 passed**; offline gate harness **52 tests OK**; no source
diff-check errors. New `test-camera-runtime.py` cases cover all five switch
hand-offs and peers, a concurrent lease rejection, unarmed endpoint rejection,
the actual driver arbitration/s_stream fault unwind, and permission/path
neutrality. These are offline/synthetic tests only and do not establish
hardware switching.

Final source SHA-256 values:

| Source | SHA-256 |
|---|---|
| `drivers/s10-camera-v4l2/s5k-cis.c` | `c4d762de1077d5425f4dd2c79132396d1f751e13da988b3c30b7e14efcb7fe73` |
| `drivers/s10-camera-v4l2/exynos9820-csis.c` | `f8542c32efad14d44a2c711d022b1454cad912fb221b778110d1e4bd1e80b7d0` |
| `services/nuxel-s10/bin/nuxel-camera-runtime` | `830d770a9ca0b8a33ce5a854d1589ddaa8872101919849bd803c17e85735423f` |
| `tools/s10plus/tests/test-camera-runtime.py` | `0e6fde6038a0b8feff59d46ca363f238748a044feba806b9693213d405a56d32` |

## Native Linux build qualification (passing for candidate artifacts)

Build tree: `/root/usbc-kernel-candidate`; candidate directory:
`/root/cam-m11-switch-candidate`; compile:
`make -C /root/usbc-kernel-candidate ARCH=arm64 CROSS_COMPILE=aarch64-redhat-linux- M=/root/cam-m11-switch-candidate CC=aarch64-redhat-linux-gcc LD=ld OBJDUMP=objdump NM=nm modules`.
No undefined-symbol modpost warnings; `modinfo` vermagic matches #16; the
candidate CRC checker reports all versioned imports match the kernel and
Mission 08 export tables.

Candidate artifacts built during the session (not a Mission 11 acceptance
set): `s5k-cis.ko 3f9b6440…`, `exynos9820-csis.ko ad38ed7b…` at the live
diagnostic point; a subsequent source diagnostic rollback changed the source
hashes above and was not redeployed because SSH disappeared. Firmware,
overlay, regulators, GPIO, I2C scans, STREAMON from the vendor driver and all
flash/boot operations were not performed.

## Physical evidence and blockers

1. On the Mission 11 runtime at the healthy live point, `--status` reported
   `busy=false`, owner empty, bound `[front_aux, rear_main, rear_wide]`; no
   concurrent client was held. The runtime correctly rejected an active client
   lease in the synthetic tests.
2. Starting the fresh Mission 11 driver stack produced:
   - `rawcap3` on `/dev/video0`: `STREAMON: Broken pipe` (`-EPIPE`), no frames.
   - `rawcap3` on `/dev/video1`: `STREAMON: Broken pipe` on repeated runs
     after the first few-frame run; no sustained frames.
   - `rawcap3` on `/dev/video2`: `STREAMON: Broken pipe`; no frames.
   Kernel log at the failing branch: `exynos9820-csis 17030000.camera-csis:
   cannot start the pipeline: -32` (and similarly on `17040000`/`17090000`).
   The diagnostic revision reported `vdev_pipe=0 vdev_pipeptr=0
   vdev_count=0 csis_count=0 remote=s5k2l4 0-0010`. This points to the media
   pipeline/entity state, not a claimed hardware frame capture.
3. The initial Mission 11 runtime/overlay/status tests were run; a pre-change baseline on the entry modules passed, but there was no successful full switching matrix on the Mission 11 modules. The live handset later stopped accepting
   SSH (`Host is down`, then repeated connection timeouts) during diagnostics;
   the last observed boot was
   `ed530fa2-b240-44a9-8354-027c237ffdce` (uptime about 66 s at first probe).
   The session therefore cannot verify final service state or reboot/rollback
   cleanliness. No reboot or flash command was intentionally issued in this
   Mission 11 session; recovery/health status is **unverified**.
4. Reboot/flash count for this session: **0 intentional reboots / 0 flashes**;
   the unexplained host-down event above is recorded as an unresolved health
   incident, not counted as a verified reboot.

## Escalation / proposed next experiment

The first failing stage is before sensor stream start: CSIS
`video_device_pipeline_start()` returns `-EBUSY` despite zero
`stream_count`/`streaming_count` and a connected `s5k2l4` remote pad in the
media topology. The next run must not repeat the same unbounded module
reload loop or query unknown resources. First restore SSH and inspect the
device's last boot/pstore state; then qualify the media pipeline lifetime
under a clean boot (or a minimal instrumented build that logs the media graph
edge flags and `media_entity` slab state) before any further switch test.
The exact rollback is:
`/root/cam-m11-pre/{s5k-cis.ko,exynos9820-csis.ko,nuxel-camera-runtime,runtime-approved.json,camera-runtime.dtbo}`
with `SHA256SUMS`. The known-good Mission 10 module behavior must not be
overwritten again until that recovery check is complete.

**BAM-O-METER: 4/10** — source breadth and offline fault coverage are good,
but the physical acceptance gate and safe final handset state are not met.

## 2026-12-19 — Mission 11 continuation: initialization fix, BLOCKED

This entry supersedes the older repeated "latest" labels below. Mission 10
PASS remains the prerequisite evidence; Mission 11 acceptance is not met.
Entry source HEAD `274648dbb5449f9169ecb4607a4a81d08e791a96`, branch
`cs/pwn-cam-final`; PR #126 verified OPEN/unmerged.

Fixed an uninitialized `ret` in `csis_vb2_start_streaming()` at
`drivers/s10-camera-v4l2/exynos9820-csis.c:1485`: the idle-entity path read it
before assignment. It now starts at zero. This is a definite source defect,
not a demonstrated explanation for all historical `STREAMON: Broken pipe`
failures. Source SHA256 after fix:
`3d8ce5b8adc60915d54e4ef44c7ac3a96d8b4b066f73278837e81f641926d88b`.

Validation this continuation: 41 pytest passed, 52 offline gate tests OK,
`git diff --check` clean. Native build attempted in isolated module directory
`/root/cam-m11-ret-init-274648db`, but stopped with exit 143 and an empty log:
other make processes (25708, 53245, 54030, 61152) were concurrently using
`/root/usbc-kernel-candidate`. Only our exact-argv-verified make PID 62378
was terminated. No new module, ABI qualification, deployment or physical
capture result is claimed. Other builds and untracked bam-cam files preserved.

Live SSH verified kernel `4.14.253-g73727632c863-dirty #16`, boot ID
`452eb42e-efee-4e3f-ac35-e6388d14a240` (unchanged); runtime active/exited 0,
media0/1/2 present. NetworkManager-wait-online remains failed. Presence of
nodes and successful runtime activation do not establish camera health.
All ten files in `/root/cam-m11-pre/SHA256SUMS` verified OK; installed recovery
artifacts unchanged (full hashes in Mission 11 escalation report).
No live reload, rebind, capture or privacy/security changes. Reboots/flashes
issued this continuation: **0/0**; no new boot observed.

Next: coordinate exclusive use of the #16 build tree, build/qualify the fix,
and arrange the escalated bounded graph/format diagnosis with the owner
before disruptive live work. Historical -32 is EPIPE, not EBUSY; the kernel
clears entity pipes during failure unwind, so null pipes after failure are
not proof of a lifetime defect. Repeated switches, concurrent hardware clients,
and the control-validation matrix remain unaccepted. Stay on Mission 11;
do not start Mission 12. Subjective BAM-O-METER: **4/10**.

### Corrected diagnosis and next experiment

Read-only comparison with the actual #16 kernel source found:

- `/root/usbc-kernel-candidate/drivers/media/media-entity.c:453` returns
  `-EBUSY` for a conflicting non-null pipeline; this is not the recorded -32.
- Lines 493–500 propagate a link-validator error; lines 529–532 decrement
  stream counts and clear entity pipes on failure. The earlier report's
  assertion that null pipes imply pipeline lifetime corruption is unsupported.
- Local `exynos9820-csis.c:1652` (`csis_video_link_validate`) returns `-EPIPE`
  on format mismatch. The subdevice validator at line 1359 is another
  possible source; neither has yet been isolated by live evidence.
- Local `exynos9820-csis.c:1485` used an indeterminate `ret` before the
  pipeline call. The one-line initialization fix is offline-tested only.

No further live retry was made against the escalated blocker. Next experiment,
after build coordination and owner coordination for disruptive operations:
qualify a candidate against the unchanged #16 configuration/export tables;
first collect enabled graph links and ACTIVE sensor/CSIS/video formats, then
use one bounded start with validator-specific diagnostics if necessary. Keep
all format validation and privacy gates enabled. Do not clear more graph state
or repeat reload loops on the basis of post-unwind null pointers. Retain the
verified Mission 10 rollback; no artifact approval is implied by this report.

Commands/evidence for this continuation:

```sh
python3 -m pytest tools/s10plus/tests/test-camera-runtime.py tools/s10plus/tests/test-camera-csis-irq.py tools/s10plus/tests/test-camera-first-light.py tools/s10plus/tests/test-camera-handoff.py tools/s10plus/tests/test-camera-dtbo-pack.py -q
python3 tools/s10plus/tests/test-camera-offline-gates.py -q
git diff --check
# Native handset, attempted build only (terminated, exit 143):
make -C /root/usbc-kernel-candidate ARCH=arm64 CROSS_COMPILE=aarch64-redhat-linux- M=/root/cam-m11-ret-init-274648db CC=aarch64-redhat-linux-gcc LD=ld OBJDUMP=objdump NM=nm KCFLAGS="-Werror=uninitialized -Werror=maybe-uninitialized" modules
# Read-only rollback verification on handset:
sha256sum -c /root/cam-m11-pre/SHA256SUMS
```

Installed hashes re-read over verified SSH (not new build artifacts):

| Artifact | SHA256 |
|---|---|
| s5k-cis.ko | `8b10992c578369ec86960b4147a95ba200200075a182c1ee856a8c2dd31f967c` |
| exynos9820-csis.ko | `d028d2a9c2d9ae521968d314d67ca1d3e4ee84a302250a50b7cfdd94d79483c2` |
| camera-runtime.dtbo | `8a352a39f261e1492214e90902332365fa75cde3fd6fbed95c7b6ec09206e906` |
| runtime-approved.json | `f740496fa87df3fe222c27c6bea26b635e79ac4dee69968a8e2bd868d56f21a1` |
| nuxel-camera-runtime | `be6dce550788e5ce3a4d74b30a858559846d4b3ea6bb1171ef080f4e6b9808ed` |

The initial remote `rg` read failed because rg is unavailable on the handset;
the bounded source read was completed with grep/sed. Neither media-ctl nor
v4l2-ctl was found on PATH; no new graph ioctl or capture was attempted.
