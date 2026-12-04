# PERF13 — on-demand performance diagnostics

Base reviewed: 5f120dd7faf204a3fa009c42d13b71556fa8dd46 (main, PERF08 evidence follow-up). No detailed PERF13 specification was supplied; the scope is deliberately measurement-only.

## Audit and decision

- services/nuxel-metrics already provides a loopback socket-activated Home monitor, with no periodic samples in the daemon and a 30-second idle exit. Do not duplicate its HTTP endpoint or change its UI polling.
- tools/diagnostics/nuxel-systemd-graph.py already collects boot/shutdown evidence and ready-marker timing. Continue using it for deep boot analysis; blame is not critical-path contribution.
- tools/perf/a50-benchmark.sh is a historical USB-console benchmark, with fixed PID probes. The new sampler discovers current process identities (PID + start ticks); it does not replace the specialized display test.
- services/nuxel-performance is an existing tuning oneshot. Do not change the I/O scheduler, writeback, swappiness, governor, FPS, thermal policy or unit graph in PERF13.
- PERF08 final report records discrete drawer-toggle measurements, not continuous touch-scroll CPU proof. Repeat matched owner-driven physical gestures and avoid claiming latency improvements from CPU samples alone.
- PERF07 and PERF04 reports document historical systemd issues and pre-existing verifier failures. Preserve these as baseline evidence, not as permission to modify services.

## Usage

Run directly on the phone or from an existing checkout, using Python 3 (standard library only). No installation, reboot, root privilege, service, timer, socket, network listener, tracing, configuration change or release packaging is required. Root can increase process visibility but is not required. Run only on an authorized device.

    umask 077
    python3 tools/diagnostics/nuxel-perf-sample.py --interval 2 --samples 5 > idle.json
    python3 tools/diagnostics/nuxel-perf-sample.py --interval 5 --samples 12 --systemd --thermal > workload.json

The tool writes JSON only to stdout; the shell redirection is the caller's choice. Keep reports private (process names, interface names, boot identity and unit names are included). No command lines, environment, journal content, credentials, phone numbers, IP addresses, SMS data or packet payloads are intentionally collected. Do not upload raw reports to a public issue or repository.

The requested sleep budget is capped at 300 seconds, at most 60 intervals, 4096 PID entries per scan and 100 rows per ranking; actual elapsed time includes scans and optional command time. systemd commands are read-only and have individual five-second subprocess timeouts. Kernel reads are not hard real-time deadlines. Thermal sysfs and systemd probes are opt-in and performed outside the sampling intervals. Stop with Ctrl-C if the device is under stress; no persistent state is created.

## Interpretation

- Aggregate busy CPU excludes idle and iowait and avoids double-counting guest ticks. Per-process CPU is normalized to one logical core and may exceed 100% for multithreaded processes. Collector PID is reported so its own CPU can be identified. Sampling itself consumes some CPU.
- Memory is in KiB. RSS is not PSS, includes shared pages, and is not evidence of a leak alone. Track stable process identities over time; process restarts invalidate a continuous trend. Rankings are limited, so absence is not zero. Missing values are null; process visibility, churn and truncation are explicit.
- Network deltas are bytes, packets, errors or drops as named (not throughput or connectivity proof); only interfaces present in both snapshots are compared. Disk counters use the kernel's 512-byte sectors and milliseconds of I/O; do not sum partitions with whole disks. Counter decreases become null. Interface/block device replacement with the same name is not independently detected.
- No frame timing, touch-to-glass latency, GPU load or audio jitter measurement is fabricated. Use the existing metrics and display tools where appropriate. Avoid vendor-specific debugfs and hardware tracing in the default sampler.
- Midpoint timestamps and actual elapsed times account for scan duration approximately; collection is not atomic. Report scan cost and repeat with longer intervals if it is significant. New/disappeared counts mean observed process identities, not guaranteed fork/exit counts. Missing/partial observations must not be treated as pass.

## Acceptance and regression gate

Run python3 tests/perf13/test_perf_sample.py and python3 -m py_compile tools/diagnostics/nuxel-perf-sample.py. Run existing PERF02, PERF03, PERF04, PERF06, PERF07 and PERF08 checks as present, plus the service-graph verifier, comparing known baseline failures. No production path is changed. Tests are supplied; device validation and full existing suites are pending.

Collect 3–5 matched runs: locked screen-on, unlocked idle, physical Home/drawer scroll, native/PWA app open/close, LTE transfer, Wi-Fi transfer, and a longer repeated-workload memory series. Hold brightness, FPS cap, charger state, thermal state, radio state and workloads constant. Compare median and range, actual elapsed times, top stable PID CPU and RSS, network errors/drops, disk I/O, failed units and the collector's own cost. For boot timing use the existing systemd graph collector and comparable cold boots only when authorized; never disable a service to make the numbers look good.

Owner checks: correct/incorrect pattern, PIN fallback, screen off/wake, boot unlock, locked app denial, Home/back/recents/drawer, native/Flatpak/PWA, Wi-Fi, LTE/IPv4/IPv6/CLAT where baseline supports them, SIM/registration/IMS, SMS and non-emergency calls with explicit owner approval, audio routes, hotspot, Bluetooth, SSH/ZeroTier. No credentials in logs. TWRP return is failure. If sampling is disruptive, stop it. No reboot, flash, package installation or deployment of unrelated main changes is necessary. For an optional persistent diagnostic-only copy use a new dedicated path, verify bytes and remove only that copy on rollback.

Expected direct speedup: 0%; idle overhead: zero by design because no process or unit is started. Actual active overhead and diagnostic usefulness require device measurements. This is a measurement foundation, not a runtime optimization.
