# NUXEL PERF13 — LIVE DEPLOYMENT, PERFORMANCE DIAGNOSTICS AND FULL REGRESSION VALIDATION

## Mission

Deploy, execute and validate PERF13 Performance Diagnostic Tooling on the physical Nuxel phone.

Repository:
https://github.com/illdynamics/nuxel

Branch:
`cs/perf13-performance-diagnostic-tooling`

Pull request:
https://github.com/illdynamics/nuxel/pull/86

Candidate commit:
`ba6cfe517e2212e8e36718253f44ee3818af8695`

## Device connectivity

Connect using:

```bash
ssh -i ~wicked/.ssh/wicked_wqn_id_rsa root@10.11.12.99
```

The target is the custom native Fedora-based Nuxel mobile Linux OS. Ignore Windows identity spoofing. The phone has a complete build toolchain available.

Deployment scripts are located in `./scripts`.

## STAGE 00 — Mandatory safety requirements

Preserve absolutely all existing working functionality.

Do not change:

- Kernel, boot image, DTB, DTBO, firmware or partitions.
- Shannon CP, SIPC5, RFS, RadioD, LTE, IMS, SMS or telephony.
- NetworkManager, Wi-Fi, routing, DNS, IPv4, IPv6 or CLAT.
- Lockscreen, pattern authentication, PIN fallback or other authentication methods.
- Systemd units, dependencies, enablement or startup ordering.
- GUI, compositor, framebuffer, navigation, GTK or PWA functionality.
- Nuxel Amp or audio routing.
- CPU governors, FPS limits, thermal protections or power-management policies.

Do not introduce a background diagnostics daemon, timer, service or persistent polling loop.

Do not use Android userspace dependencies.

Do not perform a full OS deployment for these diagnostic-only changes.

Never expose SSH keys, passwords, PINs, pattern coordinates, SMS contents, phone numbers, authentication material or other sensitive information in reports.

Returning to TWRP instead of booting Nuxel is always a FAILURE.

## STAGE 01 — Repository validation

Fetch the specified feature branch without overwriting existing uncommitted changes or unrelated local branches.

Verify the candidate commit and review its complete diff against the original base commit.

Expected PERF13-specific files:

- `tools/diagnostics/nuxel-perf-sample.py`
- `tests/perf13/test_perf_sample.py`
- `docs/performance/13-performance-diagnostic-tooling/README.md`

Verify that no existing production paths are changed by PERF13.

Run:

```bash
python3 -m py_compile tools/diagnostics/nuxel-perf-sample.py
python3 tests/perf13/test_perf_sample.py -v
```

Expected result: 9/9 tests passed.

Also execute the existing relevant PERF02, PERF03, PERF04, PERF06, PERF07 and PERF08 regression tests.

Compare existing service-graph verifier failures against the original baseline. Do not silently suppress failures.

## STAGE 02 — Physical device baseline

Before deploying anything, capture:

- Actual kernel and architecture.
- Current deployed Nuxel version.
- Systemd boot timing and critical chain.
- Failed services and overall system state.
- CPU and RAM utilization.
- Thermal state.
- Active display and framebuffer ownership.
- Lock state without credential information.
- SIM, CP, LTE registration, PDP, IMS and CLAT health.
- Wi-Fi, routing, DNS and SSH reachability.
- Audio service and routing health.
- Available disk space.

Keep evidence locally in a private directory with restrictive permissions.

Do not restart any services to obtain the baseline.

## STAGE 03 — Surgical deployment

The PERF13 utility is a standalone Python 3 script and requires no compilation of Nuxel production components.

Deploy only:

`tools/diagnostics/nuxel-perf-sample.py`

Use a dedicated temporary directory on the phone first.

Verify the SHA-256 hash of the staged script against the local repository copy.

Run Python compilation and a short smoke test.

If the intended permanent location does not already exist, install the verified script as:

`/usr/local/bin/nuxel-perf-sample`

Use permissions 0755 and root ownership.

If the destination already exists, back it up and verify its ownership and provenance before replacing it. Do not overwrite an unrelated tool.

Do not run systemctl daemon-reload.

Do not restart the GUI, radio, networking or any service.

Do not reboot merely to install the diagnostic utility.

## STAGE 04 — Diagnostic smoke tests

Run:

```bash
umask 077

nuxel-perf-sample \
  --interval 2 \
  --samples 5 \
  --top 15
```

Then:

```bash
nuxel-perf-sample \
  --interval 5 \
  --samples 12 \
  --top 30 \
  --systemd \
  --thermal
```

Save output as private JSON evidence.

Verify:

