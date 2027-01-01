# NUXEL PERF14 — Documentation, Regression Testing and Physical Acceptance Mission

## Mission

Execute the complete PERF14 validation and deployment mission for Nuxel.

Repository: https://github.com/illdynamics/nuxel

Feature branch: `cs/perf14-docs-regression-tests`

Pull request: https://github.com/illdynamics/nuxel/pull/89

Expected candidate commit:
`721e4e07d757c9d45c123dbe6ee9ec293019bbaa`

Original baseline commit:
`5f120dd7faf204a3fa009c42d13b71556fa8dd46`

Device: Samsung Galaxy S10+ beyond2lte, native Linux Nuxel.

SSH connection:

```bash
ssh -i ~wicked/.ssh/wicked_wqn_id_rsa root@10.11.12.99
```

The device has a complete build toolchain available. Existing deployment scripts are located in `./scripts`.

The device intentionally spoofs its operating system identity as Windows. Ignore that branding and identify the actual board, kernel and runtime environment. Do not modify the spoofing configuration.

## Absolute requirements

- Do not break mobile networking, LTE, IMS, SMS or telephony.
- Preserve Wi-Fi, Bluetooth, hotspot, DNS, routes and firewall behavior.
- Preserve the authoritative lock-state implementation.
- Preserve pattern unlock with PIN fallback and all other supported unlock methods.
- Preserve every required systemd service and its ordering.
- Preserve the GUI, navigation, app drawer and application launch behavior.
- Preserve ABOX, microphone, speaker, jack and USB-C audio.
- Do not modify boot partitions, kernel, DTB, DTBO, modem firmware or Android-free userspace architecture.
- Do not add a background diagnostic daemon, polling loop, timer or boot dependency.
- Do not introduce overlays or workarounds that conceal failures.
- Do not reset credentials, bypass authentication or manufacture successful evidence.
- Returning to TWRP is a failure, never a successful boot.
- Never expose private keys, credentials, pattern paths, SIM secrets or bearer tokens in reports.

## STAGE 00 — Source checkout and integrity

Fetch the remote repository.

```bash
git fetch origin
git switch cs/perf14-docs-regression-tests
git status
git rev-parse HEAD
git diff --stat \
  5f120dd7faf204a3fa009c42d13b71556fa8dd46...HEAD
```

Verify the candidate commit and inspect every changed file.

The expected changes are exclusively:

- `tests/perf14/run.py`
- `tests/perf14/test_runner.py`
- `docs/performance/14-docs-regression-tests/README.md`
- `docs/performance/14-docs-regression-tests/DEVICE-ACCEPTANCE.md`

If additional runtime changes exist, stop and investigate before deployment.

Read all four files completely.

## STAGE 01 — Offline regression suite

Use a disposable, unprivileged host checkout without device access or production credentials.

Ensure Python 3, pytest, Node.js, jsdom, Git and a C11 compiler are available in the isolated host environment.

Do not install these dependencies into the live phone.

Execute:

```bash
python3 -B tests/perf14/test_runner.py
python3 tests/perf14/run.py \
  --report /tmp/perf14-candidate.json
```

Execute the same runner against a separate clean checkout of the pinned baseline using the `--root` argument.

Compare every test result.

If any test fails:

1. Reproduce the exact failing command in isolation.
2. Determine its root cause.
3. Establish whether the baseline also fails.
4. Distinguish genuine regressions from obsolete test expectations.
5. Correct test infrastructure defects surgically.
6. Never delete or weaken a regression assertion simply to obtain PASS.
7. Rerun the affected tests and the complete suite.

Compile native C tests from actual source, never trust old tracked binaries.

## STAGE 02 — Physical device baseline

Connect through SSH using the provided private key. Preserve normal SSH host verification.

Collect read-only device identity and health evidence.

```bash
uname -a
systemctl --failed --no-pager
systemctl list-jobs
systemd-analyze time
systemd-analyze blame
systemd-analyze critical-chain
free -m
uptime
```

Inspect the effective installed service inventory, relevant drop-ins and actual production artifact hashes.

Use the existing native radio status tools to establish CP ONLINE, genuine SIM readiness, PS registration, active PDP and IMS registration.

Do not assume ModemManager alone represents the native radio architecture.

Record whether Wi-Fi, LTE, hotspot, audio and GUI are healthy. Preserve the existing owner-selected state.

Record baseline boot identity, temperature, memory consumption, CPU consumption and existing failures.

Keep evidence locally in a protected directory and redact sensitive fields before publishing.

## STAGE 03 — Non-invasive deployment

PERF14 is exclusively a documentation and test infrastructure mission.

There are no new production binaries to build or deploy.

Inspect existing deployment scripts under `./scripts`, but DO NOT run the broad live installer, regenerate a boot image, reinstall packages or restart production services for this branch.

