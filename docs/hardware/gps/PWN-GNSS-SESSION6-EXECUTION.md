# GNSS session 6 — coordinated first-light execution, not another stale replay

GNSS baseline 51378b6e; sensor branch e4549529. Uploaded run (3) is the old
Session 4 transcript ending afbf5087, not a run of 51378b6e. It reports 99
Python tests, 40 JS checks, native offline checks and no S1/S2. Engineering
estimate remains 75%, zero verified satellite fixes.

Sensor R3 now reports persistent deployment of three ARM64 tools in
/usr/libexec/nuxel, glibc linkage verified, no actual S1. It also directly
audited mcu_reset_show: reading it calls reset_mcu(). Earlier GNSS session
read this node; do not treat those flags as an untouched baseline. Current
reset flags do not prove an electrical fault or prove the hub is functional.
Do not read mcu_reset or bcm_minidump; inspect actual read handlers and use
the passive snapshot. Do not copy raw device IDs, owner PINs, keys or prompts
into public evidence. Sensor evidence includes device identifiers; sanitize.

## Source defects found in both branches

- The original --rom-probe invokes both 32-byte and 36-byte autobaud variants
  on silence, while GNSS S1 request authorizes one GetVersion. The shared
  tool now defaults to exactly one 32-byte exchange; --autobaud=36 explicitly
  selects only that variant for a separately reviewed trial. Rebuild and
  hash-check the modified tool; the sensor-deployed binary is the OLD version.
  Fixture tests assert exactly one RPC and all three response words. Exit 10
  retains its legacy name but proves a valid exchange, not independent ROM
  versus running app identity. The S2 approval must independently review
  the full response, matched reference state and current hardware, not just
  exit 10 or the application ASIC ID.
- The sensor watchdog installs EXIT cleanup before the initial rail check:
  refusal on a pre-existing ON rail still powers it down. Its fixture W6b
  only checks rc, not rail preservation. Signal forwarding can also interrupt
  wait before the child actually exits and stop the deadline watcher too
  early. Rail writes swallow errors. Do not run that version. This branch
  prepares a separate Python candidate using explicit rail/deadline, read-only
  precondition, isolated process group kill/reap and verified OFF readback.
  It is not a guarantee against wrapper SIGKILL or kernel stalls; require
  separately supervised on-device recovery, coordination with #128 and
  approval. Do not enable either watchdog by default. Run fixture tests and
  review before using on hardware.
- Exact S1 scope is one approved bounded version exchange, no RAM writes,
  no regulator cycling, no boot flash. If scope remains absent, continue
  independent MEIF disassembly/PVT investigation and safe provider work.
  Avoid invoking nuxel_bringup: source confirms automatic regulator fallback.

## Local qualification

    python3 tools/s10plus/ssp-runtime/test_verify_gnss_artifacts.py
    python3 tools/s10plus/ssp-runtime/verify_gnss_artifacts.py "$HOME/nuxel-gnss-artifacts-DTK9"
    python3 tools/s10plus/ssp-native/tests/test_trial_watchdog_candidate.py
    make -C tools/s10plus/ssp-native OUT=/tmp/nuxel-gnss6-native all check

Coordinate native tool revisions with sensor owner (same lower layer); do
not independently overwrite a shared binary while active. New code is source
only until local build/fixture tests and review. For S1, verify actual
transport ownership and safe recovery, and requalify fresh baseline. If a
bounded S1 returns silence, classify actual transport/kernel prerequisite
and stop unchanged retry. S2 separately approved after independent ROM
classification; no speculative firmware writes, cold cycle or boot flash.

After first light, follow SESSION5-EXECUTION for verified PVT/measurement
recovery, native solution (consider existing licensed engine if required),
real GeoClue/portal, GPS tile controlling acquisition rather than just intent,
independent persisted master/GNSS/internet choices, optional assistance or
Wi-Fi/IP/cell/constellation toggles only when supported and enforced. Test
real GNOME Maps and Nuxel Maps foreground, Weather, no-internet open sky,
physical motion, permission and source revocation, three reboot modes and
shared sensor health. No merge or release; keep draft until real proof.