- Output is valid JSON.
- CPU counters are accurate and plausible.
- Process CPU is normalized to one logical core.
- Process identities use PID and start ticks.
- Missing metrics are null, not fabricated zeros.
- RSS and memory growth metrics are plausible.
- Wi-Fi and cellular interface counters are present where available.
- Disk counters are collected correctly.
- Optional systemd and thermal probes succeed or explicitly report unavailability.
- Collector exits cleanly.
- No background diagnostic process remains.

Measure the collector's own CPU, RSS and sampling overhead.

If diagnostic sampling affects normal phone operation, stop the collector and investigate before continuing.

## STAGE 05 — Full performance profiling

Execute three to five matched runs for each relevant scenario:

1. Locked, screen-on idle.
2. Unlocked Home idle.
3. Screen-off behavior.
4. App drawer opening and closing.
5. Physical continuous touch scrolling.
6. Home/back/recents interactions.
7. App launching and closing.
8. Native GTK application usage.
9. PWA usage.
10. LTE data transfer.
11. Wi-Fi data transfer.
12. Repeated application lifecycle and memory-growth investigation.

Use consistent screen brightness, FPS limits, charger status, thermal conditions and workload.

For longer memory investigations, collect separate bounded samples over an extended period. Do not introduce permanent monitoring.

Identify the CPU and RSS contributions of relevant processes, including WebKit, phoc, framebuffer bridge, PWA host, radio services, audio services and other observed high-consumption processes.

Do not assume RSS growth alone proves a memory leak.

Do not claim touch-to-glass latency, GPU load or audio jitter improvements without actual appropriate measurements.

For deeper boot analysis, reuse:

`tools/diagnostics/nuxel-systemd-graph.py`

Distinguish service activation duration from actual boot critical-path contribution.

## STAGE 06 — Full functionality regression validation

Verify that no new failed units, crashes, unexpected service restarts or connectivity failures occur.

Verify:

- SIM and Shannon CP health.
- LTE registration and internet connectivity.
- IPv4, IPv6 and CLAT wherever supported by the baseline.
- Wi-Fi internet connectivity.
- DNS and routing.
- SSH and ZeroTier.
- Hotspot and Bluetooth.
- Phone, Messages and Contacts.
- SMS transmission and reception with owner approval.
- Non-emergency calls and two-way audio with owner approval.
- Speaker, microphone, USB-C and 3.5 mm audio.
- Home, drawer, recents and navigation.
- Quick Settings and notification functionality.
- Native, PWA and Flatpak app launching.
- Lockscreen and authoritative locked-state propagation.
- Correct pattern acceptance and incorrect pattern rejection.
- PIN fallback.
- Screen-off and wake behavior.
- Locked application access denial.

Never retrieve or record actual credentials.

Physical authentication and telephony tests must be marked NOT_TESTED if owner participation is unavailable.

Do not fabricate PASS results.

A reboot is optional for PERF13 because no boot component has changed. Only perform a controlled reboot when authorized, after confirming recovery availability and normal functionality.

## STAGE 07 — Root-cause analysis

Produce a prioritized list of actual performance bottlenecks discovered by PERF13.

For every bottleneck include:

- Process or component.
- Measured CPU or memory consumption.
- Workload under which it occurs.
- Frequency and duration.
- Evidence.
- Suspected root cause.
- Proposed surgical fix.
- Estimated performance improvement.
- Regression risk.
- Whether offline development is possible.
- Whether physical hardware verification is required.

Do not implement unrelated fixes during PERF13. Document them as separate performance missions.

## STAGE 08 — Rollback

If a regression is introduced:

1. Stop the diagnostic process.
2. Remove only the newly installed diagnostic utility, or restore its exact previous version.
3. Verify original hashes and permissions.
4. Repeat connectivity, GUI, lockscreen and systemd health checks.

Do not restore unrelated system files or flash the phone.

## STAGE 09 — Final evidence and report

Create:

`docs/performance/13-performance-diagnostic-tooling/FINAL_REPORT.md`

Include:

- Baseline and candidate commit.
- Deployed script SHA-256.
- All test results and exit codes.
- Before/during/after CPU and RAM measurements.
- Collector overhead.
- Systemd health.
- Networking health.
- GUI and lockscreen health.
- Physical owner acceptance results.
- Observed bottlenecks.
- Remaining issues.
- Rollback instructions.
- WoNQ confidence scores.
- Final verdict: PASS, PARTIAL, BLOCKED or FAIL.

Keep raw potentially sensitive evidence private. Only commit sanitized evidence and the final report.

Commit and push the verified documentation to the PERF13 feature branch, updating PR #86.

Do not merge the PR automatically.

The mission is successful when diagnostics are functional, repeatable and trustworthy, without changing or degrading existing Nuxel runtime functionality.