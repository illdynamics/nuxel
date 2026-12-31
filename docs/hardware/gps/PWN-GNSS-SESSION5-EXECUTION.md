# GNSS session 5 — first-light and navigation decision gates

Review baseline afbf5087, SSP PR #128 at 7d42cd12. Session 4 reports
20 GNSS + 79 location/policy/maps Python tests, Node 23+17, native SSP
checks and matched LHD static analysis passing. No physical S1/S2, no
native acquisition or receiver fix. Estimate 75% engineering, not live
hardware completion. Prior rootfs and provider config verification are
not proof of a functioning GNSS receiver.

## Fix the repeatable evidence failures first

The artifact extraction succeeded and five file digests matched the
recorded values. However the MANIFEST.txt command in the supplied run
printed five "No such file or directory" errors because its cwd was the
worktree. Rebuild the manifest from the actual durable artifact directory:

    python3 tools/s10plus/ssp-runtime/test_verify_gnss_artifacts.py
    umask 077
    dir="$HOME/nuxel-gnss-artifacts-DTK9"
    python3 tools/s10plus/ssp-runtime/verify_gnss_artifacts.py "$dir" > "$dir/manifest.json.tmp" &&
      mv "$dir/manifest.json.tmp" "$dir/manifest.json"

Fail on a missing, wrong-size, wrong-architecture or wrong-hash input.
No ELF is executed by the verifier. Do not copy vendor binaries into Git.
Record actual image provenance separately; identity is not proof of
firmware execution or protocol compatibility.

The last agent read mcu_reset and mcu_sleep_test despite the passive
preflight contract. The exact deployed show handlers must be audited:
the sensor R3 handoff notes reset_mcu immediately following a prior
mcu_reset read. A value OK is not proof of a passive read. The final
"holders" command was ls -la of device nodes, not an FD-holder check.
Use the passive probe and independently inspect open descriptors (e.g.
root fuser or /proc/*/fd with errors accounted for), all relevant systemd
units, shared SSP agent state and actual transport ownership. A snapshot
is not an exclusive lock; obtain a coordinated single-owner lease.
Do not reset or manipulate rails as part of preflight.

## Workstream A — resolve hardware first light

Review running source for bcm477x_hello, open/close IRQ state changes,
ROM synchronization, reset and any regulator fallback. Symbol presence
does not establish the exact deployed patch behavior. Compare matched
kernel and kernel logs. Select the least invasive qualified path.

Request one scoped S1 ROM-only trial with physical owner present,
independent on-device watchdog/cleanup, verified binary/ABI/hash, stable
power and recovery. No firmware writes, cold-cycle or partition writes.
Do not assume irq_en=0 before open proves that opening cannot enable IRQ.
S1 ROM-only exit 10 means ROM_IDENTIFIED, not ordinary exit 0; require
decoded current response, independently established ROM identity and
cleanup. If blocked before TX/RX, diagnose S0 using actual evidence;
do not re-run the unchanged failing sequence. Separate S2 approval after
reviewed S1, verify all expected operation acknowledgements and actual
post-start identity 0x004775B0 plus independent sensor health. Preserve
shared sensor ownership. No automatic authorization marker or boot
flash. Prefer selective hashed userspace deployment of shared tools;
R3 ARM64 packaging is not yet a built image.

## Workstream B — prove the shortest legitimate navigation architecture

The matched gpsd contains substantial host-side GlPe navigation code,
MEIF/ME2PE measurement names, and debug log field names; this is strong
evidence of host computation, not proof every firmware mode exports only
raw measurements. The log also contains GlReqSm::on_chip_positioning
references associated with geofencing. Trace their callers, configuration
and actual PVT output before deciding if an on-chip general-navigation
solution exists. A geofence status is not a navigation fix. Strings,
debug field lists, and isolated integer constants are not wire layouts.

Use pinned gpsd and lhd; map actual ELF VA/file offsets, dispatch entry,
jump tables, read/write widths, endianness, lengths, checksums, sequence,
epoch timing and acquisition/stop paths. Produce per-message evidence
and independent reference vectors, including truncation/invalid-state
tests; never guess IDs or derive a wire struct from a printf. Verify if
a normal, non-geofence PVT stream is supported by this exact firmware.
If only raw observations exist, define a normalized measurement +
broadcast ephemeris/time contract and evaluate license-compatible native
navigation libraries (e.g. RTKLIB standard point positioning) before
rewriting a full proprietary engine. Require real broadcast ephemeris,
time and constellation handling, receiver clock bias, uncertainty,
health/validity and independent known-answer tests. Synthetic fixtures
are offline tests only. No Android/Bionic userspace in production.

## Workstream C — integration and acceptance

Native single-owner demand lifecycle, cancellation, bounded retry,
fresh native solution provenance, actual GeoClue/portal integration and
permission revocation. Test running daemon reload/restart completion, not
just config readback. GPS Quick Settings controls satellite intent and
actual acquisition; OFF revokes satellite leases/cache but preserves
network preference and shared sensor leases. Settings master, GNSS and
internet position are independent persistent choices; only enable
assistance, separate Wi-Fi/IP/cell/constellation toggles when backed by
real enforced functionality. Internet bearer is not cell-tower
positioning. Keep map tile/forecast connectivity separate.

Foreground Nuxel Maps AND GNOME Maps installed through Software
(org.gnome.Maps if available), same fresh real source/coordinates with
accuracy, movement, GPS off/on, permission revoke and reacquisition.
Nuxel Weather too. Clear-sky standalone no-internet/assistance test
requires alternative recovery before dropping ZeroTier. Three controlled
reboots (GNSS-only, network-only, master-off), suspend/resume, concurrent
clients, rapid toggles, service restart, no stale coordinates, sensor
coexistence and networking/calls/audio/graphics/boot regression.
Document measured outcomes, redact coordinates and keep PR draft until
actual physical verification. No main merge or release.

This commit is offline preparation: artifact verifier and fixture tests,
decision/evidence review, no new hardware execution or deployment.
