# PWN GNSS — ME2PE / MEIF / GlPe protocol recovery (2026-12-15)

## Artifact provenance (owner-local, NOT in Git)

Recovered from the owner's Android 10 `G975FXXS9DTK9` `vendor.img`
(extracted from `AP_G975FXXS9DTK9.../vendor.img.lz4`, converted to
`vendor.raw.img` ext4, dumped with e2fsprogs `debugfs` 1.47.4).

Location: `~/nuxel-gnss-artifacts-DTK9/` (outside Git). The logged MANIFEST.txt checksum append failed; regenerate using the pinned offline verifier in the session 5 handoff.

| Path in vendor | Local name | SHA-256 |
|---|---|---|
| `/bin/hw/gpsd` | `gpsd` | `502447386fbf55b7174827d61bb8f5b32d53dcbddba860ab9c79b489e98133fd` |
| `/bin/hw/lhd` | `lhd` | `6362e80d1f2ae37c76dd5f468bf08abacb89e1c2d2b80976d5b1c3abbf761dfe` |
| `/lib64/libwrappergps.so` | `libwrappergps.so` | `4e36293323f50adab2605ac3d0fe9ccf2fc1392c25a0e7dc6601e149d79abc5f` |
| `/lib64/hw/gps.default.so` | `gps.default.so` | `ad6f904d89a514aa3ddb226d8fcb777382d3543f8efc9af04c3c69b89961641a` |
| `/lib64/hw/android.hardware.gnss@2.0-impl.so` | — | `24a87c0792ac6d686bd1b5b379af1fb0399802ae2dbccc0044e3486bef488960` |

`lhd` and `gpsd` hashes match the prior session's recorded
`6362e80d…` / `50244738…` exactly, so the artifacts are re-verified.

Both binaries are stripped aarch64 PIE; `gpsd` has no `.symtab`/`.strtab`.

## Stack identity

Broadcom **StarFlagtail** GLL release `477604404_456960`
(source paths embed this body ID), the proprietary BCM4775x GNSS stack.

Two daemons + Android HAL, connected by named-pipe IPC:

1. **`lhd`** (lhd2): owns the BBD transport (`/dev/ttyBCM`, `/dev/bbd_patch`,
   `/dev/bbd_control`, `/dev/bbd_sensor`), runs the firmware downloader
   (`firmware_downloader.cpp`, `rpc_engine.cpp`), and relays ME2PE RPCs to
   `gpsd`. Log strings: `ESW:READY`, `ESW:NOTREADY`, `ESW:CRASHED`,
   `FD_REQUEST_DOWNLOAD`, `FD_WAIT4DOWNLOAD_COMPLETE`,
   `Starting Scratch APP`, `Starting Service APP`,
   `GlLhdInterface::ME2PE RPC (%s, with seq %02X …)`.
2. **`gpsd`** (glw/gpsd): measurement engine (`GlMeSrd*`, gldinectrl) +
   position engine (`GlPe*`, glposeng) + Android GPS interface
   (`GpsInterfaceImpl.cpp`).

### Evidence of substantial host-side position calculation

The symbol and log evidence strongly supports raw per-satellite measurements over MEIF and host navigation computation in GlPe. It does not exclude other firmware modes providing general PVT. Strings are not a decoded wire contract. Host-side evidence:

- `glpe_meif/glpe_meif_impl_dec.cpp` — decode MEIF measurement messages
- `glpe_pex_encoder.cpp` — PEX (position output) encoder
- `glposeng/instance/glpe_msmtmgr.cpp`, `glposeng.cpp`
- `glpe_lsq` (`GlPeLsq`), `GlPeKFAltAsst` (Kalman), `GlPeFirstFix`,
  `GlPeFixStatus`, `GlPeGeoid`, `GlPeComputezrh`
- `GlPeMsmtMgr`, `GlPeHula`, `GlPeIntegers`, `GlPeSlowFilter`

## MEIF (Measurement Engine InterFace) message taxonomy

`strings gpsd` yields the full documented message-id *name* set (numeric ids
still require the codec switch disassembly; see "Open decode work" below):

```
MEIF_ACK_MSG            MEIF_AIDING_MSG           MEIF_ASIC_CFG_MSG
MEIF_ASIC_MSG           MEIF_CONFIG_GET_MSG       MEIF_CONFIG_SET_MSG
MEIF_CONFIG_VALUES_MSG  MEIF_CONTROL_MSG          MEIF_DAC_MSG
MEIF_DATA_AIDING_MSG    MEIF_DATA_MSG             MEIF_DEBUG_CONFIG_MSG
MEIF_DEBUG_MSG          MEIF_ERROR_MSG            MEIF_EVENT_REPORT_MSG
MEIF_LOGGING_MSG        MEIF_MEASUREMENT_MSG      MEIF_NACK_MSG
MEIF_PASS_THRU_MODE_MSG MEIF_PLATF_STATS_MSG      MEIF_PROPRIETARY_COMPACTMEAS
MEIF_PROPRIETARY_GLPP2  MEIF_PROPRIETARY_GPS_TIME_REPORT_MSG
MEIF_PROPRIETARY_HOST_ME_HB MEIF_PROPRIETARY_TIME_TRANSFER
MEIF_SENSOR_CONTROL_MSG MEIF_SENSOR_EVENT_REPORT_MSG MEIF_SENSOR_MEASUREMENT_MSG
MEIF_STATE_REPORT_MSG   MEIF_SW_UPLOAD_MSG        MEIF_TEST_REQUEST_MSG
MEIF_TEST_RESULT_MSG    MEIF_UNKNOWN_MSG
```

