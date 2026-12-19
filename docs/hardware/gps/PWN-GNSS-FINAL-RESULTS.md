# PWN GNSS FINAL — Results and acceptance matrix

**Date:** 2026-12-15 (Europe/Amsterdam)  
**Branch:** `cs/pwn-gnss-final`  
**Target:** Samsung Galaxy S10+ `SM-G975F` / `beyond2lte` / Exynos 9820  
**Handset access verified:** `root@10.11.12.99` over ZeroTier SSH while target reachable.

## Executive result

The native GNSS stack is **not yet complete**. The handset is healthy and reachable,
and all offline protocol, source-control, policy, UI, and regression work possible
without a new owner-approved hardware trial is implemented and verified. The
physically blocking facts are:

1. The MCU is still in its boot state: `mcu_probe=1 shutdown=1 resetting=1`,
   `sensor_state=0x3feff`, `mcu_test` unavailable/NG, sensor enable `0x0`.
2. `/dev/ttyBCM` SSI I/O is gated by the kernel `bcm477x_hello()` preamble. No
   valid boot-ROM/application `GetVersion` has been observed on the live handset.
3. Firmware identity is confirmed on the live kernel `/dev/bbd_patch` device
   (container SHA-256 `0b53f3b0…`, 897113 B; decoded blob SHA-256 `56e8b1ea…`,
   438895 B; ASIC `0x004775B0`; entry `0x00800161`; 479 F1 records), but identity
   is not proof of download, execution, or ROM acceptance.
4. The full firmware download/app-start trial is S2-scoped and requires explicit
   owner authorization. It has not been run.
5. No verified native GNSS position-solution/acquisition RPC stream is recovered
   yet. The matched `lhd` analysis establishes GetVersion 0/3, MemoryWrite 5,
   StartScratch 46, ServiceStart 55 and synchronization framing, but not the
   GNSS solution stream. Stock `gpsd`/`lwrappergps` and position RPC vectors are
   not present in the repository or handset `/vendor`.

Therefore **no receiver-originated fix is claimed**, and no application was made
to display a fabricated or network-derived coordinate as satellite GNSS.

## Session XX (2026-12-18) — capability/atomic-config correction + real object-graph walk

Baseline `dba6741e`.  No hardware acquisition was run; the owner-authorization
gate remains absent.  No BAM-A/B/C/D marker is emitted: the ASIC config graph
is **not** fully resolved (see the RF-type finding) and the acquisition
transaction sequence is not complete.

### Correction of the Session XIX "firmware-gated" capability claim

Session XIX reported `GetMaxNumSats` / `GetMaxNumCarriers` as firmware-capability
gated by `bri_wait4asic_ready`.  Session XX drove `SetRfType` over the whole
`GL_RF_TYPE` enum table and read the accessors directly: the limits are
**populated by the per-chip `SetRfType` branch**, not by a firmware report:

| RfType enum | asic family (`[cfg+8]`) | GetMaxNumSats | GetMaxNumCarriers |
|---|---|---|---|
| 0x22 GL_RF_4755_BRCM | 3 (Pike) | 70 | 3 |
| 0x23 GL_RF_4755_BRCM_EXT_LNA | **0 (unhandled)** | 0 | 0 |
| 0x24 GL_RF_4755_BRCM_1P3V | 3 (Pike) | 70 | 3 |

(0x19 GL_RF_4753_BRCM -> family 2 Carp, sats 61; 0x15 GL_RF_4752_* -> family 1
Sardine, sats 70.)

The beyond2lte `gps.xml` literal `RfType="GL_RF_4755_BRCM_EXT_LNA"` = 0x23 is
**not handled** by `GlMeSrdAsicConfig::SetRfType`'s switch (table at
0x156414): idx 17 jumps to 0x4a6be0, the "not supported" log path, leaving the
asic family at 0.  With asic family 0, `MakeEswRpcEncoderImp` (0x4986c8) never
builds the EswRpc encoder and `ProgramReceiverParameters` emits **zero**
`GlMeSrdTransaction::Add` calls (`UcError at 0x498c8c`).

Therefore the Session XIX construct (`SetRfType(0x23)`) was producing an
*unpopulated* config, not a real one.  Choosing 0x22/0x24 (Pike, BCM47752
`make-pike ... 4775_B0`) populates the full config and lets the real driver
walk.  Whether the real product normalizes EXT_LNA -> base RF type before
`SetRfType` is not yet established: this is an open resolution point, not a
fabricated value.

### Real transaction-manager object graph

The Session XIX harness used a hand-built synthetic interface whose vtable was
filled by a stub.  Two bugs in that stub meant the walk never ran: X3/X4 were
not imported (`NameError`), and `movk` was encoded with the wrong opcode so the
returned builder pointer was truncated to 0x140.  Fixed here.

Rather than a synthetic interface, Session XX constructs the **real**
`GlMeSrdTransactionManager` (ctor 0x494a98) — which builds the real
`GlMeSrdTransactionBuilder` (+0x20), `GlMeSrdPacketManager` (+0x48),
`EswRpcEnc` (+0x3ba0) and `GllRpcDec` (+0x3c40) with relocated vtables — and
the real `GlMeSrdReceiverParametersProgrammer` (ctor 0x5497d4), then runs the
real `ProgramReceiverParameters` (0x54ade8).

With the Pike config the real driver emits **10 genuine Add() calls** before
hitting the next dependency:

- `method 0x4 (=JD) sub 0x2 (=tm_set_all)` payload `0140301430000000`
- `method 0x4 sub 0x4 (=sm_set_all)` payloads incl. `000002076e6e0200`
  (0x6e = 110 = the real `GetNumMemoryBins()` value), then 6-byte SV rows,
  and a final zero row.

The walk then stops at the `GlMeReceiverParametersIfc` vtable call
(`[receiver_params vtable+0x78]`) in `ProgramCommonParameters` (0x54b330).
That receiver-parameters object graph is the next real dependency; it is not
fabricated.

### Offline test results (this session)

- `pytest` main suites (orientation/gnss/provider/completion/location/maps/mcu):
  **241 passed** (same as Session XIX baseline).
