# PERF14 — performance documentation and regression acceptance

Base: 5f120dd7faf204a3fa009c42d13b71556fa8dd46 (main, PERF08 final evidence merged).
Scope: documentation and host-only tests; no runtime files, build wiring, releases,
systemd enablement, timers, daemons, firmware, kernel, radio or lock policy changes.
No expected direct speedup or persistent overhead. This is not a full hardware test.

## Inventory and evidence boundaries

| Area | Existing source/fixture evidence | Limits / physical check |
|---|---|---|
| PERF01 chrome | docs/performance/01-shell-chrome | Verify real GUI, no double chrome, navigation, app launch |
| PERF02 lock authority | tests/perf02; provider and native RPC | Owner credentials, cold boot, warm reload, locked app denial |
| PERF03 startup mode | tests/perf03; v086 lifecycle | No guessed PIN, fallback cancel/re-entry, screen off/on |
| PERF04 dependencies | tests/perf04; docs/performance/04-systemd-dep-graph/FINAL_REPORT.md | Effective installed units, cycles and job deletions; source graph is not systemd |
| PERF05 radio readiness | tools/s10plus/s5000ap-05/tests/test_status_boot_poll.c | Real CP/SIM/PS/PDP/IMS, LTE traffic; not merely a running service |
| PERF06 parallel boot | tests/perf06 | Audio dependencies and radio ordering; ABOX pin was historically a ~54 s bottleneck, not a current measurement |
| PERF07 retired services | tests/perf07 | Verify legacy and rescue fallback semantics; expected inactive is not failed |
| PERF08 touch | tests/perf08 and drawer/edge fixtures | Real continuous touch/scroll, not FIFO drawer toggle |
| PERF09–13 | Not on the pinned main snapshot as separate completed missions | Re-inventory on integrated main; extend tests and rerun before claiming coverage |
| Wi-Fi, LTE, hotspot | provider, Wi-Fi, hotspot and QS fixtures | Real isolated uplinks, DHCP/NAT, routes and DNS |
| Telephony and peripherals | separate radio/audio/hardware suites elsewhere in repository | Physical SMS, voice, mic, speaker, jack, USB-C, BT, supported peripherals |

PERF04 previously reported console-ownership failures in the older service graph
validator. Re-run and compare on base and candidate; do not suppress them or
assume they persist. PERF08 final report explicitly leaves physical credentials,
SMS, voice and continuous-touch measurements outstanding. Historical evidence is
not proof of the current installed state. Current main is not equivalent to a
combination of unmerged performance branches.

## Reproducible offline gate

Run only on an unprivileged disposable host checkout/container with no device
access, no network and no production credentials. Review fixtures before running
on later revisions. Dependencies: Python 3 (with pytest), Node.js (node:test and
jsdom installed in the isolated environment), Git, and a C11 compiler available as
cc. Do not install dependencies on the phone or modify the checkout. If using a
separate JS dependency directory, expose it with NODE_PATH. Never use Python -O.
Use the same tool versions for both revisions; record them in the evidence.

    python3 tests/perf14/test_runner.py
    python3 tests/perf14/run.py --report /tmp/perf14-candidate.json

To compare the original main snapshot, create a second clean worktree, then use
the same candidate runner with --root /absolute/path/to/base-worktree and a new
--report file outside both worktrees. Run the same command on the final integrated
main after other performance branches merge. No automatic discovery: the 21 jobs
are explicitly selected from existing fixture tests; do not run hardware probes,
installers or live tests indiscriminately. Missing tools, failing jobs, compile
failure, timeout and missing fixtures cannot turn green. Exit 0 means only the
selected fixtures passed and checkout stayed clean. The runner records source
commit, elapsed time, exit codes, and NOT_TESTED for device acceptance; it does
not save fixture stdout/stderr. For failures reproduce the exact job from run.py
in the isolated checkout and retain locally redacted output. The radio C fixture
is compiled fresh in a temporary directory, not from tracked binaries. Existing
tests can contain sensitive-looking fixture strings; never publish raw logs.

Known limitation: these are host fixtures, not a full native build, compositor,
carrier test or systemd transaction. Some older assertions pin implementation
details/cache epochs; if a later intentional change invalidates them, update the
assertion to preserve the behavioral invariant and review a negative mutation.
Do not delete or bypass a test just to get green. A failing base is a documented
pre-existing blocker, never a candidate PASS. No CI workflow is changed; invoke
the suite manually until reviewed for CI integration.

## Device acceptance and measurement

Use DEVICE-ACCEPTANCE.md as the checklist. Compare the *installed* source/binary
hashes, effective unit/drop-in states and device identity; ignore spoofed OS
branding, identify by board/kernel. Preserve recovery/rollback and independent
management access. Never copy credential stores, SIM secrets, bearer tokens,
phone numbers or private keys into reports. Store raw evidence locally with
restricted permissions; redact identifiers before sharing.

For PERF14 alone no production install/restart/rebuild or reboot is needed to
deploy documentation and tests. Stage them outside the runtime tree, run host
fixtures off-device, and collect read-only evidence on the phone. For later
combined runtime changes use the existing scoped deploy tooling under scripts/
after reviewing the exact payload and backup plan; the broad live installer can
restart services and is not appropriate for this docs/test-only branch.

Measure baseline and candidate under matched brightness, refresh cap, radio
state, temperature, power and workload. Use at least 3 comparable boots if
owner-approved; keep cold/warm separate and log each boot ID. Use 5 repeat
interaction runs (touch/scroll/drag, drawer, Home and app launch) and report
median/p95 only with adequate sample counts; for small samples show raw values
and median. Record monotonic boot and service readiness milestones separately,
CPU tick deltas normalized to one core, frame timings if available, RSS/PSS
after a settled idle and a 30–60 minute repeatable soak, temperatures and
measurement overhead. Do not use systemd blame as elapsed boot savings.
Use the same instrumentation both sides; do not run profiling continuously.
Record exact source and installed hashes, test versions and deviations.

Proposed review triggers (not measured results): median boot/GUI/CPU regression
greater than 10% or a new sustained memory-growth trend warrants investigation;
any new failed required unit, auth error, network/audio break, crash or recovery
boot is a hard stop regardless of timing. Owner-gated checks remain NOT_TESTED
until actually performed. A baseline failure is not an excuse for a new one.
No emergency calls, no modem resets, no credential changes just to pass a gate.

## Rollback and merge policy

For a docs-only delta remove the staged QA files if needed; no production
rollback is expected. For integrated runtime changes stop immediately at first
critical failure, restore exact known-good scoped files (hashes, modes, owners,
drop-ins), verify recovery and repeat acceptance. Never force-push main, disable
security, mask failed services or clear evidence to make results look green.
Do not reboot into TWRP as a success case. Merge only after reviewing the diff
and offline results; do not claim physical release acceptance while required
owner gates are outstanding. PERF14 does not authorize or certify other branches.
