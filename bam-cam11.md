# ONYX MISSION 11 — CAMERA SWITCHING AND SHARED RESOURCES

## Objective
Make switching safe across all five sensors.

## Execution contract
Work in `~/x/nuxel-cam-final`, branch `cs/pwn-cam-final`, PR #126 (keep open, unmerged). Target beyond2lte SM-G975F rev26. Use verified `ssh nuxel-s10` or `ssh -i ~wicked/.ssh/wicked_wqn_id_rsa -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes root@10.11.12.99`. Never expose credentials. Firmware reference: `~/x/nuxel/packs`.
Read the latest checkpoint in `pwn-cam-final-run-ledger.md` and relevant source only. Verify HEAD and live state as needed; preserve dirty work and other agents' changes. Do not repeat completed inventory. Implement, build, test and deploy only within this mission. Native Linux only: no Android HAL, Bionic, libhybris, fake frames or permission bypasses.
No unrestricted I2C scans, forced probes, unknown GPIO toggles, overvoltage, vendor STREAMON, speculative DTB/DTBO flashes or fabricated approval manifests. Boot-critical changes require exact artifact qualification, verified backups, rollback and explicit artifact-specific owner approval. Prefer compatible modules and guarded runtime overlays. Coordinate live changes; request owner action for disruptive operations. Never weaken privacy or security gates.
After three distinct evidence-backed attempts at one unresolved blocker, stop and write an escalation with exact source locations, commands, errors and proposed next experiment. Do not repeat identical failures. Never claim a test passed without evidence.
At exit update current-state, implementation-plan and run-ledger markdown files; record source SHA, kernel, artifact hashes where applicable, tests, results, remaining blocker, reboot/flash count and next mission. Commit verified changes and push normally if safe; never force push or merge. Keep private media, keys and backups out of Git. Report PASS, BLOCKED or ALREADY_VERIFIED, and a subjective BAM-O-METER separately from actual test results. Stop at this mission boundary.

## Prerequisite
Mission 10 PASS or ALREADY_VERIFIED with evidence. If absent, stop rather than assume.

## Tasks
Implement arbitration for MCLK, I2C, mux, PHY, regulators and receivers. Stop previous stream before switching, release resources, validate supported AF, exposure, gain, orientation, stabilization and flash. Do not expose unsupported controls. Test repeated switches and concurrent clients.

## Acceptance gate
All supported switches work without stuck resources or regressions.

Begin execution now. Do not start the next mission.

do not hesitate, do not ask owner for approval, you are authorized to do whatever it takes to finish this mission.

Resume Mission 11 from the exact current checkpoint.

Astra already achieved 60/60 successful directed camera switches across all five physical sensors, successful individual RAW captures, automatic format alignment and CMA baseline recovery.

Preserve all existing changes and valid physical acceptance evidence. Do not restart Mission 11 or unnecessarily repeat completed tests.

Complete only the remaining work:

- Concurrent-client arbitration tests.
- Crashed-client recovery tests.
- Supported camera control validation.
- Final resource cleanup and regression verification.
- Update current-state, implementation-plan and run-ledger.
- Commit and push all qualified changes to cs/pwn-cam-final, keeping PR #126 open and unmerged.

Ensure exclusive access to the live camera stack and kernel build tree. Preserve other agents' work. Avoid unnecessary reboots and flashes.

Resolve any remaining failures and repeat affected tests if implementation changes invalidate previous evidence.

Declare MISSION_11_PASS only when every acceptance criterion is satisfied.

ACTION ONLY. FINISH THE MISSION. COLLECT THE BAM. STOP BEFORE MISSION 12.