Reliable transport adds NACK reasons: `MEIF_NACK_CHECKSUM_ERROR`,
`MEIF_NACK_GARBAGE_RECEIVED`, `MEIF_NACK_ILLEGAL_LENGTH`,
`MEIF_NACK_UNEXPECTED_SERIAL`.

ME state set: `IDLE/OFF/ON/PASSTHROUGH/POWER_SAVE/SETUP/SHUTDOWN/SLEEP/TEST/RESET/ERROR/UNKNOWN`.

## ME2PE measurement contract (firmware -> host)

`ME2PE_NEW_MEAS` batch carries the sequence signature:
`ME2PESEQ %02x (GPSD seq err) (last seq) (chip rcvd seq)` plus
`m_bMeasRemaining(%c) m_usNumOfBatchedMeasToSend(%hu) Lms(%lu)`.

The per-satellite measurement DEBUG LOG fields (not a validated wire record) are:

```
SvId  RcvdST(ms)  Unc(ms)  Dpplr(ppb)  Unc(ppb)  SatAidFlags
```

Per-constellation epoch/time fields observed (each measured in its own frame):

```
GPS(Week:%hu TowS:%.9lf uncUs:%.3lf)
GLO(N4:%u Nt:%hu TodS:%.9lf uncUs:%.3lf)
BDS(Week:%hu TowS:%.9lf uncUs:%.3lf)
GAL(Week:%hu TowS:%.9lf uncUs:%.3lf)
UTC(%hu/%02u/%02u %02u:%02u:%012.9lf uncUs:%.3lf)
```

These strings suggest raw measurements and per-constellation epoch/time handling. Their field encodings, widths and actual contents must be recovered from the codec and independently verified; if the available path only supplies raw measurements, host navigation computation is required.

## Position solution contract (host -> application)

`gpsd` emits a position record (there both exist a debug trace form and the
PEX wire form):

```
#position(TimeStamp, Lat, Lon, Unc_maj, Unc_min, Orientation, Height, Height_unc[, Time to Fix])
```

with constellation/carrier helpers (`Gnss:%s SvId:%d`, `carrier_band`, and a
proprietary `$PGLOR` gpsd extension sentence for power/time/measurement/RPC
statistics). UI field names confirm standard `GPS_LOCATION_HAS_ACCURACY` /
`GPS_LOCATION_HAS_LAT_LONG` flags.

## Firmware download + ASIC init state machine (lhd)

Static inspection (`tools/s10plus/ssp-runtime/inspect_lhd_init.py`, run against
the re-extracted hash-matched `lhd`) maps the downloader dispatch:

```
FD_REQUEST_DOWNLOAD       FD_WAIT4AUTOBAUD         FD_SENT_AUTOBAUD
FD_GOT_SYNC               FD_TIMEOUT_SYNC          FD_GOT_SYNC_INIT
FD_WAIT4VERSION_INIT      FD_GOT_VERSION_INIT      FD_ROMRESET
FD_WAIT4DOWNLOAD_START    FD_WAIT4DOWNLOAD_COMPLETE FD_WAIT4APP
FD_GOT_SYNC_CONFIRM       FD_WAIT4VERSION_CONFIRM  FD_GOT_VERSION_CONFIRM
```

ASIC/ME init mirrors it in gpsd (`GlMeSrdAsicinit`):
`bri_startup_asic -> bri_wait4asic_ready -> bri_wait4patchload ->
bri_wait4version -> meif_wait4passthrough / esw_wait4version`.

Patch loader record tags `F0..F5` (LE16 length framing), the F1 record is
`LE32 destination + data bytes`, and the downloader RPC ids previously mapped
are `GetVersion=0`, version-returning=3, `MemoryWrite=5`, `StartScratch=46`,
`ServiceStart=55`. Post-start acceptance compares ASIC to `0x4775b0`.

## Open decode work (remaining, not guessed)

The exact numeric MEIF message ids (the `.text` `SetInputPacket` switch values
observed include `0x8001/0x8002/0x8004/0x8100/0x8101/0x8102/0x81a2` as a
secondary range) and the byte-level MEIF measurement struct still need
disassembly-driven recovery before any native decoder can be written. This is
blocked on no hardware trial; the binaries alone allow static recovery, which
is the next safe step.

## Non-goals / constraints

- Do not attach generic gpsd to the binary `/dev/ttyBCM` (proprietary BBD).
- Do not run the Android runtime or HAL in production.
- `lhd`/`gpsd` are used for offline static analysis and isolated emulation only.

## Evidence qualification and next action

Investigate `GlReqSm::on_chip_positioning` call sites (observed geofence context) and genuine general-navigation PVT availability before committing to a full host engine. The printed #position record is a debug format, not a proven PEX wire format. See [session 5 execution gates](PWN-GNSS-SESSION5-EXECUTION.md).
