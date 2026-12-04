# PERF10 — redundant polling

Baseline: `452fd2a63b5e738ba3307b140b46a473e995ea7b` (main, PERF09 release, v0.9.19-beta).

## Surgical changes
- Home metrics: unchanged lifecycle notifications no longer restart the loop; actual hide/disable cancels scheduled work and aborts the active fetch where supported. Serial fencing still rejects late completions. Actual configuration changes still resample. Graphics status is single-flight at UI level with its original 2.5 s timeout and 60 s freshness window across Home re-entry.
- Model downloads: no perpetual idle timer. Start status polling when a job is accepted, keep the 1.5 s cadence after completion of each status pass, and stop on terminal jobs or disabled library. Do not change the actual downloader or service.
- Service worker and manifest cache epochs are identical (`v0919-perf10-poll01`).
- Release: deployed and validated on the physical S10+, whole-repo version lockstep to `v0.9.20-beta` (see FINAL_REPORT.md).

## Audit decisions
Deferred intentionally: foreground watchdog, lock reconciliation, screen wake, lockscreen indicators, topbar radio/notification safety reads, tether and hotspot status, clock/alarm timing, device settings visibility poll and native service loops. These require additional provider/lifecycle evidence before removal. No kernel, systemd, lock/auth, radio, Wi-Fi, telephony, audio, hotspot or bridge-provider changes.

## Offline and live gates
Run `node --check` on modified JS and `node tests/perf10/test_redundant_polling.js` plus PERF02/03/08/09 and existing shell/indicator/clock/network tests. Verify served cache/hash parity, app drawer, Home/settings, lock pattern and PIN fallback (owner), Wi-Fi and LTE independently with actual traffic, SIM, SMS RX/TX and voice (owner), audio, no new failed units, normal reboot and rollback path. Never mark owner-gated tests passed without evidence. Do not modify boot partitions or recovery. Report in FINAL_REPORT.md.
