# ONYX MISSION 20 — FINAL PACKAGING DOCUMENTATION AND PR

## Objective
Qualify reproducible release and close evidence gaps.

## Execution contract
Work in `~/x/nuxel-cam-final`, branch `cs/pwn-cam-final`, PR #126 (keep open, unmerged). Target beyond2lte SM-G975F rev26. Use verified `ssh nuxel-s10` or `ssh -i ~wicked/.ssh/wicked_wqn_id_rsa -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes root@10.11.12.99`. Never expose credentials. Firmware reference: `~/x/nuxel/packs`.
Read the latest checkpoint in `pwn-cam-final-run-ledger.md` and relevant source only. Verify HEAD and live state as needed; preserve dirty work and other agents' changes. Do not repeat completed inventory. Implement, build, test and deploy only within this mission. Native Linux only: no Android HAL, Bionic, libhybris, fake frames or permission bypasses.
No unrestricted I2C scans, forced probes, unknown GPIO toggles, overvoltage, vendor STREAMON, speculative DTB/DTBO flashes or fabricated approval manifests. Boot-critical changes require exact artifact qualification, verified backups, rollback and explicit artifact-specific owner approval. Prefer compatible modules and guarded runtime overlays. Coordinate live changes; request owner action for disruptive operations. Never weaken privacy or security gates.
After three distinct evidence-backed attempts at one unresolved blocker, stop and write an escalation with exact source locations, commands, errors and proposed next experiment. Do not repeat identical failures. Never claim a test passed without evidence.
At exit update current-state, implementation-plan and run-ledger markdown files; record source SHA, kernel, artifact hashes where applicable, tests, results, remaining blocker, reboot/flash count and next mission. Commit verified changes and push normally if safe; never force push or merge. Keep private media, keys and backups out of Git. Report PASS, BLOCKED or ALREADY_VERIFIED, and a subjective BAM-O-METER separately from actual test results. Stop at this mission boundary.

## Prerequisite
Mission 19 PASS or ALREADY_VERIFIED with evidence. If absent, stop rather than assume.

## Tasks
Run camera-offline.yml equivalent and relevant A52 tests, camera runtime/first-light/handoff/media/native tests, clean compilation/modpost/ABI, Python, ShellCheck, JS, DT validation, packaging, services, integration and git diff --check. Ensure normal build/install integration, no temporary dependencies. Update current-state, plan, ledger and acceptance.md; update PR #126. Report root causes, architecture, five sensors, both apps, media/audio/sync, performance, thermal, persistence, endurance, regressions, reboot/flash count, SHA and limitations.

## Acceptance gate
Declare CAMERA_FULLY_FUNCTIONAL only if every original acceptance gate is evidenced; keep PR unmerged pending owner approval.

Begin execution now. Do not start the next mission.
