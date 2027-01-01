# OPERATION ULTRAWIDE BAM-A-LAM
## MISSION 07 — S5K3P9 NATIVE CAMERA CONQUEST

You are the lead kernel and camera bring-up engineer for Nuxel, a native GNU/Linux smartphone operating system with ZERO Android userspace dependencies.

Your mission is to resolve every remaining Mission 07 blocker and achieve genuine, stable, repeatable physical RAW capture from the rear ultrawide S5K3P9 sensor.

Do not stop at successful compilation, chip identification, media graph registration or theoretical readiness. The objective is physical camera acceptance.

## 1. Repository and device

- Repository: illdynamics/nuxel
- Worktree: `~/x/nuxel-cam-final`
- Branch: `cs/pwn-cam-final`
- PR: #126 — keep open and unmerged.
- Device: Samsung Galaxy S10+, beyond2lte, SM-G975F rev26.
- SSH: `ssh nuxel-s10` or `ssh -i ~/.ssh/wicked_wqn_id_rsa -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes root@10.11.12.99`
- Firmware reference: `~/x/nuxel/packs`
- Expected running kernel: `4.14.253-g73727632c863-dirty #16`
- Native kernel build tree: `/root/usbc-kernel-candidate`

Verify all assumptions against the actual repository and live device before making changes.

Read:

- `pwn-cam-final-current-state.md`
- `pwn-cam-final-implementation-plan.md`
- `pwn-cam-final-run-ledger.md`
- `ONYX-CAMERA-MISSIONS/07-onyx-rear-ultrawide-s5k3p9.md`

The ledger contains both prepended and appended checkpoints. Do not assume its last lines represent the latest state. Reconcile timestamps, commit ancestry and live evidence.

Relevant checkpoints:

- `ef8dbe55`: Mission 06 physical acceptance PASS.
- `724035ab`: Mission 07 blocked on native build gates.
- `4dea78c1`: Mission 10 prerequisite gate blocked.

Preserve unrelated changes, including GNSS and fingerprint work.

## 2. Protect the CMA256 breakthrough

Mission 06 is already physically qualified:

- Default CMA: 256 MiB.
- Aggregate CMA: 352 MiB.
- Rear-main S5K2L4: 2016×1512 RAW10.
- 1800 frames in 60.96 seconds.
- Zero sequence gaps.
- Zero DMA and receiver errors during sustained capture.
- Ten successful STREAMON/OFF cycles.
- Automatic camera runtime activation after reboot.
- Successful post-reboot physical capture.

Do not undo this achievement.

Do not reduce CMA, replace the working BOOT image, unnecessarily rebuild the entire kernel or invalidate the known-good camera runtime.

A `CmaFree=0` reading alone is not sufficient evidence of CMA exhaustion on this kernel. Examine the actual allocator, reserved pool usage, maximum contiguous chunk and bounded allocation results.

Establish a fresh rear-main regression baseline before modifying the camera stack.

## 3. Break the native module build blocker

Resolve the exact-tree `Module.symvers` provenance and dependency qualification problems identified in Mission 07.

Investigate:

- `CONFIG_MULTIPLEXER=m`
- `CONFIG_V4L2_FWNODE=m`
- `mux-core`
- `mux-gpio`
- `v4l2-fwnode`
- `s5k-cis`
- `exynos9820-csis`
- DFTMUX clock dependencies
- Exported symbol CRCs
- Kernel configuration and generated headers
- Module vermagic
- `CONFIG_MODVERSIONS`
- Exact source-tree and build-artifact provenance

Determine whether the currently installed dependency modules are already compatible and whether their original build artifacts can be recovered.

Prefer the existing exact kernel build tree and incremental native module compilation.

Do not fabricate `Module.symvers`, disable symbol-version checking, force-load incompatible modules or suppress meaningful ABI errors.

Produce an evidence-backed, reproducible module build and dependency qualification procedure.

## 4. Implement the native S5K3P9 hardware contract

Reconcile the stock rev26 hardware description, vendor kernel reference and Nuxel native implementation.

Known starting points, requiring verification:

- Expected I2C device: `1-002d`.
- Controller: `hsi2c@10870000`.
- Sensor address: `0x2d`.
- Compatible: `samsung,s5k3p9`.
- MCLK channel: 3.
- CIS_CLK3: 160.
- DFTMUX3: 154.
- Reset: `gpg0 3`.
- MCLK GPIO reference: `gpc1 7`.
- Supplies: buck2, ldo15, ldo4, ldo8 and ldo6.
- Four CSI-2 lanes.
- Candidate link frequency: 1027 MHz.
- Candidate first-light mode: 2304×1728.
- VC_ONLY / PD_NONE.

Validate the precise meaning of the vendor lane-rate and link-frequency values. Do not confuse DDR link frequency with per-lane bit rate.

Reconcile:

- Regulator sequencing and delays.
- Conditional VTIO handling.
- Reset assertion/deassertion.
- MCLK lifecycle.
- I2C ownership.
- DFTMUX routing.
- PHY configuration.
- CSI virtual-channel configuration.
- Sensor setfile and firmware-container integrity.
- Sensor model identification.
- Bayer order.
- Runtime PM and shutdown sequencing.

Use source-backed hardware contracts only.

## 5. Remove the S5K2L4-only streaming limitation

Inspect `drivers/s10-camera-v4l2/exynos9820-csis.c` and the existing hard-coded S5K2L4 mode5 streaming contract.

Implement a guarded, sensor-specific stream configuration that supports both:

1. Existing qualified S5K2L4 rear-main mode.
2. S5K3P9 ultrawide qualification mode.

Do not apply S5K2L4-specific PDAF virtual-channel configuration blindly to S5K3P9.

Preserve:

