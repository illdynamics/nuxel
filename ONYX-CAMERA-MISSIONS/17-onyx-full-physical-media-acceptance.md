# ONYX MISSION 17 — FULL PHYSICAL MEDIA ACCEPTANCE

## Objective
Complete both-app, five-sensor acceptance matrix.

## Execution contract
Work in `~/x/nuxel-cam-final`, branch `cs/pwn-cam-final`, PR #126 (keep open, unmerged). Target beyond2lte SM-G975F rev26. Use verified `ssh nuxel-s10` or `ssh -i ~wicked/.ssh/wicked_wqn_id_rsa -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes root@10.11.12.99`. Never expose credentials. Firmware reference: `~/x/nuxel/packs`.
Read the latest checkpoint in `pwn-cam-final-run-ledger.md` and relevant source only. Verify HEAD and live state as needed; preserve dirty work and other agents' changes. Do not repeat completed inventory. Implement, build, test and deploy only within this mission. Native Linux only: no Android HAL, Bionic, libhybris, fake frames or permission bypasses.
No unrestricted I2C scans, forced probes, unknown GPIO toggles, overvoltage, vendor STREAMON, speculative DTB/DTBO flashes or fabricated approval manifests. Boot-critical changes require exact artifact qualification, verified backups, rollback and explicit artifact-specific owner approval. Prefer compatible modules and guarded runtime overlays. Coordinate live changes; request owner action for disruptive operations. Never weaken privacy or security gates.
After three distinct evidence-backed attempts at one unresolved blocker, stop and write an escalation with exact source locations, commands, errors and proposed next experiment. Do not repeat identical failures. Never claim a test passed without evidence.
At exit update current-state, implementation-plan and run-ledger markdown files; record source SHA, kernel, artifact hashes where applicable, tests, results, remaining blocker, reboot/flash count and next mission. Commit verified changes and push normally if safe; never force push or merge. Keep private media, keys and backups out of Git. Report PASS, BLOCKED or ALREADY_VERIFIED, and a subjective BAM-O-METER separately from actual test results. Stop at this mission boundary.

## Prerequisite
Mission 16 PASS or ALREADY_VERIFIED with evidence. If absent, stop rather than assume.

## Tasks
For every sensor and both apps, capture consented non-sensitive photo and >=15s video with movement and audible sound. Verify dimensions, decoding, orientation, variation, gallery and persistence; ffprobe/ffmpeg decode, astats, timestamps, duration, non-frozen frames, audible audio, A/V sync and independent playback. Keep media private; commit sanitized checksums/results.

## Acceptance gate
Ten app/sensor combinations pass photo and A/V tests; any unsupported combination remains explicitly blocked.

Begin execution now. Do not start the next mission.