- `make -C tools/s10plus/ssp-runtime OUT=/tmp/nuxel-ssp-helpers check`: all
  unittest suites pass, incl. **6 passed** `test_acquisition_driver_harness.py`
  (4 prior + 2 new: RF-switch probe, real Add() walk, EXT_LNA zero-Add).
- `make -C tools/s10plus/ssp-native OUT=/tmp/ssp-offline all check`: passes
  (8 watchdog, lease 1 skip/no host boot_id, guard T1-T2 PASS/others skip).
- Node: `tests/pwnage42000/test_geolocation_shim.js` ALL PASS,
  `tests/a72/test_maps_core.mjs` 17 passed.  Some unrelated `pwa/nuxel-home`
  Node tests fail from a pre-existing missing-DOM harness (`document.body`
  undefined) — not touched by this session.
- 56 `test_lhd_response.py` failures explained: the suite requires the
  owner-local matched vendor `lhd` binary at
  `packs/sensors/acquired/vendor-bin-hw-lhd` (sha256 6362e80d…, 318024 B;
  `packs/` is .gitignored, artifact not committed).  With the artifact placed
  there: **57 passed, 1 skipped**; without it the suite now skips with an
  explicit fixture reason instead of 56 indistinguishable failures.

### Live handset state (read-only this session)

- Reachable; kernel `4.14.253-g73727632c863-dirty`; boot_id
  `463c2a87-4a53-4c0f-9b83-c6957602f4e7`.
- Exactly one `/dev/ttyBCM` + `/dev/bbd_sensor` owner: `nuxel-ssp-bridge`
  (PID 12668, `--no-bringup`, child of `nuxel-mcu-supervisor`).
- `/run/nuxel-mcu/state.json`: `firmware_loaded: true`
  (`"fresh firmware initialize_mcu ok"`, same boot_id); owner `sensors.json`
  registered.  The previous "marker absent" was a different marker path
  (`/run/nuxel/ssp-06_01/…`); supervisor state.json was present.
- `/run/nuxel/ssp-06_01/gnss-owner-authorized` absent -> no acquisition
  authorized; no hardware transaction sent.

### Still blocked (honest)

- RF-type resolution for the S10+ gps.xml EXT_LNA literal (0x23) vs Pike
  (0x22/0x24).  Must be resolved from vendor evidence before claiming config
  resolution.
- The `GlMeReceiverParametersIfc` object graph (receiver parameters/NV) needed
  by `ProgramCommonParameters` for the remaining Add() calls.
- Firmware capability source: with Pike the limits come from the chip branch;
  whether a firmware capability report also carries any value remains to be
  traced from `bri_wait4asic_ready`'s real flow.
- CNTIN, RF calibration, remaining serializers, start/stop, ACK/NACK; none are
  recovered yet.

## Session XIX (2026-12-18) — config graph resolution progress

Baseline `65d209c8`, final HEAD `6a6be0a2` (incremental, pushed). No hardware
acquisition was run; the owner-authorization gate remains absent.

Recovered and verified this session (all from the matched gpsd machine code +
rodata and driven through real vendor functions under a relocated Unicorn
image — nothing guessed, nothing fabricated):

- Real beyond2lte `gps.xml` + `gps.cer` extracted from the matched DTK9
  `vendor.raw.img` (owner-local, not committed).
- gps.xml -> enum: RfType `GL_RF_4755_BRCM_EXT_LNA` = 0x23, FrqPlan
  `FRQ_PLAN_26MHZ_2PPM_49_152MHZ_300PPB` = 0x2f, MultiCarrRFMode
  `GL_MULTI_CARR_RF_MODE_L1` = 0x1 (`asic_config_tables.py`).
- Config accessor chain verified: GetRfType=0x23, GetHwAsicVersion=0x4775b0,
  GetNumMemoryBins=110, GetMILengthsMs=1000, parallel acq/trk/snf=16/48/20.
- FrqPlan 0x2f -> clock 49,152,000 Hz + 2 ppm/300 ppb, verified
  SetClockFrequency->GetClockFrequencyHz = 49152000.

Corrected this session: `GetSampleClockHz` returns a double in D0 (not an int
pointer); `SetConfigParameters` does not populate RfType/FrqPlan (those come
from GlSettingsImpl::SetRfType/SetFrequencyPlan).

Remaining (still NOT fabricated): the full GlReqSm/GlMeSrdCtrlSm interface graph
for a complete `ProgramReceiverParameters` walk, the firmware capability-gated
resource limits (`GetMaxNumSats`/`GetMaxNumCarriers`), and the CNTIN config.

### Live hardware snapshot (read-only, 2026-12-18)

- Handset reachable; model `BEYOND2LTE ... EXYNOS9820`; kernel
  `4.14.253-g73727632c863-dirty`.
- Exactly one `/dev/ttyBCM` owner: `nuxel-ssp-bridge` PID 12788 (active).
- `/run/nuxel/ssp-06_01/gnss-owner-authorized` absent -> no acquisition authorized.
- `firmware_loaded` marker absent (RAM-resident firmware volatile; not loaded).
- `nuxel-gnss-lhd.service` inactive; `/dev/bbd_sensor`/`bbd_patch`/`bbd_control`
  present.

## Verified live state (2026-12-15)

