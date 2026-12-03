# PERF-06 — Parallel boot optimization (source candidate)

Base: `93bf1c198513324fd45a40d80c66f032cf4c81dc` (v0.9.15-beta; PERF-05 merged).

## Latest measured evidence

PERF-05 FINAL_REPORT.md records baseline systemd time 74.756 s, candidate
74.798 / 87.726 s; multi-user.target 64.727 / 64.683 / 60.373 s;
radiod starts 62.51 / 62.51 / 62.81 s. LTE link configured 75.20 /
75.20 / 70.85 s and IMS registered 76.95 / 77.45 / 76.43 s. The report
attributes 53.7–53.8 s to nuxel-abox-keepawake.service on the critical path.
It also records audio-firmware-reload boot variance and preserves the
production CP boot dependency plus ten radio drop-ins. Physical unlock,
bidirectional SMS and call audio are not owner-tested in that report.

The complete recursive Git tree contains no canonical unit or executable
named nuxel-abox-keepawake. telephony-audio-endgame.md describes it only as a
oneshot that pins ABOX data-path blocks on; that is insufficient to know
its commands, readiness semantics, or consumers. It may be installed by
an untracked production procedure. Do not confuse it with the distinct
tracked firmware-reload service and timer. No ABOX or telecom code or
ordering is changed here. The handset agent must capture and reconcile
the actual keepawake unit, scripts, drop-ins and effective reverse graph
before a separate scoped candidate can be considered. Do not remove a
real audio-readiness barrier, shorten a hardware dwell, or change unit
type solely to make systemd-analyze look faster.

## Proven source defect and change

Both tracked phone session scripts start the early cinema controller and
publish the session ownership marker before the launcher. The manual
fallback systemd unit explicitly says NOT to enable it (PWNAGE-36000),
and the component README agrees. The image builder nevertheless creates
a direct multi-user.target wants symlink; the older live manifest also
tries systemctl enable and requires enabled state. The controller has
YIELD_SESSION and one-instance guards, but a second invocation can still
race readiness/receipts and unnecessarily compete for resources.

- Remove the duplicate boot symlink creation from the fresh image builder.
  It creates a new mktemp staging tree, so no migration is required there.
- Keep the manual unit, asset, configuration, executable and both session
  launch paths. Do not stop or mask the manual unit.
- Align the S10+ live manifest with the static/manual unit: daemon-reload
  only; health checks require the early session launch command and no stale
  direct symlink (including dangling symlinks). It does not silently delete
  a live link. Use the guarded handset migration before applying it.
- Update the existing preload and service graph validators to detect
  reintroduction of the duplicate boot owner; add mutation tests.
- No edits to systemd runtime units, audio, mobile/network policy, radio,
  lockscreen, kernel, firmware, GUI code, or boot assets.

Source checks executed against the fetched base and in-memory candidate:
11 positive assertions and six negative mutation guards passed. These
are scoped wiring checks, not native systemd verification, complete
existing test suites, a release build, or handset results.

Run: node tests/perf06/test_boot_ownership.js
Also run bash -n images/s10plus/build-phone-rootfs-inside-fedora.sh,
the existing preload-cinema and service-graph validators, and PERF-02/03/04/05
regressions on a clean checkout. Existing graph validator console findings
must be compared with the base; never hide pre-existing problems.

## Live migration and scope

First capture effective systemd graph, boot timings, exact unit contents
and metadata privately. Confirm the installed phone session actually owns
the early controller, and the canonical unit is manual fallback. If the
only stale activation is an exact symlink from multi-user.target.wants to
the installed manual fallback unit, back it up with metadata and remove
that one link atomically as appropriate, daemon-reload, then normal reboot.
If absent, do nothing; if any other active pull-in, reconcile before edits.
No binary rebuild or broad installer necessary for this scoped migration.
Do not touch an active cinema controller during a boot. Keep all existing
production telecom and recovery units, security boundaries and ownership.

Measure genuine lockscreen interaction, correct pattern/PIN fallback,
CP ONLINE, actual LTE HTTPS over rmnet, Wi-Fi HTTPS, IMS registration,
owner-confirmed SMS/call audio and all services. Use at least three
comparable baseline and candidate boots where safe, cold/warm separated;
report median/range, regressions, missing gates. Restore exact symlink
on failure; TWRP is failure. No merge before acceptance.

Expected direct speed gain: small or zero if the old controller already
yields or the link is absent. The 53.8 s ABOX job is the high-value remaining
investigation; its duration is not a guaranteed removable delay. A true
speedup requires shorter user-visible or functional readiness, not just
a shorter systemd transaction.
