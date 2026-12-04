# PERF14 — physical acceptance worksheet

Copy to a private per-run evidence directory. Default every row to NOT_TESTED.
Use PASS only for observed behavior; FAIL for regression, BLOCKED for inability,
and N/A only for a documented unsupported feature. N/A is never appropriate for
working pattern/PIN, LTE, Wi-Fi, SMS, calls or normal boot. Record baseline and
candidate separately. Owner enters credentials and confirms audio; never log
credentials, patterns, secret tokens, phone numbers, or private network IDs.

Run metadata: UTC time, Git commit, installed manifest hash, board/kernel,
boot ID (redact before publishing), tool versions, temperature, brightness,
power and network conditions, rollback location, operator confirmation.

| Gate | Required observation | Baseline | Candidate | Evidence / reason |
|---|---|---|---|---|
| Boot | Normal boot to usable lockscreen; no TWRP | NOT_TESTED | NOT_TESTED | |
| Systemd | Required units active or expected successful oneshots; no new failed jobs/cycles | NOT_TESTED | NOT_TESTED | |
| Lock authority | Boot/wake locked; native launch denied while locked; no stale relock | NOT_TESTED | NOT_TESTED | |
| Pattern | Owner correct pattern unlocks, incorrect rejected | NOT_TESTED | NOT_TESTED | |
| PIN fallback | Owner correct fallback unlocks, incorrect rejected; cancel returns to pattern | NOT_TESTED | NOT_TESTED | |
| Other unlock | Existing swipe, PIN-only, biometric if supported; no credential change just to test | NOT_TESTED | NOT_TESTED | |
| GUI | Home, nav, status, drawer, QS, edge, notifications, GTK/PWA/Flatpak launch | NOT_TESTED | NOT_TESTED | |
| Touch | Physical swipe/scroll/drag/long-press, no accidental actions | NOT_TESTED | NOT_TESTED | |
| CP/SIM/PS | Real ONLINE, SIM ready, PS registered; no forced reset | NOT_TESTED | NOT_TESTED | |
| LTE | Active PDP, correct link, route, DNS and HTTPS over cellular only | NOT_TESTED | NOT_TESTED | |
| Wi-Fi | Association, DHCP, DNS and HTTPS over Wi-Fi only | NOT_TESTED | NOT_TESTED | |
| Radio policy | Owner-approved toggle and persistence, restore starting state | NOT_TESTED | NOT_TESTED | |
| IMS/SMS | Registration, owner-approved SMS send/receive | NOT_TESTED | NOT_TESTED | |
| Calls | Incoming/outgoing, two-way mic/audio, hang-up; no emergency numbers | NOT_TESTED | NOT_TESTED | |
| Hotspot | Client DHCP, DNS, uplink NAT, restore original state | NOT_TESTED | NOT_TESTED | |
| Audio | Playback, mic, speaker, 3.5 mm, USB-C and BT when supported | NOT_TESTED | NOT_TESTED | |
| Other hardware | Previously working display, sensors, camera, NFC, fingerprint, GNSS, USB | NOT_TESTED | NOT_TESTED | |
| Performance | Comparable boot, CPU, frame/latency, RAM, thermal and soak evidence | NOT_TESTED | NOT_TESTED | |
| Recovery | Verified known-good rollback artifacts and access; no destructive test required | NOT_TESTED | NOT_TESTED | |

Read-only first: systemctl --failed --no-pager, systemctl list-jobs,
systemd-analyze time/blame/critical-chain, systemctl show and cat for required
units, and sanitized journal excerpts. Inspect device-specific effective unit
inventory instead of assuming every source unit should be enabled. For networking
use established read-only native radio status and network manager/link/route
tools. No broad deployment, package installation, service restart or reboot for
PERF14 itself. Active tests that change network or lock state are owner-controlled
and require a safe management connection; never disconnect the only SSH path.
Record explicit consent and restore starting state. For a combined release,
record required owner results separately, and do not equate SSH access with
successful physical boot or a service being active with feature readiness.

Performance record: baseline/candidate per-run measurements, units, sample counts,
conditions, median, spread, observed deltas, and any instrumentation limitations.
For lower-is-better metrics use 100*(baseline-candidate)/baseline only for
positive baseline values; no percentage for zero/missing baseline. Distinguish
systemd boot, usable GUI, LTE and IMS time. Do not combine independent gains
by addition. Verdict: NOT_TESTED until all required evidence reviewed.