| Probe | Result | Classification |
|---|---|---|
| Device model | `Samsung BEYOND2LTE EUR OPEN 26 board based on EXYNOS9820` | LIVE_HARDWARE |
| Kernel | `4.14.253-g73727632c863-dirty #6` | LIVE_HARDWARE |
| Required nodes | `/dev/ttyBCM`, `/dev/bbd_patch`, `/dev/bbd_control`, `/dev/bbd_sensor`, `/dev/bbd_urgent_patch` present | LIVE_HARDWARE |
| SPI binding | `spi17.0 -> brcm gps spi` | LIVE_HARDWARE |
| GNSS firmware container | `/dev/bbd_patch`, 897113 B, SHA-256 `0b53f3b04bfb3d5c19727aac1e33e7a44693a2c01be37bfd1ea3b0ef4e859d72` | LIVE_HARDWARE identity |
| MCU state | `mcu_probe=1 shutdown=1 resetting=1`, `sensor_state=0x3feff`, enable `0x0` | LIVE_HARDWARE |
| `GPS_PWR_EN` | `0` after correction; persistent `interfaces.json` now has `gps.enabled=false` | LIVE_HARDWARE |
| `nuxel-gnss-lhd.service` | disabled/inactive; condition unmet; no `/dev/ttyBCM` holder | LIVE_HARDWARE |
| Location policy | JSON master `enabled=false`; GNSS/network/assistance defaults off | LIVE_HARDWARE |
| Bridge health | `nuxel-bridge.service` active after deployment; `Ping` OK; status reports disabled/no coordinate | LIVE_HARDWARE |
| GeoClue source switches | `geoclue.conf` currently has IP+Wi-Fi enabled, network-nmea/modem-gps disabled | LIVE_HARDWARE |
| GNSS fix | none; `fix_supported=false`; no receiver-originated solution | BLOCKED |

### Defect fixed live: stale GPS rail restore

At session start, `nuxel-interface-state.service` restored `interface=gps desired=on`
from `/var/lib/nuxel/interfaces.json` even though location policy was OFF and the
GNSS service was disabled. That drove `GPS_PWR_EN` to `1` with no consumer.

Fix applied and verified:

- Set persisted GPS intent to `off`; rail readback changed `1 -> 0`.
- Updated `services/nuxel-s10/bin/nuxel-interface-state` so a persisted GPS ON
  is fail-closed unless the master policy and `gnss_enabled` are both ON.
- The device now shows `GPS_PWR_EN=0`, `nuxel-gnss-lhd.service` inactive/condition
  no, and no holder on BBD device nodes.

## Root-cause inventory

| ID | Root cause | Evidence | Disposition |
|---|---|---|---|
| R1 | Historical BCM4773 labels and stale `BLOCKED_FIRMWARE` diagnostics contradict live BCM47752/ASIC identity | live `/proc/device-tree/model`, `mcu_name=BCM47752KUB1G`, `/dev/bbd_patch` bytes, prior report | Identity and embedded firmware confirmed; inventory still conservatively says no filesystem firmware and `fix_supported=false` until native receiver path exists |
| R2 | Kernel `bcm477x_hello()` gates all SSI RX/TX; MCU is in reset/shutdown boot state | live kernel journal and prior `SSP-06_01` call-graph audit | MCU remains offline; no unapproved trial performed |
| R3 | Firmware download/app start has not been run with owner authorization | `SSP-06_01` S2 approval matrix unresolved; no boot-ROM/application response | **BLOCKED_OWNER_APPROVAL** |
| R4 | Full firmware protocol is known only for download/version (RPC 0/3, 5, 46, 55); GNSS acquisition, core start/stop, position solution format, and assistance semantics are not recovered | matched `lhd` static/Unicorn analysis; no `gpsd`/`libwrappergps` artifact; `services/nuxel-gnss` refusal gate | **BLOCKED_PROTOCOL**; no guessed RPC or fake decoder |
| R5 | Boot-time interface-state restored `gps=on` despite location off | live journal at 11:56:28 and `GPS_PWR_EN=1` at baseline | Fixed (hardware rail set off; restore code fail-closed) |
| R6 | Source controls were not independent: only a master boolean existed | bridge `LocationConnector` and Settings UI before this pass | Implemented persisted master + GNSS + network + assistance controls; source-specific filtering/revocation and provider config helper added |
| R7 | Strict GNSS-only could still have provider network sources active unless GeoClue config is reconciled | `/etc/geoclue/geoclue.conf` had IP/Wi-Fi enabled | Added root-side helper/unit and bridge integration; device-side enabling of the helper remains an explicit deployment step pending owner policy approval |

## Implemented in this pass

### Independent location source policy

- `services/nuxel-bridge/src/bridge.py`
  - Persisted policy document now carries `enabled`, `gnss_enabled`,
    `network_enabled`, `assistance_enabled`, preserving old master/network behavior
    on migration and keeping GNSS/assistance default-off.
  - `set_source_policy()` invalidates cached fixes, acquisition state, and leases
    on every source change.
  - `_source_allowed()` enforces source switches at result consumption; network
    evidence cannot become GNSS, and GNSS is rejected in network-only/strict mode.
  - `LocationSetSourcePolicy` D-Bus method is capability-gated by
    `location:manage`.
  - GeoClue provider config helper is invoked for strict source enforcement.
- `services/nuxel-bridge/src/api.py`
  - Maps `location.set-source-policy` to `LocationSetSourcePolicy`.
- `services/nuxel-bridge/src/location_source_policy.py`
  - Tightly scoped root-side helper that changes only `[ip]` and `[wifi]`
    `enable=` in `geoclue.conf`; never touches devices, networking, or GNSS rail.
- `services/nuxel-bridge/bin/nuxel-geoclue-source-config`
  - Installed helper entry point.
- `services/nuxel-bridge/systemd/nuxel-geoclue-source-config.service`
  - Oneshot unit for boot-time reconciliation; no GNSS transport or rail access.
- `services/nuxel-s10/bin/nuxel-interface-state`
  - GPS restore requires master + GNSS source policy; stale `interfaces.json`
    can no longer power GNSS while location is disabled.
- `pwa/nuxel-apps/settings/index.html` and `location-maps.js`
  - Four independent UI switches: Location master, Standalone GNSS, Internet
    location, Assisted GNSS; saves through the capability-gated bridge.
  - Status shows source mode and provider provenance.
- `pwa/nuxel-common/geolocation.js` and `maps-core.js`
  - Source provenance precedence retained; no network/conflicting flag can be
    presented as satellite GNSS.

### Live deployment performed (userspace only)

Deployed with rollback snapshot under
`/var/lib/nuxel/pwn-gnss-final/rollback-20261215T1225Z/`:

- `/usr/lib/nuxel/nuxel-bridge/bridge.py`
- `/usr/lib/nuxel/nuxel-bridge/api.py`
- `/usr/lib/nuxel/nuxel-interface-state`
- `/usr/share/nuxel/pwa/nuxel-apps/settings/index.html`
- `/usr/share/nuxel/pwa/nuxel-apps/settings/location-maps.js`

