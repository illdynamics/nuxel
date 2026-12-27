# SOLARFLARE HIGH — MISSION 21 R5 FINAL CONQUEST
## GPUBAMAGEDDON — ACTION ONLY — NO REDISCOVERY

Continue M21 from the latest pushed checkpoint `7874cebc9f55244af002c07337cb3ceed411954a` (verify current HEAD). Read the complete original `m21-r4-revised-live-finisher.md` and latest acceptance report, run ledger and current state. R4 camera-only scope, all 18 gates, thresholds, safety restrictions and existing routine live authorization remain controlling. This is a continuation, not a replacement or relaxation of R4.

Worktree `~/x/nuxel-cam-final`; branch `cs/pwn-cam-final`; PR #126; handset `ssh nuxel-s10`, SM-G975F beyond2lte rev26. Preserve concurrent agents' work. Verify identity, boot ID, hashes and exclusive camera lease before touching hardware. No duplicate routine approval; never steal a competing lease. No reboot, flash, boot writes, module experiments, FIMG2D, hardware codec work, new sensor modes or security bypass. No MacBook sounds/beeps. Preserve existing working modes and latest PRE24C authorization boundaries.

## 01 — Recover interrupted test before repeating anything

Usage exhaustion interrupted the previous session after commit/push. Recover existing 600-second test process, exit status, consumer count, timestamps, engine counters, journal, thermal and memory evidence. If still running, collect evidence without disrupting it. If complete, validate against R4 thresholds; if evidence missing or failed, rerun safely. Do not infer PASS from elapsed time or service status.

Historical evidence: V2 idle test 10/10, 60 buffers each on unchanged node 71, fresh 12-buffer exports, 600 GPU frames, zero gaps/no-buffer events, ten marker hashes, CSIS suspended. V4 7200 consumer buffers exit 0; 7241 GPU frames / 120.684s = 60 FPS; zero gaps/no-buffer events, copy_raw=0, copy_pub=0, upload=0.000ms. Installed V4 SHA256 d9cd3abcfe2b0ed0a750b3d7b3625e96bec0c423b4711d45e1cae5764ea8b611; rollback /root/nuxel-camera-rollback/mission21-r4-recycle-v4-20261226/. Verify actual current state; historical hashes are not live proof.

## 02 — Close active recycle and ownership

Earlier 600s attempt stopped after 4421 frames / 73.662s at 60 FPS because V4L2 stalled and the engine replaced the node. V4 routes bounded active recycle through fresh RAW exports/imports and queries fresh stride. Establish whether an actual recycle occurred in successful tests. Prove node/link continuity and resumed unique frames after a real or safely controlled recoverable capture interruption; use non-destructive test seams if necessary and distinguish simulated from physical evidence. Audit EGL thread detach/ack, fences, marker thread join/restart, QBUF/DQBUF balance, exact mmap lengths, fresh stride, partial export failure cleanup, fd lifetime, bounded recovery and fail-closed fallback. Never reuse old exports across REQBUFS generations. Fix concrete defects, build, checksum, stage, backup, deploy and retest. Rerun affected idle regression including `tools/s10plus/tests/mission21-idle-reacquire.sh` and prove graphical reacquisition and privacy indicators separately.

## 03 — Finish real applications

Qualify Nuxel Camera GTK, Nuxel Camera PWA/WebKitGTK and independent unmodified GNOME Snapshot Flatpak through normal authorized portal and identity mechanisms. Trace actual buffer negotiation, visible moving preview, photo capture, software recording and shutdown. Remove avoidable copies and conversions using supported APIs only. Measure sensor, ISP, PipeWire and visible preview FPS separately; actual DMA-BUF/MemFd type, CPU copies, GPU passes, latency and fallback. Never equate fakesink or negotiated format with graphical acceptance. Preserve supported compatibility fallback and document unavoidable copies. If interactive consent or scene adjustment is genuinely necessary, record exact owner action and continue independent gates.

## 04 — Finish physical qualification

Execute R4 sections 07–11 in full, reusing historical results only with explicit source/artifact parity and unchanged behavior. Five physical sensors: rear_main S5K2L4, rear_wide S5K3P9, rear_tele S5K3M3, front_main S5K3J1, front_aux S5K4HA. Use existing authorized modes only. Complete all twenty directed lens transitions, verifying old GPU work retirement, correct sensor/stride/new frames and safe failed-transition rollback. Rear_wide existing 2304x1728@60: 20 start/stop, 10 immediate restart, 10 app close/reopen, 10 recording start/stop, 10 forced consumer termination/reconnect, representative existing 30/60 configurations and lens transitions, 60s full-rate and 600s sustained load. Verify unique frames, gaps, delivered cadence, memory/fd stability, thermals, CPU/GPU utilization, latency and P95, no starvation or kernel faults. Preserve quality and unrelated services.

Qualify actual supported software recording profiles and playback, real mic/A/V, valid finalization, duration, no orphan encoders or ownership. Separate sensor/ISP/encoded FPS; hide unsupported higher profiles with measured reasons. Complete R4 privacy, permission denial, identity isolation, revocation, idle indicator, resource release, fallback and system regressions. Do not weaken security. Hardware codecs are DEFERRED_OUTSIDE_CAMAGEDDON, never PASS.

## 05 — Final audit and durable handover

Audit all 18 original R4 gates individually: 01 GPU, 02 sensor export, 03 RAW copy elimination, 04 rear_wide starvation, 05 GTK, 06 PWA, 07 Snapshot, 08 five sensors, 09 app lifecycle, 10 recording, 11 lens switching, 12 idle/reacquire, 13 endurance/performance, 14 privacy/ownership, 15 fallback, 16 durable parity, 17 regression, 18 explicit scope tracking. For each provide PASS/FAIL/BLOCKED/PENDING, exact evidence paths, artifact hashes and commands. Retain all original thresholds and requirements. Run second pass on actionable failures. Three distinct safe attempts on one blocker trigger independent work, not premature termination. No known crashing experiments. No fake PASS.

Update mission21-final-lifecycle-acceptance.md, relevant original M21 acceptance/copy ledger, current state, implementation plan and run ledger. Verify packaging and installed/source parity, tests and git diff --check; commit/push without overwriting other agents' work. Leave handset healthy, idle, camera resources released, privacy state correct, normal services operational and rollback verified. Report reboots/flashes and any unresolved evidence. Do not start M22 physical work.

Only issue `MISSION_21_REVISED_SCOPE_PASS` and M21 100% when every mandatory revised gate passes. Otherwise use the appropriate R4 incomplete verdict, exact remaining blockers, resumable commands and safe state. Report M22 readiness separately according to controlling prerequisites. Continue executable engineering until complete or genuine external dependency/runtime limit; do not stop at documentation or a successful build.

FIX. BUILD. DEPLOY. TEST. MEASURE. REPEAT. FINISH.
