# ONYX MISSION 14 — NUXEL CAMERA PREVIEW AND PHOTOS

## Objective
Finish native GTK/PWA preview and still capture.

## Execution contract
Work in `~/x/nuxel-cam-final`, branch `cs/pwn-cam-final`, PR #126 (keep open, unmerged). Target beyond2lte SM-G975F rev26. Use verified `ssh nuxel-s10` or `ssh -i ~wicked/.ssh/wicked_wqn_id_rsa -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes root@10.11.12.99`. Never expose credentials. Firmware reference: `~/x/nuxel/packs`.
Read the latest checkpoint in `pwn-cam-final-run-ledger.md` and relevant source only. Verify HEAD and live state as needed; preserve dirty work and other agents' changes. Do not repeat completed inventory. Implement, build, test and deploy only within this mission. Native Linux only: no Android HAL, Bionic, libhybris, fake frames or permission bypasses.
No unrestricted I2C scans, forced probes, unknown GPIO toggles, overvoltage, vendor STREAMON, speculative DTB/DTBO flashes or fabricated approval manifests. Boot-critical changes require exact artifact qualification, verified backups, rollback and explicit artifact-specific owner approval. Prefer compatible modules and guarded runtime overlays. Coordinate live changes; request owner action for disruptive operations. Never weaken privacy or security gates.
After three distinct evidence-backed attempts at one unresolved blocker, stop and write an escalation with exact source locations, commands, errors and proposed next experiment. Do not repeat identical failures. Never claim a test passed without evidence.
At exit update current-state, implementation-plan and run-ledger markdown files; record source SHA, kernel, artifact hashes where applicable, tests, results, remaining blocker, reboot/flash count and next mission. Commit verified changes and push normally if safe; never force push or merge. Keep private media, keys and backups out of Git. Report PASS, BLOCKED or ALREADY_VERIFIED, and a subjective BAM-O-METER separately from actual test results. Stop at this mission boundary.

## Prerequisite
Mission 13 PASS or ALREADY_VERIFIED with evidence. If absent, stop rather than assume.

## Tasks
Inspect shell/nuxel-camera-native, pwa/nuxel-apps/camera-gallery, services/nuxel-bridge and configs/nuxel/camera. Use shared native backend. Implement live preview, lens switching, photo capture, gallery, orientation, supported controls, permission/error UI, mobile layout, privacy indicator and clean close.

## Acceptance gate
Real decoded photos and preview from Nuxel Camera; gallery persistence and clean release.

Begin execution now. Do not start the next mission.

You are explicitly authorized to gracefully close and relaunch the existing Nuxel Camera application, including PID 1232885 if it is still the correct process.

Continue Mission 14 immediately from the current deployed implementation.

Perform all remaining physical GTK and PWA preview, five-lens switching, orientation, real JPEG capture, gallery persistence, permission enforcement and clean-release acceptance tests.

Fix every encountered defect, deploy the corrections persistently and retest until MISSION_14_PASS.

Preserve Mission 13 qualification and unrelated agent work. Daylight optical calibration remains a separate Mission 12 gate.

Do not stop merely because an old camera application is running. You are authorized to manage camera application processes safely.

Commit and push the verified implementation. Stop at the Mission 14 boundary.

ACTION ONLY. FINISH THE CAMBAM.
