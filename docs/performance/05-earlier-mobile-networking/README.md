# PERF-05 — Earlier mobile networking readiness

Base: `0428a1d25f71044ad8ff154abb1a94f4f7da9880` (main, PERF-04 merged, v0.9.14-beta).

## Findings and scope

- The previous PERF-04 live report measures 74.877 s baseline, 74.303/74.756 s candidate; the ~53.8 s ABOX keepawake job is the main overall boot critical-path cost. Not part of PERF-05.
- The tracked radiod unit orders after D-Bus, udev, NetworkManager and Wayland. Its comments document a real cold-boot session-bus race. The daemon also initializes a Pulse audio lease and the SMS/IMS/voice session vtable; SMS notifications are session-bus dependent. The radio bridge and incoming-call watcher also depend on Wayland/radiod. Do not remove these edges blindly. Type=simple only guarantees process launch, not a ready socket.
- The modem boot dependency is supplied by the separate production installer referred to in the unit comment; the effective installed CP startup unit and production drop-ins have not been independently reconciled against the handset. The tracked native-data installer requires resolved and preserves its tested attach tuple. The cellular compatibility service is ordered after firewall and xtables lock; NetworkManager Wi-Fi uses its udev seed on the legacy kernel. All these boundaries remain untouched.
- A concrete source-level delay: the existing serialized read-only status sweep sends 11 queries 1 s apart, then waits 60 s before the next SIM status query. If the first SIM response is not ready and no unsolicited readiness indication arrives, the next successful sweep may begin around t=70 s rather than promptly. The existing data FSM is gated on truthful SIM readiness and may time out before that. This is a conditional delay, not a measured live bottleneck.
- The existing 20 ms main/media cadence, CP/PS readiness checks, protocol phases, mandatory attach dwell, response deadlines, retries, APN, persisted radio preferences, registration, audio/IMS and D-Bus contracts are unchanged.

## Implementation

During the first 60 s of a radiod process started with write permission and an already-authorized mobile-data session armed, shorten at most three completed status-sweep wrap delays from 60 s to 5 s while the SIM has not yet been genuinely ready. Preserve the existing query order, successful-write requirement, 1 s intra-sweep delay, 5 s failed-write retry, outer TX/CP/FMT/idle-or-unready/mobile-stop gates. Permanently disarm the fast budget after actual SIM-ready feedback, mobile data disabled or expiry; never reset it on CP flap, D-Bus refresh or user toggle. No new modem command or service, no forced radio activation, no additional thread, no systemd changes. The single diagnostic event records a scheduled fast recheck, not registration. A scheduled 5 s wait can finish just outside the decision window, and a fresh daemon process gets its own bounded window.

Idealized successful-write sweep start times are 0, 15, 30 and 45 s, versus 0 and 70 s in base, assuming SIM still unready. The first shortened wrap removes 55 s of scheduled idle time; it does not promise 55 s less actual LTE readiness. If SIM is already ready, or the CP/carrier dominates, no benefit is expected. No direct improvement to the 74 s systemd critical path is claimed.

## Offline evidence

The standalone C policy test was compiled and executed locally with cc -std=c11 -Wall -Wextra -Werror -pedantic, and again with -fsanitize=undefined; both passed. The test exercises 44 sequential query-delay assertions, three shortened wrap timing checks, budget exhaustion, disabled startup, readiness and disable latches, deadline boundary and normal spacing. It does not exercise a modem, the full daemon or physical boot. The full native build and device checks are required before merge.

Run from repository root:

```sh
d=tools/s10plus/s5000ap-05
cc -std=c11 -Wall -Wextra -Werror -pedantic -I"$d/src" "$d/tests/test_status_boot_poll.c" -o /tmp/nuxel-perf05-status-test
/tmp/nuxel-perf05-status-test
```

Build the production daemon in a clean staging checkout using the established build-radiod.sh command and verify actual compiler exit, binary, architecture and features. That script prints the compiler return code but does not reliably propagate it; do not treat shell rc alone as success. Do not run broad install.sh / install-native-data.sh or deploy unrelated artifacts. Existing production drop-ins must be preserved. Only the daemon binary is a deployment candidate; compare the installed known-good source/binary manifest first and ensure the build is equivalent except for the scoped patch.

## Physical acceptance

Record comparable baseline and candidate boot IDs and monotonic milestones: CP ONLINE, radiod startup, first genuine SIM-ready, PS registration, active PDP plus configured link, independently working LTE DNS/HTTPS, IMS registered, session-bus/bridge readiness, lockscreen and multi-user.target. Capture the startup_sim_recheck_scheduled count and timestamps; no fast events after ready/disable or budget exhaustion in the same process. Exercise SIM absent/locked only if owner-approved and safe; never enter credentials programmatically or change SIM security. Preserve Wi-Fi, LTE, SMS, calls and audio, radio-off persistence, hotspot, DNS/routes/firewall and all existing unlock methods. Test normal boot, service health and recovery, no TWRP acceptance. Use a protected exact binary backup, atomic install and rollback. No firmware, modem reset, network policy or later performance missions. Do not mark ready until actual handset acceptance and report any untested gates.