If staging files on the device is desired, place the four PERF14 files under a dedicated non-runtime QA directory, such as:

`/var/tmp/nuxel-perf14/`

Verify their SHA-256 hashes after transfer.

Do not install them into active application directories or enable them as services.

Do not execute the offline fixture runner as root on the live phone.

## STAGE 04 — Security and unlock acceptance

With owner participation, validate:

- Cold-boot lockscreen, if a reboot is separately authorized.
- Correct pattern unlock.
- Incorrect pattern rejection.
- Correct fallback PIN unlock.
- Incorrect fallback PIN rejection.
- Cancel fallback and return to pattern.
- Screen-off and screen-on behavior.
- No unintended relock after a warm GUI reload.
- No PIN-to-pattern startup flickering.
- Locked native application launch denial.
- Other existing supported unlock methods.

The owner must enter credentials personally. Do not inspect or record them.

If the owner cannot perform a check, mark it NOT_TESTED.

## STAGE 05 — Mobile networking acceptance

Verify independently:

- CP remains ONLINE.
- SIM readiness.
- Network registration.
- LTE bearer and IP configuration.
- Cellular DNS and HTTPS.
- Wi-Fi association, DHCP, DNS and HTTPS.
- IMS registration.
- Outgoing and incoming SMS.
- Outgoing and incoming voice calls.
- Two-way telephony audio.
- Hotspot client DHCP and NAT.
- Radio preference persistence.
- Correct status-bar and Quick Settings indicators.

Use owner-authorized state-changing tests only when independent management access is available.

Never disable the sole active SSH transport to test networking.

Restore the initial radio configuration after testing. No emergency calls.

Do not mark SMS or voice as passed merely because IMS is registered.

## STAGE 06 — GUI and hardware acceptance

Validate existing working functionality:

- Homescreen and app drawer.
- Status bar and navigation dock.
- App icons and application launching.
- Native GTK, Flatpak and PWA applications.
- Touch, scrolling, swiping, dragging and long press.
- Quick Settings and edge panel.
- Notifications.
- Display suspend and wake.
- Audio playback and microphone.
- Speaker, Bluetooth, USB-C and 3.5 mm audio.
- Previously working sensors and other hardware components.

Do not initiate unrelated hardware bring-up or modify unsupported components.

## STAGE 07 — Performance validation

PERF14 is expected to deliver zero direct performance change and zero persistent runtime overhead.

Compare the following under matched conditions:

- Boot duration.
- Time to usable GUI.
- Time to CP ONLINE.
- Time to usable LTE.
- IMS registration time.
- Idle CPU consumption.
- Touch and Home interaction CPU consumption.
- Frame timing and responsiveness.
- RSS/PSS memory consumption.
- Thermal behavior.
- Memory growth over a 30–60 minute controlled soak.
- Failed services and unexpected process restarts.

Use five comparable interaction runs where practical.

For boot testing, perform at least three comparable boots only if separately authorized and recovery is available.

Do not reboot unnecessarily for a documentation-only deployment.

Keep systemd startup duration separate from actual GUI and network readiness.

Any unexplained performance deterioration exceeding 10% should trigger investigation. Any functional regression is a hard stop, regardless of performance measurements.

## STAGE 08 — Integrated performance campaign gate

Determine which PERF01–PERF13 missions have actually been merged and deployed.

Do not assume independent feature branches are already integrated.

Once PERF09–PERF13 are merged, inventory their additional regression tests and extend the explicit PERF14 test manifest where needed.

Ensure earlier implementation-specific tests remain behaviorally correct when later optimizations intentionally change implementation details.

Repeat the complete offline and physical acceptance suites against the actual integrated release candidate.

## STAGE 09 — Final evidence and reporting

Create:

`docs/performance/14-docs-regression-tests/FINAL_REPORT.md`

Include:

- Baseline and candidate commit.
- Installed artifact identities.
- Every test executed.
- Every PASS, FAIL, BLOCKED, N/A and NOT_TESTED result.
- Complete baseline-versus-candidate performance table.
- Mobile networking acceptance.
- Authentication acceptance.
- Audio and telephony acceptance.
- systemd health.
- GUI and hardware acceptance.
- Any test infrastructure fixes.
- Remaining blockers.
- Rollback instructions.
- Final release-readiness verdict.

Do not claim FULLY_COMPLETE while mandatory physical checks remain outstanding.

## STAGE 10 — Git delivery

Commit only scoped PERF14 changes and sanitized evidence.

Push updates to:

`cs/perf14-docs-regression-tests`

Update the existing PR #89.

Do not merge the PR into main, create a release, increment the version or force-push any branch.

Final goal: a reusable, trustworthy regression-testing framework that protects every existing Nuxel performance gain without adding any runtime overhead or risking the functioning phone.