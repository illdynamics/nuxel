# PERF10 — redundant polling (offline candidate)

Base: `5f120dd7faf204a3fa009c42d13b71556fa8dd46`. Scope is deliberately limited to read-only Home metrics/graphics and PenGuru model-download UI status. No kernel, systemd, lock/auth, radio, Wi-Fi, telephony, audio, hotspot or bridge-provider changes.

- Home metrics: unchanged lifecycle notifications no longer restart the loop; actual hide/disable cancels scheduled work and aborts the active fetch where supported. Serial fencing still rejects late completions. Actual configuration changes still resample. Graphics status is single-flight at UI level with its original 2.5 s timeout and 60 s freshness window across Home re-entry.
- Model downloads: no perpetual idle timer. Start status polling when a job is accepted, keep the 1.5 s cadence after completion of each status pass, and stop on terminal jobs or disabled library. Do not change the actual downloader or service.
- Deferred intentionally: foreground watchdog, lock reconciliation, screen wake, lockscreen indicators, topbar radio/notification safety reads, tether and hotspot status, clock/alarm timing, device settings visibility poll and native service loops. These require additional provider/lifecycle evidence before removal.

## Deployment cache
Home worker and manifest advance together to `v0917-perf10-poll01`, and changed script/module URLs are versioned. No profile or authentication storage reset. Deploy changed runtime assets together and verify loaded bytes before measurements.

## Verification
Added `node tests/perf10/test_redundant_polling.js` (fake clock, fetch and model job). Run it on a checkout; connector-only environment cannot execute Node against repository checkout. Also run PERF02/03/08 and existing shell/indicator/clock/network tests. No physical performance measurements or regression results claimed. Do not deploy or merge as validated until tests and physical gate pass.
