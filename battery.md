# BATTERYAGEDDON R1 — Native Linux Power Consumption Audit & Optimization

## OBJECTIVE

Inspect, quantify and optimize real-world battery consumption on the live Nuxel Samsung Galaxy S10+ (SM-G975F / beyond2lte).

Identify the largest sources of unnecessary power consumption, implement safe optimizations, deploy them live, and provide reproducible numerical BEFORE versus AFTER measurements.

ACTION ONLY. HYPERFOCUS. NO UNNECESSARY RESEARCH LOOPS. NO SPECULATIVE FIXES. NO FAKE PASS RESULTS.

## 01 — Isolation and safety

- Use a dedicated worktree and feature branch: `cs/daily-driver-battery-optimize`.
- Coordinate with other active missions.
- Do not overwrite another mission's changes.
- No flashing, rebooting, modem resets or disruptive service restarts while another mission owns the handset.
- Preserve all existing daily-driver functionality.
- Do not disable essential hardware or services merely to achieve lower consumption numbers.

## 02 — Establish numerical baseline

Inspect available kernel power instrumentation and fuel-gauge interfaces.

Measure and record:

- Battery current in mA.
- Battery voltage in mV.
- Estimated instantaneous and average power in mW.
- Battery temperature.
- State of charge.
- Screen-on idle consumption.
- Screen-off idle consumption.
- Suspend consumption, if safely measurable.
- CPU utilization and frequency residency.
- CPU idle-state residency.
- GPU utilization and frequency.
- Wakeups per second.
- Interrupt rates.
- Active wakeup sources.
- Background process activity.

Use available sysfs, procfs, debugfs, fuel-gauge and kernel instrumentation.

Verify current sign conventions and units. Do not assume that every exposed counter is accurate.

Take repeated measurements under controlled conditions. Record brightness, radio state, signal strength, temperature, charging state and workload.

Do not mistake charging current for battery discharge.

## 03 — Identify the biggest battery offenders

Investigate and rank:

1. CPU frequency scaling and unnecessary CPU activity.
2. Excessive wakeups, interrupts and polling loops.
3. Display brightness, refresh behavior and compositor redraws.
4. GPU clocks and unnecessary rendering.
5. Modem activity and radio power management.
6. Wi-Fi and Bluetooth background activity.
7. NFC interrupt storms or unnecessary polling.
8. Camera, ISP and sensor power states after application closure.
9. Audio codec, DSP and amplifier runtime power management.
10. GNSS, fingerprint and other peripheral activity.
11. Background systemd services, timers and application processes.
12. Failed suspend attempts and persistent wakeup sources.
13. Storage writes, logging and unnecessary filesystem activity.
14. Memory pressure, swapping and background AI processes.

Produce a ranked list of offenders supported by measurements.

Distinguish directly measured power consumption from inferred attribution. Do not fabricate per-component mW figures.

## 04 — Optimize verified offenders

Implement targeted, minimal and reversible fixes where evidence supports them.

Prioritize:

- Eliminating unnecessary polling and busy loops.
- Event-driven alternatives to periodic checks.
- Correct runtime power management.
- Proper hardware power-down after application closure.
- Safe CPU governor and idle-state configuration.
- Reducing unnecessary compositor redraws.
- Eliminating interrupt storms.
- Coalescing noncritical background timers.
- Preventing excessive logging and storage activity.
- Resolving verified suspend blockers.

Preserve responsiveness and performance.

Do NOT blindly apply generic Linux laptop power-saving settings, `powertop --auto-tune`, aggressive undervolting, CPU underclocking or unverified regulator changes.

## 05 — Mandatory regression protection

Preserve:

- Inbound and outbound telephony.
- Earpiece and microphone full-duplex audio.
- Incoming call notifications while screen is off.
- SMS and mobile data.
- Wi-Fi and Bluetooth.
- USB-C and headphone audio.
- All five camera sensors.
- Camera persistence.
- GPU acceleration and zero-copy functionality.
- Lockscreen, wake and suspend behavior.
- Charging and thermal protection.
- Existing boot-time improvements.

Do not interrupt active telephony qualification. Mark tests requiring physical user participation as pending and request them at the appropriate handover.

## 06 — Repeat baseline measurements

Repeat the exact baseline scenarios under equivalent conditions.

Use sufficiently long sampling windows and multiple runs to distinguish real improvements from noise.

Report:

| Metric | Before | After | Improvement |
|---|---:|---:|---:|
| Screen-on idle current | mA | mA | % |
| Screen-off idle current | mA | mA | % |
| Suspend current | mA | mA | % |
| Average idle power | mW | mW | % |
| CPU utilization | % | % | delta |
| Wakeups per second | count | count | % |
| Interrupts per second | count | count | % |
| Deep idle residency | % | % | delta |
| Estimated standby duration | hours | hours | % |

Clearly label unavailable, estimated and physically unverified measurements.

Calculate estimated battery endurance using actual reported usable battery capacity where available, not blindly assuming factory capacity.

Do not present extrapolated endurance as a completed battery rundown test.

## 07 — Persistence and delivery

- Make all validated optimizations persistent.
- Integrate changes into the appropriate Nuxel packages, configuration and deployment mechanisms.
- Provide rollback procedures.
- Deploy safe changes live when handset ownership permits.
- Run automated regression tests.
- Perform reboot-persistence qualification when authorized and coordinated.
- Document all changes, measurements and remaining limitations.
- Save raw measurement evidence.
- Git add, commit and push the feature branch.
- Prepare the PR for integration before final M18B persistence qualification.
- Do not independently version-bump or merge into main.

## 08 — FINAL REPORT

Return:

- BATTERYAGEDDON completion percentage.
- Top five battery offenders.
- Root causes identified.
- Fixes implemented.
- Numerical BEFORE versus AFTER results.
- Percentage reduction in idle consumption.
- Estimated additional battery endurance.
- Regression results.
- Live deployment status.
- Persistence status.
- Git commit and push status.
- Remaining physical acceptance gates.
- BAMS EARNED.

No fabricated numbers. No declaring 100% with unresolved mandatory acceptance gates.

BEGIN EXECUTION IMMEDIATELY.

BATTERYAGEDDON. MAXIMUM EFFICIENCY. ZERO FUNCTIONALITY SACRIFICED.