`nuxel-bridge.service` restarted and is active. No GNSS rail assertion, BBD
device open, firmware write, kernel change, boot flash, or reboot was performed.

## Test results

| Test | Result | Classification |
|---|---|---|
| `make -C tools/s10plus/ssp-native OUT=/tmp/ssp-offline all check` | PASS | HOST_TESTED |
| `make -C tools/s10plus/ssp-runtime OUT=/tmp/nuxel-ssp-helpers check` | PASS | HOST_TESTED |
| `check_protocol_replay.py --decoder /tmp/ssp-offline/nuxel_bbd_download` | PASS (simulated framing only; `hardware_verified=false`) | HOST_TESTED |
| `ssp-runtime/test_lhd_response.py` with hash-matched `lhd` verified at SHA-256 `6362e80d…` in isolated temporary fixture | 57 passed, 1 skipped | HOST_TESTED |
| `services/nuxel-gnss/tests` | 20 passed | HOST_TESTED |
| `tests/a72/test_location_provider.py` | 21 passed | HOST_TESTED |
| `tests/a72/test_location_source_policy.py` | 10 passed | HOST_TESTED |
| `tests/a72/test_maps_location_integration.py` | 16 passed | HOST_TESTED |
| `tests/pwnage42000/test_gnss_provider.py` | 9 passed | HOST_TESTED |
| `tests/pwnage64000/test_gnss_completion.py` | 10 passed | HOST_TESTED |
| Node `tests/pwnage42000/test_geolocation_shim.js` | 23 checks PASS | HOST_TESTED |
| Node `tests/a72/test_maps_core.mjs` | 17 checks PASS | HOST_TESTED |
| A33 GNSS diagnostic fixture/selftest | existing fixture suite passes in repo test references; no live fix | HOST_TESTED |
| Live bridge `Ping`, `LocationGetStatus`, interface-state readback | PASS on handset | LIVE_HARDWARE |
| Live GNSS fix / Maps / Weather / third-party map acceptance | NOT RUN — no fix available; hardware trial blocked | NOT_TESTED / BLOCKED |

## Application acceptance matrix

Requirement statuses use the mission taxonomy:

| Acceptance item | Nuxel Maps | Nuxel Weather | Third-party GTK/Flatpak map |
|---|---|---|---|
| Installed/launchable production app | not re-tested this pass | not re-tested this pass | not yet installed/verified |
| Permission and consent flow | source code + offline tests pass | source code + offline tests pass | Nuxel Software/portal path not exercised live |
| Fresh real coordinate from receiver | **NOT_TESTED — no GNSS fix** | **NOT_TESTED — no GNSS fix** | **NOT_TESTED — no GNSS fix** |
| Source provenance shown as GNSS | code rejects network/false GNSS; live blocking | code rejects network/false GNSS; live blocking | portal/GeoClue source not verified |
| Accuracy, timestamp, age | code/tests pass; no live fix | code/tests pass; no live fix | not run |
| Physical movement | **NOT_TESTED** | **NOT_TESTED** | **NOT_TESTED** |
| Source switching, cache invalidation, lease release | policy/unit tests pass; live bridge checked | policy/unit tests pass | not run |
| Strict GNSS-only with network/assistance off | policy enforcement coded; provider config helper not yet enabled on device | same | not run |
| No-internet standalone satellite acquisition | **NOT_TESTED — blocked by firmware/solution protocol** | same | same |

## Hardware evidence classification

- **SOURCE_VERIFIED:** firmware container/blob identity, 479 F1 records, ASIC
  `0x004775B0`, entry `0x00800161`; BBD TL framing/CRC/RCP IDs 0/3/5/46/55;
  kernel SSI/`bcm477x_hello` gate; matched `lhd` static/Unicorn behavior.
- **HOST_TESTED:** all listed native/SSP/runtime/bridge/Node test suites.
- **BUILT:** native SSP binaries and runtime helpers in `/tmp` only; no production
  GNSS binary was installed on the handset.
- **DEPLOYED (userspace only):** bridge/API/interface-state/Settings files on
  handset with rollback snapshot; bridge active.
- **LIVE_HARDWARE:** model/kernel, device nodes, SPI binding, `/dev/bbd_patch`
  hash, MCU reset state, `GPS_PWR_EN=0`, service state, bridge status.
- **NOT VERIFIED / BLOCKED:** physical ROM response, firmware download/application
  execution, receiver-originated fix, application acceptance, standalone offline
  sky test, movement, reboot/suspend cycles, third-party app.

## Remaining limitations and exact next gates

1. **Owner approval gate A1–A8 (SSP-06_01):** explicit authorization is required
   before any `GPS_PWR_EN=1`/ROM probe (S1) or firmware download/app start (S2).
   The handset remains fail-closed with rail `0`.
2. **Physical MCU evidence:** one supervised S1 run must show a CRC-valid,
   attributable id-3 GetVersion from the boot ROM. S2 requires a separate grant
   and must show 479 MemoryWrite ACKs, StartScratch/ServiceStart, and a matching
   post-download GetVersion with `w0 == 0x004775B0`. No `ESW:READY` is claimed
   until that evidence exists.
3. **GNSS application protocol:** recover/verify the acquisition/core/position
   RPC IDs and payloads from the owner's matched stock `gpsd`/`libwrappergps`
   artifacts or a lawful controlled trace. No guessed RPC or coordinate path may
   be merged.
4. **Native provider integration:** after a real solution stream exists, add a
   bounded native provider/GeoClue adapter with explicit `gnss` provenance,
   demand leases, health state, and no network relabeling.
5. **Deploy and verify provider-side source helper:** install
   `nuxel-geoclue-source-config` and its unit on the handset, then run the full
   source matrix (master off; GNSS on/network off; GNSS off/network on; both on;
   both off) including packet/outbound monitoring and airplane-mode testing.
6. **Application verification:** run Maps, Weather, and installed GNOME Maps (or
   an available non-Google GTK/Flatpak map client) in foreground with redacted
   screenshots, physical movement, revocation, cache invalidation, repeated
   acquisition, and offline sky testing.

