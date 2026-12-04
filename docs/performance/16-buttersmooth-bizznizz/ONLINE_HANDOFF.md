# ButterSmooth Bizznizz — online candidate handoff

Base: 0a00060b7043d42853026c583f712ec052b6c6ea (v0.9.26-beta); PR #74 already merged. Target v0.9.27-beta after live acceptance. This is an experimental source candidate, not an accepted handset fix.

## Live investigation checkpoint

Read [FINAL_REPORT.md](FINAL_REPORT.md) before deploying. The current handset
still spends 53.611 s in keepawake, but the matching kernel and boot journal
challenge the historical **core-write** attribution: RDMA can synchronously
resume its parent and wait on an earlier firmware request. Core exclusion alone
is not a proven latency fix. Individual-write timing is still required.

No runtime change or reboot was performed in this checkpoint: independent
recovery confirmation and physical owner participation are pending. Protected
backups and a scoped restore procedure are prepared. The live reload script/unit
also differ from canonical source, and installed version declarations disagree.
Do not overwrite those differences with a broad deployment.

Host regressions pass except the byte-identical pre-existing graph findings.
New sysfs behavior, deployment-preview and capture/parity tests pass. Release
capture/verification now rejects inconsistent installed versions, corrupt or
stale inventory/BOOT evidence, and (in CI) live-payload contents differing from
source or the installed inventory. Existing release artifacts fail these gates;
they have not been relabeled. Repository version remains v0.9.26-beta, and the
PR must remain draft until the full mission is accepted.

## Changes
- Exclude only the two abox-core glob matches from the keepawake loop. Keep RDMA/effect, radio ordering, firmware reload and audio unit ordering unchanged. Log actual pin failures while preserving legacy best-effort exit behavior.
- Reconcile missing Fedora rootfs and live-payload wiring for canonical keepawake script and unit; image enablement mirrors previously reported live multi-user.target.wants link. Verify live enablement before deployment; live deploy does not create that link automatically.
- Extend PERF-06 regression test with core exclusion mutation and packaging checks.

## Evidence and limits
PERF-06 FINAL_REPORT documents 53.7–53.9 s core pin delay, 38.108 s fallback service, earlier radio start (~10.8 s), IMS ~62.26 s, total ~73.901 s. These are historical, not current live timings. The core write is a suspect, not proof it is redundant. Kernel PM path must be confirmed on the matching vendor source; the full driver is not in the tracked kernel patches. Never rely on runtime_status=unsupported alone. The reload script separately warns about uninterruptible resume; timeout cannot kill a D-state task. Do not start overlapping PM cycles.

## Live agent gates
Capture known-good files, enablement, boot IDs and hashes; compare current main and live state. Establish before boot baseline, then candidate reboot and third confirmation boot under comparable conditions, ideally three each. Record actual interactive lockscreen, Home, multi-user, CP, LTE, IMS, audio readiness and first media/call latency separately. Preserve MUB0, NORMAL, data-path pins, two-way speech and mic, speaker, jack, USB-C and supported routes; test extended idle/suspend/resume; preserve lock pattern/PIN fallback, wrong credential rejection, SMS in/out, Wi-Fi/LTE/hotspot, GPU and SSH. Restore known-good if regressions. TWRP is failure. No kernel/partition writes for this userspace candidate.

Investigate fallback ExecCondition wait (60 s) and current launcher readiness ownership; do not remove fallback or mark Home ready prematurely. Investigate NetworkManager-wait-online only if still present and dependencies proven redundant. Audit firmware reload timer, asynchronous readiness, D-state writes, global pkill fallback and fixed sleeps; no cosmetic changes or parallel PM races. Profile CPU/frame latency/idle and avoid tuning without evidence.

Release: version lockstep to v0.9.27-beta, refresh documentation and installed BOOT/userspace manifest/GPU checksums from actual live state, validate image and live payload parity including effective units. Existing INSTALLED-IMAGES.json names v0.7.4-beta and explicitly distinguishes CI rebuild from installed bytes; do not relabel stale capture. No private device identifiers, credentials, or subscriber data in new reports. Commit and push without force; merge via PR only after owner gates, no bypass of protection. Main push triggers release.yml; confirm trigger once and stop, no workflow monitoring.

Status: candidate only; native tests, build, physical device, acceptance and release pending.
