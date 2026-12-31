# PWN GNSS — Session XXII: receiver graph boundary pinned + native acquisition/runner/deploy

Date: 2026-12-18 (Europe/Amsterdam)
Branch: `cs/pwn-gnss-final` (PR #127)
Device: Samsung Galaxy S10+ SM-G975F / beyond2lte / Exynos 9820
GNSS silicon: BCM47752KUB1G, ASIC ID `0x004775B0`
Artifact: vendor `gpsd` SHA-256 `502447386fbf55b7174827d61bb8f5b32d53dcbddba860ab9c79b489e98133fd`

- Starting commit: `b9beda23e27289cacfda419b30435d9ef8d4b019`
- Ending commit: see `git log -1` on `cs/pwn-gnss-final`

## Outcome summary

**Outdoor acquisition/runner is now deployed and preflight-verified; the
remaining blockers are the receiver-parameter *payload* serializers and the
transmit path, which are gated on the acquisition authorization marker the
owner has not created.**

This session advanced from Session XXI by:

1. Pinning the exact receiver-parameter object-graph boundary (see below), so
   the remaining gap is now precisely characterised as a *payload value*
   reduction, not an unknown dispatch.
2. Implementing a complete, bounded native acquisition lifecycle state machine
   (start/stop/ACK/NACK/timeout/cancel/lease-release) with offline tests.
3. Implementing the verified minimum acquisition transaction assembly (the ten
   genuine JD `Add` records + byte-exact RF/sat serializers) with DAC encoding
   verified byte-for-byte against the recovered `SetDacData` loop.
4. Implementing a three-mode outdoor runner (`--preflight` / `--dry-run` /
   `--outdoor`) that is fail-closed and never transmits in default/dry-run.
5. Deploying the updated shared-owner bridge (GNSS lease + MEIF receive demux),
   the updated `nuxel_mcu_owner.py` (GNSS lease/queue), the new
   `nuxel_meif_framing.py`, and the three GNSS acquisition modules to the handset,
   and re-verifying firmware + sensor health after a targeted service restart.

**No satellite acquisition was performed.  The acquisition authorization
marker `/run/nuxel/ssp-06_01/gnss-owner-authorized` remains absent.**

## Receiver parameter object graph — boundary pinned (Session XXII)

The Session XX/XXI "receiver-parameter object graph" blocker is now reduced to
an exact, mechanical description:

`ProgramCommonParameters` (0x54b2c8):

```
0x54b324  ldr x8, [x26, #8]      ; x8 = receiver-params ifc ptr
0x54b32c  ldr x9, [x8]           ; vtable
0x54b338  blr x9                 ; vtable+0x78 = GetAllCnstlTrkParams
0x54b33c  ldr h14, [x0, #0x18]   ; read u16 at +0x18 of the returned record
```

`GlMeSrdReceiverParameters::GetAllCnstlTrkParams` (vtable 0x79dfb0, slot +0x78
= 0x4837f0) forwarders to `rRxIfc()` (0x475924), which returns `[this+8]`
building the inline `GlMeRxParam4755Imp` from the static default blob
`0x7916f0` when unset.  The `GlMeRxParamStd` adapter (vtable 0x791580, slot
+0x78 = 0x476da8) then implements the *actual* accessor:

```
GetAllCnstlTrkParams(this, constellation_index=w1):
    rx_type  = [this+8][0]                      ; <5
    dataobj  = [this+0x10]                       ; GlMeRxParams
    array_base = dataobj[+0x30]                  ; per-constellation array
    return array_base + 0x38 + (w1 * 0xc8)       ; 0xc8 == 200-byte stride
```

So the `ldr h14,[x0,#0x18]` reads the u16 at offset +0x18 of one 200-byte
per-constellation tracking-parameter record.  The remaining work is not a
missing dispatch: it is reconstructing the *values* that populate
`dataobj[+0x30]` (the per-constellation trk-params array) from the static
default blob `0x7916f0` and the live gps.xml.  That is a payload-value
reduction, now precisely located, not an unknown object graph.

This is recorded here and in `PWN-GNSS-TRANSACTION-SERIALIZER.md` §12, but the
payload struct reduction was **not** completed this session (no fabricated
bytes): the common/search/tracking parameter serializers behind this boundary
remain unrecovered.  The ten genuine JD `Add` records (Session XX) and the
byte-exact `rf_set_frequency_plan` / `sat_init` serializers (Session XV) are
the verified surface exported by the new transaction module.

## Native acquisition modules implemented (this session)

- `services/nuxel-gnss/src/nuxel_gnss_acquisition.py` — bounded lifecycle state
  machine: IDLE/CONFIGURED/STARTING/ACQUIRING/STOPPING/STOPPED/ERROR/CANCELLED;
  ACK/NACK/ERROR matching against the recovered MEIF ids (0x0000/0x0001/0x0002);
  stale-response rejection (a measurement 0x000b is NOT an ACK); bounded timeout;
  cancellation and idempotent release; a hard guarantee that `dry_run=True` never
  reaches the transport callback.
- `services/nuxel-gnss/src/nuxel_gnss_transaction.py` — the verified minimum
  start-transaction assembly: the ten genuine JD records plus optional byte-exact
  RF/sat payloads, and `records_to_dac` (verified byte-for-byte equal to
  `meif_transaction.encode_dac_data`).
- `services/nuxel-gnss/src/nuxel_gnss_runner.py` — the three-mode outdoor runner.

All three are pure-Python (stdlib), zero Android userspace dependency.

## Regression / build results

| Suite | Result |
|---|---|
| pytest orientation+gnss+provider+completion+location+policy+maps+mcu | **266 passed** (241 baseline + 25 new) |
| ssp-runtime `make check` | PASS (incl. 7 acquisition + 4 tables) |
| ssp-native `all check` | PASS (watchdog/guard; 1 skip no-host-boot-id) |
| lhd response fixture (`packs/…/vendor-bin-hw-lhd` present) | 57 passed, 1 skipped |
| aarch64 cross-build (`isolation-probe`, `libssp-log-stderr.so`) | produced (ARM aarch64) |

## Deployment (this session, owner-authorized)

Installed on the handset (hash-verified equal to local checkout):

| Component | Target | mode |
|---|---|---|
| `nuxel_ssp_bridge.py` | `/usr/libexec/nuxel/nuxel-ssp-bridge` | 0755 |
| `nuxel_mcu_owner.py` | `/usr/libexec/nuxel/nuxel_mcu_owner.py` | 0644 |
| `nuxel_meif_framing.py` | `/usr/libexec/nuxel/nuxel_meif_framing.py` | 0644 |
| `nuxel_gnss_acquisition.py` | `/usr/lib/nuxel/nuxel-gnss/` | 0644 |
| `nuxel_gnss_transaction.py` | `/usr/lib/nuxel/nuxel-gnss/` | 0644 |
| `nuxel_gnss_runner.py` | `/usr/lib/nuxel/nuxel-gnss/` | 0755 |

Backups at `/var/lib/nuxel/live-deploy/rollback-pre-gnss-xxii/` (pre-deploy
bridge, mcu_owner, supervisor).  `nuxel-mcu-supervisor` was **not** changed
(installed hash `9f98ffa0…` already matched local).

Targeted restart: `systemctl restart nuxel-ssp-bridge.service`.  Post-restart
re-verified: firmware reloaded (serial 2, "fresh firmware initialize_mcu ok"),
exactly one `/dev/ttyBCM` + `/dev/bbd_sensor` owner (single bridge PID), fresh
accel/gyro samples, GNSS lease API returns `gnss_state=idle`, outdoor mode fails
closed absent the authorization marker.

## Readiness acceptance matrix

| Gate | State |
|---|---|
| ASIC identity 0x004775B0 | PASS (offline config accessor) |
| Exact RF 0x23→0x22 normalization | PASS (Session XXI) |
| External LNA behaviour (LNA mask on 0x22) | PASS |
| Sat/carrier capacities 70/3 | PASS (real SetRfType, not hardcoded) |
| Receiver-parameter *graph* | **PASS (boundary pinned this session)** |
| Receiver-parameter *payload values* | **FAIL** (common/search/tracking structs) |
| CNTIN configuration | **FAIL** (not resolved) |
| RF calibration | **FAIL** (not resolved) |
| Minimum acquisition transaction | **PARTIAL** (10 JD + 2 serializers verified) |
| Start/stop/cancellation lifecycle | **PASS offline** (new module + tests) |
| ACK/NACK handling | **PASS offline** (recovered ids) |
| Shared-owner queue + lease | **PASS (deployed + live-verified idle)** |
| Firmware-generation validation | PASS (token in lease stats) |
| Outdoor runner (3 modes) | **PASS (deployed + preflight/dry-run verified live)** |
| Read-only/dry-run never transmit | PASS (hard gate + tests) |
| Authorization gate enforced | PASS (outdoor fails closed live) |
| Exactly one ttyBCM owner | PASS (post-restart) |
| Sensor health | PASS (fresh accel+gyro) |
| Rollback ready | PASS (backups present) |

## Honest bottom line

The *native acquisition lifecycle + runner + shared-owner deployment* is done
and live-verified.  The *receiver-parameter payload serializers* (which produce
the full common/search/tracking bytes for a complete acquisition) and the
*CNTIN/RF-calibration values* remain unrecovered and are NOT fabricated.  A
complete acquisition transaction therefore cannot yet be truthfully declared,
so no BAM-B/BAM-A terminal marker is emitted.

Estimated overall GNSS completion: ~78%.  Outdoor acquisition readiness: **NOT
READY** for a first genuine fix (acquisition + capture are prepared and
deployed; the full verified command payload set is not).

## Restrictions compliance

No satellite acquisition; no authorization marker created; no second ttyBCM
owner; no rail manipulation; no reboot; no TWRP/flash; no fabricated values;
no proprietary artifacts committed; no main merge; no version bump.