## Rollback procedure

1. Stop the bridge: `systemctl stop nuxel-bridge.service`.
2. Restore the snapshot files from
   `/var/lib/nuxel/pwn-gnss-final/rollback-20261215T1225Z/`:
   - `bridge.py` -> `/usr/lib/nuxel/nuxel-bridge/bridge.py`
   - `api.py` -> `/usr/lib/nuxel/nuxel-bridge/api.py`
   - `nuxel-interface-state` -> `/usr/lib/nuxel/nuxel-interface-state`
   - `settings-index.html` -> `/usr/share/nuxel/pwa/nuxel-apps/settings/index.html`
   - `location-maps.js` -> `/usr/share/nuxel/pwa/nuxel-apps/settings/location-maps.js`
3. Verify `sha256sum -c SHA256SUMS` before and after restore.
4. Restore `interfaces.json` GPS intent to `off` and verify
   `/sys/devices/virtual/sec/gps/GPS_PWR_EN/value` is `0`.
5. Restart `nuxel-bridge.service` and confirm `LocationGetStatus` reports
   `enabled=false`, no coordinate, and `gnss.fix_supported=false`.
6. Keep `nuxel-gnss-lhd.service` disabled/condition-gated; do not enable it
   without written owner approval. No kernel, boot image, DTB/DTBO, modem, EFS,
   or partition was modified by this pass.

## Session 2 (2026-12-15) — provider-side source enforcement verified live

| Item | Result | Classification |
|---|---|---|
| `tests/a72/test_location_provider.py` regression after `4f82a406` | 8 failures found; fixed legacy-master migration in `_write_policy`; 94 tests pass | HOST_TESTED |
| Root GeoClue reconciliation helper (`location_source_policy.py`) | Rewritten: effective readback + `--check` + `try-restart` of running geoclue; 18 policy tests pass | HOST_TESTED |
| `nuxel-geoclue-source-config.path` trigger | Live: policy replace → root oneshot → config changed, readback matched, `NRestarts=0` | LIVE_HARDWARE |
| `source_policy_enforced` from readback | Live: `network_only`→`gnss_only` and back both returned `true` | LIVE_HARDWARE |
| `geoclue.conf` follows policy | Live: `[ip]/[wifi] enable` true↔false in lockstep | LIVE_HARDWARE |
| Packaging (rootfs build, live deploy map, verify parity) | Patched; not built into a new image | SOURCE_VERIFIED |
| Matching `gpsd` + `lhd` + `libwrappergps` recovered from G975FXXS9DTK9 vendor | Extracted owner-locally; proves `GlPe`/`ME2PE_*` live in gpsd | SOURCE_VERIFIED (offline) |
| ME2PE measurement/solution decode | **NOT RECOVERED** | BLOCKED_PROTOCOL |
| S1 ROM probe / S2 firmware download | **NOT RUN — owner approval required** | BLOCKED_OWNER_APPROVAL |
| Receiver-originated fix, apps, offline sky test, reboot cycles | **NOT RUN** | NOT_TESTED |

Rollback for this session's deployment:
`/var/lib/nuxel/pwn-gnss-final/rollback-20261215T113253Z/` holds the previous
`bridge.py` and `geoclue.conf`. Restore them, remove
`/etc/systemd/system/nuxel-geoclue-source-config.{service,path}` and their
`multi-user.target.wants` links, `systemctl daemon-reload`, restart
`nuxel-bridge.service`, and re-apply the previous policy file if needed.

## Session 10 (2026-12-15) — verified command encoder + Phase 3 determination

| Item | Result | Classification |
|---|---|---|
| Baseline recovery `7c6ad25f` (ff from `80c3795e`) | fast-forward applied cleanly; no worktree conflicts | SOURCE_VERIFIED |
| Five vendor artifacts hash-verified | lhd/gpsd/libwrappergps/gps.default.so/gnss-impl all match manifest | SOURCE_VERIFIED |
| Live handset reachability | root@10.11.12.99 WIN-CLIENT, beyond2lte Exynos9820, kernel 4.14.253 | LIVE_HARDWARE |
| Shared MCU owner (nuxel-ssp-bridge pid 68232) | active, holds ttyBCM+bbd_sensor, rail 1, live accel+gyro | LIVE_HARDWARE |
| Host->firmware command encoder | meif_command_frame.py + 16 fixed-byte tests (0x93a5/0xa5/0x68, 0x8183+0x114, 0x8185+0x112, 0x8002) | SOURCE_VERIFIED / HOST_TESTED |
| Phase 3: general autonomous firmware PVT | NOT present; MicroNav is batching/geofence only; PVT is host-side GlPe (Lsq/KF) | SOURCE_VERIFIED |
| Physical acquisition trial | NOT run (transport is single-owned by sensor bridge; command ordering/args not yet reduced) | BLOCKED_PROTOCOL |
| Navigation engine / provider / apps / offline / reboot | NOT implemented this pass | NOT_TESTED |

No hardware command was sent; the encoder emits bytes only and remains gated behind
the un-recovered acquisition command ORDER and MicroNav Config argument semantics.

## Session XII follow-up (2026-12-15) — live state, decoder verification, transaction edges