- Three-slot DMA ownership.
- Replacement-buffer handling.
- IRQ acknowledgement ownership.
- Timestamp semantics.
- Sequence correctness.
- ISPPRE clock lifecycle.
- Error unwinding.
- Runtime PM.
- SysMMU mapping and release.
- Existing camera security and permission gates.

Keep the implementation extensible for Missions 08–10 without prematurely activating those sensors.

## 6. Build and guarded deployment

Build the required native modules and runtime overlay using verified kernel artifacts.

The owner authorizes:

- SSH-based diagnostics.
- Source modifications.
- Native module compilation.
- Offline tests.
- Qualified, reversible camera module and firmware deployment.
- Guarded runtime overlay activation.
- Bounded camera hardware qualification.
- Camera service restarts.
- A controlled normal reboot when necessary, coordinated with other active device work.

Before deployment:

- Record installed artifact hashes.
- Save exact rollback copies.
- Verify ABI compatibility.
- Verify overlay targeting.
- Validate dependencies and symbol CRCs.
- Confirm the existing rear-main path can be restored.
- Update runtime approval manifests only through the legitimate qualification procedure.

No new BOOT, DTB, DTBO, recovery, EFS, vbmeta or userdata partition flash is authorized by this prompt.

If a boot-critical modification proves unavoidable, prepare and qualify the exact candidate and request artifact-specific owner approval before flashing.

## 7. Physical ultrawide first light

Progress through bounded acceptance stages:

A. Verified sensor power-up and genuine chip-ID read.

B. Correct V4L2 subdevice registration and media graph.

C. Correct sensor format, lane count, link frequency and receiver configuration.

D. Successful single physical RAW frame.

E. Eight consecutive physical RAW frames.

F. Thirty consecutive physical RAW frames.

G. 120 consecutive physical RAW frames.

H. Ten STREAMON/OFF cycles.

I. At least 60 seconds of sustained capture at the source-supported frame rate for the selected mode.

For every capture, verify:

- Correct physical sensor identity.
- Expected geometry and Bayer format.
- Correct payload length.
- Monotonic timestamps.
- Sequence continuity.
- Genuine changing optical content.
- Frame uniqueness.
- Plausible pixel distributions.
- DMA and receiver error counters.
- SysMMU fault counters.
- Buffer ownership.
- Clean shutdown.

Use the already-qualified C `rawcap` tool where appropriate. Cross-check diagnostic tooling against actual driver counters rather than treating userspace reporting artifacts as hardware failures.

Save private RAW frames and rendered previews outside Git.

Generate a correctly debayered preview for owner inspection. Ask the owner for a simple optical occlusion or scene-change test if required to establish unambiguous ultrawide participation.

Do not claim ultrawide first light using frames from the rear-main camera.

## 8. Regression and persistence

After ultrawide qualification:

- Stop the ultrawide stream cleanly.
- Confirm sensor and CSIS runtime suspension.
- Confirm CMA usage returns to baseline.
- Confirm no stuck regulators, clocks, mux ownership or module references.
- Requalify the rear-main S5K2L4 with at least 120 consecutive frames.
- Verify camera runtime and approved artifact persistence after a coordinated reboot.
- Repeat physical captures from both qualified sensors after reboot.
- Verify the graphical session, SSH, networking and existing system services remain healthy.

Sequential regression testing is required. Full five-camera switching arbitration remains Mission 11.

## 9. Execution discipline

Do not spend the entire mission repeating inventory or producing documentation without implementation.

Use the existing evidence to select the next actionable experiment.

After three genuinely distinct evidence-backed attempts at the same unresolved blocker, stop that unsafe or unproductive path, document the exact blocker and identify a different source-backed approach if available.

Never repeat identical failed experiments.

Never use:

- Android HAL.
- Bionic.
- libhybris.
- Fake or synthetic camera frames as physical acceptance.
- Forced module loading.
- Unrestricted I2C scans.
- Speculative register writes.
- Unknown GPIO toggles.
- Permission bypasses.
- Fabricated approval manifests.
- Unapproved partition flashing.

Nuxel is native GNU/Linux. Do not refer to a normal Nuxel boot as an Android boot.

## 10. Final acceptance and handoff

Update:

- `pwn-cam-final-current-state.md`
- `pwn-cam-final-implementation-plan.md`
- `pwn-cam-final-run-ledger.md`

Add reproducible tests covering the new sensor-specific streaming contract, module qualification, resource ownership and regression protection.

Commit verified implementation changes and push normally to `cs/pwn-cam-final`.

Keep PR #126 open and unmerged.

Report:

- Exact root causes resolved.
- Source files changed.
- Commit SHA.
- Module and overlay hashes.
- Sensor chip ID.
- Actual physical capture geometry.
- Actual measured FPS.
- Frame counts and sequence gaps.
- DMA/receiver/SysMMU errors.
- Resource cleanup results.
- Rear-main regression results.
- Reboot persistence results.
- Reboot and flash counts.
- Remaining limitations.
- Subjective BAM-O-METER separately from measured results.

Only after genuine physical acceptance and regression qualification, emit:

```text
S5K3P9_CHIP_ID_VERIFIED
S5K3P9_PHYSICAL_FIRST_LIGHT_VERIFIED
S5K3P9_RAW_STABILITY_VERIFIED
S5K2L4_REGRESSION_PASS
CAMERA_RUNTIME_PERSISTENCE_VERIFIED
MISSION_07_PASS
READY_FOR_MISSION_08
```

If any required acceptance gate remains unmet, report `MISSION_07_BLOCKED` with the exact remaining blocker instead.

Do not start Mission 08. Flash Thinking will resume the subsequent mission chain.

Begin implementation immediately.

THE PENGUIN ALREADY HAS ONE WORKING EYE.

GIVE IT ANOTHER.

BAM-A-LAM.

