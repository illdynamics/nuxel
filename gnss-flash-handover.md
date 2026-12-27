# Operation XL-B — ONYX → FLASH Satellite BAMALAM Handover

ACTION ONLY. Continue the existing GNSS mission in `~/x/nuxel-pwn-gnss-final`, branch `cs/pwn-gnss-final`, PR #127.

Onyx has been running overnight and achieved genuine firmware-originated RPC-3 GetVersion responses. Preserve all its work, including uncommitted changes, deployed fixes, evidence and running experiments.

The owner is switching execution from Onyx to DeepSeek Flash.

## Immediate priorities

- Inspect the newest `bamalam-gnss-run.log`, current-state documentation, git diff, experiment scripts and live handset state.
- Determine whether experiment E8i completed or was interrupted. Check for surviving remote processes before starting another experiment.
- Reconcile deployed hashes, firmware generation, MCU state, temporary overrides and backups.
- Preserve the corrected SSP polling implementation.
- Do not restart the investigation from scratch.

## Current critical blocker

Genuine RPC-3 responses have been observed shortly after firmware loading, followed by repeated `bbd_do_transfer()` completion timeouts and kernel-triggered sensorhub resets.

Latest observed state:

- Probe B: RPC-3 absent after 8.5 seconds.
- Probe C: RPC-3 absent after 18.9 seconds.
- Repeated sensorhub reset work queued.
- Accelerometer and gyroscope messages still observed.
- `reset_mcu` triggered.
- E8i completion requires verification.

Hyperfocus on establishing and correcting the actual kernel/userspace transport and recovery conflict. Investigate IRQ handling, completion signaling, transport ownership, synchronization, reset scheduling and sensorhub lifecycle using matched source and live evidence.

Do not simply disable recovery or force readiness. Preserve working sensors and camera functionality.

## Completion targets

1. Stable MCU operation.
2. Sustained genuine bidirectional firmware communication.
3. Verified BRI startup and RF initialization.
4. Correlated GNSS application responses.
5. Genuine satellite acquisition.
6. Fresh validated satellite position.
7. Complete the remaining original Operation XL location, application and privacy acceptance gates.

The owner authorizes all necessary scoped implementation, compilation, deployment, SSH, service restarts, reboot, verified flashing, rollback, commits and pushes under the original Operation XL safety constraints.

The owner will be away. Work autonomously. Do not require physical interaction unless genuinely unavoidable. Preserve remote connectivity and maintain durable checkpoints.

No fabricated success, no Android userspace dependencies, no unnecessary repeated experiments, no voluntary stopping with actionable work remaining.

Continue from Onyx's exact latest state. FINISH THE MISSION.