| Item | Result | Classification |
|---|---|---|
| `origin/main` reconciliation | merged v0.9.80-beta `9cdf9990` (sensor PR #128); conflicts in `ssp-native` resolved to main; all runtime tests still pass | SOURCE_VERIFIED / HOST_TESTED |
| Live handset | reachable over ZeroTier; kernel `g73727632c863` -> now `gf7194c1d15ed-dirty`; `nuxel-ssp-bridge` active, single `/dev/ttyBCM`+`/dev/bbd_sensor` holder, `WHOAMI 0x55`, `enable=0x3`, rail 1, accel+gyro exposed, zero failed units | LIVE_HARDWARE |
| Handset reboots | two user-driven reboots earlier in the day (23:03, 23:05, 23:41 boots); volatile RAM firmware re-loaded by owner each boot; no boot image flashed | LIVE_HARDWARE |
| `ssp-runtime make check` | all 9 suites PASS (incl. 4 layout + 7 reference-harness tests) | HOST_TESTED |
| Transaction edge contract | ctor `0x4953e8` layout + vtable dispatch; Complete `0x495674` iface vtable +32; destructor `0x495718` gate polarity pinned by Unicorn tests | SOURCE_VERIFIED / HOST_TESTED |
| Full acquisition ORDER (`CreateMeJob`/`ProgramCommon*`) | NOT yet recovered; first indirect call `[x2 vtable +0x40]` loads a real vendor interface graph not available synthetically | BLOCKED_PROTOCOL |
| 0x000B length/trailer convention | still NOT independently confirmed; parser remains diagnostic-only | NOT_TESTED |
| Acquisition/fix/apps/offline/reboot acceptance | NOT run | NOT_TESTED |

Detail: `docs/hardware/gps/PWN-GNSS-SESSION12-FOLLOWUP.md`. Still no boot
image change, no firmware flash, no merge to main, no release bump.


## Session XVI (2026-12-16) — shared-owner GNSS boundary + harness continuation

- Shared MCU owner (`services/nuxel-orientation/nuxel_mcu_owner.py`) now tracks
  GNSS lease state/permission/sequence, a hashed firmware-generation token
  (boot id, load counter, updated timestamp and loaded flag), and a bounded
  32-slot command queue with cancellation.  The GNSS lease path never calls
  `acquire()` and never takes `/dev/ttyBCM`; the sensor supervisor remains the
  sole transport owner.
- `nuxel_ssp_bridge.py` has bounded MEIF receive framing/demux hooks
  (`nuxel_meif_framing.py`) and a fail-closed verified-command transmit gate.
  The bridge records raw MEIF frame counts/labels only; it never publishes a
  position from an unverified frame.
- `gnss_observation_adapter.py` adds a structural normal-MEIF summary and an
  absolute-pseudorange reconstruction helper that requires verified receiver
  time, satellite transmit time and integer code-phase ambiguity (the compact
  17-bit residual still cannot pass the range gate).
- The Unicorn reference harness now walks `ProgramCommonParameters` with
  synthetic interface objects to `ProgramSearchParameters` (0x54d190) and pins
  that boundary in `test_reference_harness.py`.
- Verification: `pytest -q services/nuxel-orientation/tests` = 133 passed;
  `make -C tools/s10plus/ssp-runtime OUT=/tmp/nuxel-ssp-helpers check` = all
  suites passed (including 12 reference-harness tests and 13 adapter tests).
  Live handset check: single `/dev/ttyBCM` owner (bridge 36719), `firmware_loaded`
  true, accel/gyro fresh, `mcu_probe=1 shutdown=0 resetting=0 enable=0x3`.
- Still gated (not claimed): real Program* transaction payload values/ordering,
  normal 0x000b absolute clock/ambiguity/ephemeris reconstruction, supervised
  receiver acquisition, genuine handset fix, and all downstream Maps/Weather/
  GeoClue/offline/reboot acceptance.  No acquisition command was sent.

## Session XVII (2026-12-18) — first-fix execution: reconcile + identity + exact blocker

### A1 — branch reconciliation and live-state verification

- `origin/main` advanced by two commits since the handoff baseline: `2631d400`
  (PWN-BTAUDIO-FINAL, #135) and `8a9d0a1a` (PWN NFC FINAL, #129). Both are
  independent feature branches; they touch `services/nuxel-bridge/src/*`
  (`api.py`, `bridge.py`, `hw_providers.py`, `portal.py`), `pwa/.../settings`,
  the systemd units, and the v0.9.81→v0.9.90 version lockstep.
- Reconciled with a clean merge (`44d83f20`). No textual conflicts: git
  auto-merged `api.py`, `bridge.py`, `hw_providers.py`, `portal.py`,
  `settings/index.html`, `build-phone-rootfs-inside-fedora.sh`,
  `nuxel-deploy-live.py`, `verify-fedora-phone-rootfs.py`. Post-merge inspection
  confirms all GNSS machinery survived: `LocationSetSourcePolicy`, the
  `gnss_enabled`/`network_enabled`/`assistance_enabled` policy fields,
  `GnssProvider`, `location_source_policy.py` and the GeoClue source-config
  path are all present. `VERSION` resolves to `v0.9.90-beta`.
- Live handset re-verified (during the session the device rebooted: boot_id
  `52a20b70…` → `6f72858f…`; kernel `4.14.253-g73727632c863-dirty #13`):
  exactly one `/dev/ttyBCM` owner (`nuxel-ssp-bridge`, child of
  `nuxel-mcu-supervisor`), `nuxel-mcu/state.json` `firmware_loaded=true`
  (`"fresh firmware initialize_mcu ok"`), `owners/sensors.json` named
  `sensors`/`ssp-sensors` at pid 9842 (post-reboot), `nuxel-gnss-lhd.service`
  disabled and condition-gated behind
  `/run/nuxel/ssp-06_01/gnss-owner-authorized`.

### Hardware identity correction (root cause R1)

The GNSS receiver is **BCM47752KUB1G**, not BCM4773. Live `mcu_name` is
`BCM47752KUB1G`; the firmware AsicVersion `0x004775B0` decodes to `0x4775`
(BCM4775x family). The historical `BCM4773` string is the Samsung DT compatible
codename (`ssp,BCM4773`) and the legacy firmware basename
`bcm4773_sensorhub.patch`, not a second chip.

Corrected across `gnss_inventory.py`, `hw_providers.GnssProvider`,
`configs/nuxel/gnss/gnss.json`, `verified-firmware.json`, the systemd unit
description and the affected tests. New regression tests pin the identity and
the 47752/47755 firmware matching (47752 accepted as the correct family, 47755
still rejected as the wrong/larger device). No firmware-matching policy
loosening beyond the correct family; fail-closed behaviour and the legacy
vendor basename are preserved.

### Test results this session

| Test | Result |
|---|---|
| `make -C tools/s10plus/ssp-runtime OUT=/tmp/nuxel-ssp-helpers check` | PASS (all suites) |
| `make -C tools/s10plus/ssp-native OUT=/tmp/ssp-offline all check` | PASS (8+2+2+guard; 1 skipped: no live boot_id on host) |
| `pytest -q services/nuxel-orientation/tests` | 137 passed |
| `services/nuxel-gnss/tests` | 20 passed |
| `tests/a72/test_location_provider.py` + `test_location_source_policy.py` + `test_maps_location_integration.py` + `pwnage42000/test_gnss_provider.py` + `pwnage64000/test_gnss_completion.py` + `pwnage42000/test_mcu_shared_ownership.py` | 102 passed |
| Post-identity-fix: `pwnage42000/test_gnss_provider.py` + `pwnage64000/test_gnss_completion.py` + `services/nuxel-gnss/tests` + `a72` + `mcu_shared_ownership` | 63 passed |
| `pwnage64000/test_gnss_completion.py` (with new R1 regressions) | 12 passed |

### Exact remaining blockers (unchanged, now precisely pinned)

1. **Acquisition transaction bytes (A2).** `ProgramReceiverParameters`
   (0x54ade8) → `ProgramCommonParameters` (0x54b2c8, 0x1ec8 bytes) →
   `ProgramSearchParameters` (0x54d190) → `ProgramBinningSteps` (0x54d560)
   drive the ESW RPC encoder set.  When the harness runs the driver with the
   all-stub `GlMeSrdAsicConfigIfc`, it reaches 0x54d710 but produces **zero**
   `GlMeSrdTransaction::Add` calls — the serializers short-circuit because the
   config accessors return stub (zero/empty) values.  The serialized bytes are
   therefore **not** recoverable without modelling the real
   `GlMeSrdAsicConfig` object graph backed by `/etc/gnss/gps.xml` + NV
   (`FrqPlan=FRQ_PLAN_26MHZ_2PPM_49_152MHZ_300PPB`,
   `RfType=GL_RF_4755_BRCM_EXT_LNA`, `LPmode=false`, `EnableBeidou/Galileo=true`,
   `WarmStandbyTimeout1Seconds=10`).  Two serializers
   (`rf_set_frequency_plan`, `sat_init`) are already byte-exact verified; the
   remaining Tim/RM/JD/SAT/HRM serializers and the cross-state-machine ORDER
   remain unrecovered.  No acquisition command was sent.

2. **Measurement → absolute pseudorange (A2).** `MEIF_MEASUREMENT_MSG`
   handler (0x47ee28) confirmed to decode block types `0x2001/0x2002/0x2003`
   with constellation remap `wire_id>>13` and time scale `/1000` (ms) plus
   `2.0`/`0.125` scale factors; `MEIF_DATA_MSG` (0x47f6d0) is the ephemeris
   path.  The 0x2003 satellite record carries `time_integer`/`time_fraction`
   words (receiver-referenced, not absolute GPS week/TOW) and the compact
   17-bit residual is a phase delta, not an absolute range.  The receiver
   reference epoch (GPS week/TOW), satellite transmit time, integer code-phase
   ambiguity and the ephemeris decode are still unproduced, so no
   `NormalizedObservation` can be built and no solver fix claimed.

3. **Downstream** (native provider→GeoClue/portal, GPS Quick Setting real
   lifecycle, both Maps apps, Weather, network/GNSS-only, offline sky, three
   reboot modes) remain gated on 1 and 2.

### Not claimed

No receiver-originated fix exists. No synthetic frame, network coordinate,
test RINEX or fabricated position was substituted. No acquisition command was
sent to hardware. No second `/dev/ttyBCM` owner, no reset-on-read sysfs access,
no rail manipulation, no firmware/boot flash. The branch is not merged to
main and the version is not bumped.

## Session XVIII (2026-12-18) — relocated-vtable config construction breakthrough (Breakthrough A)

### Root cause of the Session XVII zero-`Add()` blocker — now fixed at the loader

The Session XVII handoff reported `ProgramReceiverParameters` reaches 0x54d710
but produces **zero** `GlMeSrdTransaction::Add()` calls because the
`GlMeSrdAsicConfigIfc` accessors were stubbed (zero/empty).  The exact
mechanical cause is now identified and removed:

- The matched DTK9 `gpsd` is a static PIE whose `.data.rel.ro` vtables and
  `.got` hold **R_AARCH64_RELATIVE** dynamic relocations (12,634 of them).
- The prior reference harness (`reference_harness.py`) loaded the image by
  copying PT_LOAD segments verbatim and **never applied those relocations**, so
  every vtable slot resolved to a zero placeholder.  That is why every real
  accessor/serializer short-circuited and the driver had to fall back to
  synthetic interface objects.

### What was implemented

- `tools/s10plus/ssp-runtime/gnss_elf_reloc.py` — relocation-aware PIE loader.
  Applies all `R_AARCH64_RELATIVE` relocations (and enumerates
  `R_AARCH64_GLOB_DAT` / `R_AARCH64_ABS64` / `R_AARCH64_JUMP_SLOT`) so the real
  `.data.rel.ro` vtables and `.got` pointers are populated.  Verified
  `GlMeSrdAsicConfigIfc` vtable slot 2 now resolves (was 0 before, is a mapped
  secondary-vtable pointer after).
- `tools/s10plus/ssp-runtime/asic_config_harness.py` — executes the *real*
  vendor configuration-construction path under AArch64 Unicorn with the
  relocated vtable graph (no synthetic stubs):
  - `GlMeSrdAsicConfig::GlMeSrdAsicConfig(unsigned)` — 0x4a6538
  - `GlMeSrdAsicConfig::SetRfType(GL_RF_TYPE)` — 0x4a6a38
  - `GlMeSrdAsicConfig::SetConfigParameters(const char*)` — 0x4a8c68 (the
    gps.xml parser)
  Handles the libc PLT leaves (`memcpy`/`memset`/`strlen`/`strcmp`/`strncmp`/
  `memcmp`/`strchr`/`strstr`/`strtoul`/`strtod`, `__stack_chk_fail`) and the
  GlDbgMath math/log wrappers required by the config arithmetic.
- `tools/s10plus/ssp-runtime/test_asic_config_harness.py` — 5 offline tests
  pinning: relocations fill the vtable (and the unrelocated image leaves it 0,
  the exact prior bug); the ctor runs and stores the real vtable; `SetRfType`
  stores the enum at offset +828; `SetConfigParameters` parses the recovered
  gps.xml without fault.

### Verified offline results this session

| Test | Result | Classification |
|---|---|---|
| `make -C tools/s10plus/ssp-runtime check` (incl. new config harness) | PASS (all suites) | HOST_TESTED |
| `make -C tools/s10plus/ssp-native all check` | PASS (8+2; 1 skip: no host boot_id) | HOST_TESTED |
| `services/nuxel-gnss/tests` | 20 passed | HOST_TESTED |
| `services/nuxel-orientation/tests` | 137 passed | HOST_TESTED |
| location/policy/maps/gnss-provider/completion/mcu-ownership pytest | 84 passed | HOST_TESTED |
| Real `GlMeSrdAsicConfig` ctor + `SetRfType` + gps.xml parse under Unicorn | executes, enum stored, parser runs | SOURCE_VERIFIED (offline) |

### Live handset state (2026-12-18)

- Reachable over ZeroTier; kernel `4.14.253-g73727632c863-dirty`; boot_id
  `a7e67882-ed88-43ad-a59f-65e1c900a817` (new boot since Session XVII).
- Exactly one `/dev/ttyBCM` + `/dev/bbd_sensor` owner:
  `nuxel-ssp-bridge` (pid 12469, child of supervisor, `--no-bringup`).
- `firmware_loaded=true` ("fresh firmware initialize_mcu ok").
- `nuxel-gnss-lhd.service` still `inactive`/`disabled` and condition-gated.
- **Authorization gate `/run/nuxel/ssp-06_01/gnss-owner-authorized` is ABSENT**
  (owner has not authorized hardware acquisition).  No acquisition command was
  sent; no hardware transaction attempted.

### Still blocked (unchanged, not claimed)

1. **Serializer payload values (Breakthrough A/B).** The config *object* now
   constructs correctly, but the remaining work is mapping the gps.xml values +
   NV defaults through each `GlMeSrdAsicConfigIfc` accessor into the concrete
   `rf_init_type` / `rf_rccal_type` / search / binning / TRM / JD / RM structs
   the `Program*` serializers consume, plus the cross-state-machine ORDER
   (`GlReqSm` / `GlMeSrdCtrlSm` / `GlMeSrdAcqMgrSm`).  Two serializers
   (`rf_set_frequency_plan`, `sat_init`) remain byte-exact verified; the full
   standalone acquisition transaction is not yet reproduced byte-for-byte.
2. **Hardware acquisition (Breakthrough C/D/E).** Gated on absent owner
   authorization + the phone being moved outdoors with open sky.  Measurement →
   absolute pseudorange/ephemeris reconstruction and the native SPP fix remain
   gated on real receiver observations.

No marker beyond the relocated-vtable breakthrough is emitted: BAM-A (config
graph resolved) is genuine at the *object-construction* level but the full
serializer → `Add()` byte stream is not yet reproduced, so BAM-A is NOT claimed
as complete.  Nothing was fabricated; no coordinate, ACK, measurement, or
receiver state was invented.


## Session XXIII correction and checkpoint (2026-12-18)

See `docs/hardware/gps/PWN-GNSS-TOTAL-BLOQQAHGEDDON-FINAL-ACCEPTANCE.md`
for the current acceptance ledger. The real receiver adapter address point is
0x791570; +0x78 is 0x476cdc (array-base accessor), not 0x476da8.
Fixing the overly broad math hook and executing rRxIfc lets the bounded
receiver-parameter slice complete with 271 Add records. Native search/binning
serializers match all 259 reference outputs; the ten-record native prefix now
also matches after fixing a missing byte. This does NOT verify full production
initialization, CNTIN, RF calibration, acquisition ordering or tracking needs.
The outdoor runner was preparation-only and has no acquisition loop; it now
fails explicitly even with authorization. No genuine measurements, navigation
data, absolute pseudoranges, handset fix, app acceptance or reboot qualification
were obtained. Earlier readiness and completion estimates are superseded by
these explicit gates. Next: initialized RF subtype/reference-clock and CNTIN
caller values, common serializers, full start/stop ordering and owner IPC loop.


## Session XXIV (2026-12-18)

Native 904-byte common and 52-byte band-noise serializers now match the
reference walk and differential encoder tests. Real settings construction and
bounded SetAsicParams execution distinguish 26 MHz reference clock from
49.152 MHz CNTIN; the former 49.152 MHz SetClockFrequency round trip was not
production propagation evidence. Full production RF/CNTIN wire/transaction
and live acquisition remain blocked. No new measurement, navigation, provider,
Maps, UI or reboot acceptance. See the Session XXIV section in
`docs/hardware/gps/PWN-GNSS-TOTAL-BLOQQAHGEDDON-FINAL-ACCEPTANCE.md`.


## Session XXVII checkpoint (2026-12-19)

Baseline local/remote/PR #127 HEAD verified as
`2bd6324c58e8c10da044b7608249c0d04f275f5c`. Existing untracked mission
notes preserved. `_drain_gnss_ipc` observes leases only;
`send_verified_meif` still refuses transmission. No transport implementation
or live acceptance is claimed by this checkpoint. The documented RPC/MEIF
envelope remains unresolved; the refusal gate is retained.

Runner now exposes reception-independent `--acquire`, retaining `--outdoor`
as a compatibility alias with identical behavior. Neither requires relocation.
The active plan uses the current indoor placement and distinguishes recorded
movement regression from physical verification. Runner regression: 7 passed
(`python3 -m pytest -q services/nuxel-gnss/tests/test_nuxel_gnss_runner.py`).
No handset mutation or deployment occurred; runtime and rollback state were
not revalidated. Next executable work: recover and independently validate the
version-request RPC/MEIF/TL envelope, implement correlated shared-owner IPC,
and exercise negative-response and firmware-generation tests before deployment.
All live GNSS, four-source, application and persistence gates remain unverified.
