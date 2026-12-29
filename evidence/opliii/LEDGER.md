# OPERATION LIII — EVIDENCE LEDGER (opliii)

Incremental ledger per §18. Newest section first within each run block.

## State reconciliation — 2026-12-24 ~03:32 CET

- Worktree `~/x/nuxel-pwn-gnss-final`, branch `cs/pwn-gnss-final`.
- HEAD `f622497e` == `origin/cs/pwn-gnss-final` (verified).
- Uncommitted, preserved: owner's `pwn-gps.md`; raw-BRI code changes
  (bridge `kind:"raw"`, transport `request_raw`, bridge tests 70 passed);
  experiment scripts `.tmp-opli/e11..e19*.py`.
- Handset LIVE: SM-G975F/beyond2lte, boot_id `1bef27f4-7082-432f-bf22-0ccf4bd46220`,
  kernel 4.14.253, no reboot this session. Load ~13 (ISP agent active; coordinate
  disruptive ops). SSH transient drops — retry.
- Services: `nuxel-ssp-bridge` active, `nuxel-orientationd` active,
  `nuxel-gnss-lhd` inactive. Sensors/MCU healthy at reconciliation.
- Deployed hashes == working tree (no drift):
  - `/usr/libexec/nuxel/nuxel-ssp-bridge` md5 `88a3cb026a22a92c97c4c4a21dbdc52e`
  - `/usr/lib/nuxel/nuxel-gnss/nuxel_gnss_transport.py` md5 `bf3c95064a2ee0f4b7779eb47e1c03f0`
  - `/usr/lib/nuxel/nuxel-gnss/nuxel_bbd_tl.py` md5 `8f9132199b418fa38bc30312ba21c042`
- Current generation: `1bef27f4-…:2:1798076654.3275902` (fresh, post-e19 bridge
  restart; unseeded). Generation = `boot_id:serial:updated_at`; changes on bridge
  restart (~51–60 s flash). Backups: `/var/backups/nuxel/opliii-20261223-230555/`.

## Last successful physical transitions (chronological)

1. CONTROL SETUP(1), pre-seed, fresh gen → provisional MEIF ACK (msg 0) +
   STATE_REPORT (current state SETUP). [e10]
2. CONTROL PASSTHROUGH(10), pre-seed → no MEIF ACK/report ("init response
   timeout"), BUT genuine ASIC-side activity: peer_rx 0→4 packets (+52 B) and one
   unsolicited `040400000000` (RPC-4-shaped) rx record; app ALIVE after. [e17]
3. Seed combo A raw frame (RPC-6×3 + ServiceStart 0x142EF + RPC-2(ffff), one TL
   frame seq=3 flags=0, payload 68 B) → app ALIVE through 30 s instrumented
   window; first durable seeded state. [e19]
4. Order variant B (ServiceStart frame then RPC-6×3 frame 5 s later) → ALIVE,
   zero unsolicited rx. [e19]

## First unresolved transitions / blockers

- SETUP→IDLE: ERROR `0x8000` "GPS BB not responding -- ERR" from
  `GlMe_PeIfImpl::CommunicationBreakdown` (RAM image 0x8146e0). Pre-seed. [e10]
- Post-seed CONTROL (msg id 3, SETUP/IDLE): complete silence — "init response
  timeout", no ACK, no STATE_REPORT, app alive. Differs from pre-seed behavior. [e19]

## Experiment results (opli session, fresh generations unless noted)

- **E-opli-16**: blob89 verbatim raw (89 B incl autobaud) → zero sync replies;
  peer_rx 3→5; rx `040400000000`; MEIF app DEAD ~15 s later, silent.
- **E-opli-17**: CONTROL PASSTHROUGH(10) → peer_rx +4/+52 B, unsolicited RPC-4-shaped
  rx, app ALIVE; blob89 via tunnel → DEAD ~7 s (ServiceStart 0x1491B).
- **E-opli-18** (death-timestamping, 2 s polls): RPC-6×3 alone → ALIVE;
  ServiceStart 0x1491B alone → DEAD ~5–15 s silent; blob89 verbatim → DEAD ~5 s.
  ⇒ RPC-6 writes inert; **ServiceStart id 0x1491B is the killer**.
- **E-opli-19**: combo A + order variant B ALIVE (above). Post-seed CONTROL
  IDLE(4)/SETUP(1) silent timeout. RPC-30 nav probe `rpc(30, 2c01+8×00)` — u16
  prefix declares 300, only 8 bytes follow → **NEW assert rpc_engine.cpp:222**
  (args 0,0,0x8FAE78), ×9 storm ~8 s → app DEAD. Gen unchanged.
- **E-opli-13** (re-read): RPC-52×14 as individual records in one raw frame
  (payload 56 B) → two unsolicited `040400000000` rx, then storm of 47-byte
  RPC-24 asserts: **patch_transport_mgr.cpp:232**, args line=232? decoded as
  arg2=56 (=payload len), arg3=2, arg4=0x904E00 (heap ptr) → app DEAD.

- **E-opli-20** (gen …:2:1798076654): SETUP(1) → NO MEIF ACK ("init response timeout",
  state_reports=[]); peer_rx 3/42→6/76 (+3/+34 B). request_init(meif_msg_id=0x8002,
  combo-68 RPC-style bytes) → bridge-side reject "init wire_hex is not a complete record
  stream" (needs 3-byte Add headers, NOT RPC records); nothing sent. IDLE(4): peer_rx
  +15/+347 B burst, no wire response, app alive. ON(5): timeout + unsolicited
  `040400000000` rx record. App alive through 45 s window.
- **E-opli-21** (gen …:2:1798081837, fresh): P1 NVRAM word-7 pike_full via request_nvram →
  "nvram response timeout", peer_rx 3→3/42 ZERO SSI activity (ASIC never answered NVRAM read).
  P2 SETUP(1) → peer_rx +6/+64 B, no ACK. P3 JD init: wire = records_to_wire(verified_jd_records())
  = 110 B, ten byte-exact JD Add records (first header `08 04 02` matches vendor capture); MEIF
  frame = single RPC-30 chunk 132 B → "init response timeout", peer_rx unchanged (+0/+0) — silent
  drop at vtable+0x118 gate/checksum path. P4: ALIVE ~45 s (13 polls). P5 IDLE(4): peer_rx
  +20/+274 B, no wire reply, alive; ON(5): peer_rx +12/+141 B + unsolicited `040400000000` ~10 s
  later. Final health OK (dt 7 ms).

## Contract corrections established this session

- e9's RPC-30 payload was blob148 verbatim inside `rpc(30, u16LE(148)+blob148)`.
  As an MEIF frame the parser reads msg_id=0x0c06, declared length 0xf058=61528 →
  incremental parser waits forever for 61528 bytes → **MEIF input path wedged**.
  This explains e9's post-RPC-30 control silence without any assert. NOT a
  successful pass-through; garbage frame.
- RPC-30 wire contract (proven by e19 assert + e9 no-assert): record data =
  `[u16 LE len][exactly len bytes]`; mismatch → rpc_engine.cpp:222 assert → death.
- MEIF stack (nuxel_meif_8002.py, matched vendor):
  - inner: `e0 00 | pseq u8 | [etype u8][eid u8] | Add wire | crc8 | e0 01` (0xe0-stuffed)
  - envelope: `u16 msg_id | u16 length | u16 next_meif | u16 declared | inner | pad | u16 checksum`
    msg ids: 0x8002 PASS_THRU_MODE, 0x0003 CONTROL, 0x000c DATA, 0x0014 ASIC_CFG, 0x8004 DAC.
  - WrapPacketAndSend: `a5 93 | a5-stuffed envelope | a5 68`.
  - control frame capture: `a593 0300 0800 0300 0a00 1800 a568` (serial=3, PASSTHROUGH).
  - init path chunks envelope into ≤1000-byte RPC-30 records (`RPC_NAVIGATION_REQUEST=30`,
    "IRpcNavigationRequest_Data AP→MCU GNSS"), each record `[u16 len][chunk]`, reliable
    framing with per-chunk ACK progression (lhd 0x36068 loop).
- Prior-session finding: physical receiver answered **0x8002 envelope in RESET with
  ERROR 0x1007** → MEIF data dispatch reachable; 0x8002 in SETUP never tested.

## MEIF msg-id dispatch catalog (decoded from RAM image, dispatcher ~0x813100–0x813340)

PeIf SetInputPacket/SetPe2MePacket region reads u16 msg_id at [r5]:

| id | handler / log | notes |
|----|---------------|-------|
| 3 | vtable+**0xf0** = CONTROL | works pre-seed (provisional ACK + STATE_REPORT, e10) |
| 6 | vtable+**0xf4**, "MEIF_CONFIG_SET_MSG" | untested channel |
| 7 | "MEIF_CONFIG_GET_MSG" | untested diagnostic channel |
| 9 | "A_AIDING_MSG - ignored" | — |
| 0xa (10) | branch 0x813230 | string uncaptured |
| 0xe (14) | vtable+**0x104**, "MEIF_TEST_REQUEST_MSG" | untested |
| 0x10 (16) | vtable+**0x108**, **"MEIF_SW_UPLOAD_MSG"** (@0x8133e1) | ESW/meas-engine upload path — the route to load the measurement engine into BCM47752 |
| 0x11 (17) | log-only branch | — |
| 0x17 (23) | helper 0x81f0fe | — |
| 0x8000 | vtable+**0x144**, "MEIF_LOGGING_MSG" | — |
| 0x8002 | gate `bl 0x813654` → log "MEIF_PASS_THRU_MODE_MSG" → **vtable+0x118 via tail-thunk 0x81365a** (real processing slot, same as SM error path) → status check `bl 0x81364e`; nonzero → error log type 0x4b w/ operands [r4+8],[r4+4] | silent gate/checksum drop = e21's zero-activity JD frame |
| 0x8004 | helper 0x81f09c, "MEIF_DAC_MSG" | — |

Second dispatcher variant ~0x813112: id 3 (with [r5+6]==4 check), 6, **0x8002** (vtable[+0xe4]
slot +0x64), **0x8005** (slot +0x68) — msg id 0x8005 exists.

Wire RPC namespace behavior (physical):
- RPC-1 health → RPC-4 `00000000` in 5–22 ms is **firmware-local** (health probes do NOT move
  peer_rx counters). ⇒ post-ON unsolicited `040400000000` coinciding with +12/+141 B peer_rx is
  likely **ASIC-originated = genuine baseband response evidence** (partial BAM A).
- MEIF control transitions DO drive SSI traffic: SETUP +6 pkts, IDLE +20 pkts, ON +12 pkts — but
  no correlated wire responses reach the client.

## Falsified hypotheses (do not re-run)

- "Chip unpowered" — GPS_PWR_EN rail (GPIO 145) already `out hi` at runtime
  (`nuxel_mcu_owner.py` manages it); true power-cycle echo 0→1 still unrun.
- "SETUP-first helps IDLE" [e14].
- "RPC-6 priming before RPC-52 helps" [e13].
- blob89-as-fix (SS id 0x1491B kills) [e16/e18].
- RPC-52×14 as individual raw records → patch_transport_mgr timeout death [e13].

## Next justified experiment — E-opli-22 (ON-stick passive capture)

Fresh gen (bridge restart): health → SETUP(1) → ON(5) → **passive 60–90 s**: collect ALL
unsolicited rx files, peer_rx growth trend, wide-window health probes (wait=8) watching for
RPC-4 content changes / delayed records. Then IDLE(4), passive 30 s. Decision: if ASIC emits a
measurement/version stream → first-light territory; if single record then silence → meas engine
not loaded → pursue MEIF_SW_UPLOAD_MSG (id 0x10) via gpsd patch-loader contract recovery.

Follow-ups queued:
- **E-opli-23**: recover ESW block-download wire form from gpsd (`GlMeSrdAsicInitPatchLoader`,
  `Bri_EswLoadBlockAndRequestCrc`, segment/bank/CRC machinery; depot string esw3_dev:4775_B0)
  and send via MEIF envelope msg_id=0x0010 through the RPC-30 chunk path.
- JD 0x8002 silent drop: firmware-side MEIF serial counter persists across bridge restarts →
  possible serial desync; try meif_sequence continuation; audit CheckMsgChecksum @0x815a81.
- NVRAM zero-activity: verify first chunk actually transmitted; or NVRAM read requires awake ASIC.
- Power-cycle test unrun: echo 0→1 on GPS_PWR_EN under live bridge.
- MEIF_CONFIG_GET (id 7) / CONFIG_SET (id 6) single justified probes; id 0xe TEST_REQUEST; 0x8005.

## Mandatory acceptance status

- **BAM A** (genuine baseband response + operational state): IN PROGRESS — durable seeded
  state achieved; ASIC-side async emissions observed (`040400000000`, peer_rx deltas under
  PASSTHROUGH and post-ON); health RPC proven firmware-local ⇒ post-ON emission is likely
  ASIC-originated (partial BAM A); no confirmed BB response/operational state yet.
- **BAM B–E**: unproven (receiver acceptance, init completion, satellite first
  light, autonomous fix).
- Downstream (provider/GeoClue/Flatpak, Maps×3, Settings/QuickSettings, privacy
  matrix, reboot persistence, packaging): unproven.

## Open RE tasks

- RAM image RPC dispatch table not located (no string xrefs to rpc_engine.cpp /
  patch_transport_mgr.cpp; assert arg4 pointers 0x8FAE78/0x904E00 outside image).
- Resolve vtable objects behind MEIF SM indirect calls (vtable+0x8c/+0xe8/+0x118).
- Post-seed CONTROL silence mechanism (ServiceStart → ASIC-owned mode?).

## Session 2026-12-24 (early) — e22/e23/e24 results + MEIF receive-path RE recovery

### State at session start
- HEAD `f622497e` == origin. Handset LIVE, boot_id `1bef27f4-…`, load ~13 (ISP agent).
- Generation at e24 close: `1bef27f4-…:2:1798087659.661165` (created by e23 bridge restart;
  e24 ran ON this gen without restarting). Deployed hashes unchanged (bridge `88a3cb02…`,
  transport `bf3c9506…`, bbd_tl `8f913219…`).

### E-opli-22 (gen …:2:1798085755, fresh via bridge restart) — ON-stick passive capture
- SETUP(1), ON(5): peer_rx deltas unmeasurable (stale dmesg reads post-restart).
- **ON-stick: genuine periodic ASIC-originated emission** — unsolicited rx record
  `040400000000` (6 B, RPC-4-shaped) every ~3 polls (~30 s); peer_rx trend +6 pkts/+72 B per
  cycle (7/86 → 13/158 → 19/230). IDLE(4): timeout, no burst. post_idle: +5/+58 B then stable.
- App ALIVE throughout. ⇒ health RPC-1→RPC-4 is firmware-local; post-ON emission is
  **ASIC-originated = partial BAM A**. No measurement/version stream ⇒ meas engine NOT loaded.

### E-opli-23 (gen …:2:1798087659) — channel probes; DIED at P3
- SETUP(1)/ON(5) on this gen: ZERO peer_rx delta, no ACK — MCU state persisted from e22's
  ON-stick ⇒ same-state shortcut (SM @0x81c3ca) no-ops. **Falsified: "fresh generation = fresh
  MEIF state"** (MCU never reboots; only CONTROL RESET(0) or power cycle resets it).
- Crash cause: `request_init(meif_msg_id=7, wire=b"")` → TransportError("init wire bytes
  required"). Contract: msg_id≠3 requires NON-EMPTY wire.

### E-opli-24 (same gen …:2:1798087659, NO bridge restart) — RESET + channels; app alive
- P1 CONTROL RESET(0): timeout, no ACK/STATE_REPORT; peer_rx 5/62 → 8/96 (+3/+34 B).
- P2 SETUP(1) after reset: timeout, **peer_rx unchanged (8/96)** — either RESET didn't take or
  SETUP-from-reset-state is wire-silent.
- P3 CONFIG_GET(7) zero-len wire `000000`: timeout, no delta.
- P3b CONFIG_GET(7) JD wire (110 B): timeout; peer_rx 8/96 → 11/126 (+3/+30 B in ~10 s window —
  ambiguous vs heartbeat/probe accumulation).
- P4 CONFIG_SET(6) JD 110 B: timeout, zero delta (11/126 stable).
- P5 SW_UPLOAD(0x10) Add-framed BRI startup 128 B (rpc6×3 `0c 06 0c` + rpc55(0x2E sub) `13 17 2e`
  + rpc2(ffff) `02 02 00` + rpc52×14 rows): timeout, zero delta.
- P6 passive: heartbeat `040400000000` rx records continue (~30 s period); peer_rx 11/126 →
  15/170 then stable; app alive all polls.
- P7 IDLE(4): timeout but **peer_rx 15/170 → 28/325 (+13/+155 B)** — IDLE drives SSI traffic even
  from ON state; post-idle polls alive; final_health OK (dt 20 ms). DONE died=None.

### MEIF receive-path RE recovery (ram_image @0x800000, fresh capstone disasm)
1. **Frame demux @0x812d2c**: `a5 93 … a5 68` unstuffing; per-slot state at obj+0x1521, length
   counter u16 at obj+0x1522 (cap 0x600); payload buffer at **obj+0xf21**; terminator triggers
   parse @0x812e3c(obj, buf, len). Matches our OUTER layer exactly.
2. **Parse @0x812e3c**: requires len ≥ 8; vtable+**0xd8**(buf,len) decode/checksum → status r7;
   vtable+**0xd4** extraction; id-3 subcommand: [r5+6]==0xa / ==0xb special (sb/r6 flags);
   id==0x10 → notice via 0x8148d4; [obj+4]==9 && id==0x10 → cat-0x4c log.
3. **Serial protocol**: obj+0xf18 = {u8 active flag, u16 expected_serial}. First frame seeds
   expected = ((next_meif+0xFF)<<8); thereafter match requires **(expected_hi+1) == frame_lo**
   where frame_lo = envelope +4 u16 (next_meif) low byte; on match merge lo into expected.
   Mismatch → duplicate path comparing cached last-frame at obj+0x1782 {msg_id, len-2, status}
   → vtable+0x10c repeat handling. **Constant seq per session passes** (lo byte stable); our
   e24 used seq=0 everywhere ⇒ serial OK for control; data frames all carried next_meif=0x0001.
4. **Dispatch gate**: frame cached + dispatched ONLY when **obj+8 != NULL**; else silent end after
   serial tracking. Dispatch: id ∈ [0x8100..0x81FF] → table handler via *(obj+0x1550+idx*4) chain,
   vtable+**0x40**(obj?, frame, payload=r5+6, len-6); **id 0x818e special post-call 0x81f0fc**.
   Else default → dispatcher variants with (r4=obj, r5=frame, r8=len-2) via trampoline 0x813676.
5. **Dispatcher selector**: `[obj+4]==0xa` → variant 1 @0x813112: id 3 gated **[r5+6]==4 (IDLE only)**
   → vtable+0xe4 single-arg call; id 6 → +0xf4 CONFIG_SET; id 0x8002 → slot chain vptr+0xe4+0x64;
   id 0x8005 → +0x68 slot; **everything else = log-only dead channel**. Otherwise variant 2 @0x81315e:
   full catalog (3→+0xf0, 6→+0xf4, 7→+0xf8, 9→+0xfc AIDING, 0xa log "DATA_AIDING ignored",
   0xe→+0x104 TEST_REQUEST, 0x10→+0x108 SW_UPLOAD, 0x11 log SENSOR_CONTROL dead, 0x17 helper
   0x81f0fe, 0x8000→+0x144 LOGGING, 0x8002 → thunk +0x118 + status check, 0x8004 helper 0x81f09c).
   **If variant 1 is active ([obj+4]==0xa), ids 7/0x10 are dead** — candidate explanation for e24.
6. **Per-message lifecycle**: optional cat-0x97 log (name strings inline @0x8134c3+: "Passthrough",
   MEIF_CONFIG_SET_MSG, MEIF_CONFIG_GET_MSG, MEIF_AIDING_MSG, DATA_AIDING ignored, TEST_REQUEST,
   SW_UPLOAD, LOGGING, PASS_THRU_MODE, DAC, SENSOR_CONTROL, ONCHIP_CONFIG, "default msg") →
   slot handler (obj, frame, len-2) → tail: known-id blocks skip +0x118 thunk; unknown/default and
   0x8002 call **vtable+0x118(obj, status r7, msg_id, 0)** via thunk @0x81365a → optional log →
   `bl 0x812a5c` pump-next → return.
7. **0x8002 failure string**: "Must be in passthrough mode to send passthrough packets stat %d,
   tran %d" (@0x813594) — data messages require PASSTHROUGH MEIF state; status check cat 0x4b via
   `bl 0x81364e`, error operands [obj+8],[obj+4]. e24 never tried CONTROL PASSTHROUGH(10).
8. State catalog confirmed: RESET=0 SETUP=1 OFF=2 SLEEP=3 IDLE=4 ON=5 POWER_SAVE=6 TEST=7
   SHUTDOWN=8 ERROR=9 **PASSTHROUGH=10**.

### gpsd-side contracts recovered (prior session, consolidated)
- Bri_EswLoadBlockAndRequestCrc @0x48ae00: per block (≤0x3FC): 8-B BRI header
  `FE | ((size+3)>>2)-1 | FD 4C | addr u32 LE` via Bri_SendAsicData; data chunks ≤0x800; then
  single-byte CRC request `FC`; counter [obj+0x308]++. Variant arg3≠0: header `FE FC 4C 00` + addr.
- Bri_SendAsicData @0x48e330 = 0xe0 stuffer (0xe0→e0 02; [obj+0x2e0]→e0 03; [obj+0x2e1]→e0 04) →
  transport write via vtable+**0x28** of [obj+0x88]; byte counter [obj+0x304].
- PatchLoader type-3 resolver (4775_B0 first): base ASIC load addr **[obj+0x4c]=0x5FFF0**,
  **12 segments** ([obj+0x58], validity >3 else error log 0xf4), data ptr [obj+0x50] selected by
  flag bit0 ([obj+0x1a7]) → rodata 0x1abfc4 / 0x1abfa0. Block size = min(total−offset, u16[obj+0x24])
  with 4-align quirk. **OPEN: actual ESW byte source** (rodata @0x1abfc4 = descriptor-ish
  {u32:0,3,1} + ~20×0x0000D047 + 0x80A7FCD5 Thumb ptr; not an obvious blob).
- InitializeAsic chain syms: InitializeAsic 0x48764c · LoadAsicEswFw 0x4876f0 · Bri_RequestNvRamWord7
  0x4878d8 · bri_startup_asic 0x488368 · bri_wait4flowcontrol/version/bri/asic_ready/patchload/
  retentionCheck/patchblockload · Bri_ProgramSw/HwFlowControl · Bri_GetOutOfLegacy 0x489b08 ·
  esw_wait4version/initasic · ProgramRfFrequencyPlanPike 0x48d33c · Bri_SendAsicData 0x48e330.

### E-opli-25 (IN FLIGHT at ledger write): POWER-CYCLE fresh state + full matrix
Rail toggle GPS_PWR_EN 1→0 (2.5 s) →1 under live bridge = truly fresh MCU obj+4/obj+8/serial.
Sequence: pre-health+sensors → power cycle → health recovery loop (≤150 s, one bridge-restart
fallback) → RESET(0) → SETUP(1) [expect ACK+STATE_REPORT] → **PASSTHROUGH(10)** → CONFIG_GET(7)
seq0/seq1/zero-wire → SW_UPLOAD(0x10) Add-framed + raw FE/FD4C/addr@0x5FFF0/FC block →
TEST_REQUEST(0xe) → AIDING(9) → ON(5) passive 45 s → IDLE(4) passive 20 s → final health+sensors.
RPC-24 assertion or sensor loss ⇒ stop traffic + recover. Results: `/var/lib/nuxel/evidence/opli/e25-*`.

## Session 2026-12-24 (late morning) — e25/e26/e27 + RESET poisoning root cause

### E-opli-25 (power cycle, bridge NOT restarted): MCU fresh, bridge serial stale
- Rail toggle GPS_PWR_EN 1→0(2.5s)→1: MCU rebooted, bridge re-handshaked <14 s, gen unchanged.
- Fresh-MCU matrix mostly SILENT: RESET/SETUP zero peer_rx delta; PASSTHROUGH +5/+54 B only
  control state driving SSI traffic; CONFIG_GET/SET/SW_UPLOAD/Add-framed/TEST/AIDING silent;
  ON passive heartbeats only (~30 s bursts); IDLE zero delta. App healthy throughout.

### E-opli-26 (DOUBLE-FRESH: power cycle + bridge restart): still silent at RPC-31 level
- All control transitions timed out with ZERO correlated RPC-31 replies, zero state_reports.
- MCU still produced TL ACK-class traffic: PASSTHROUGH(10) +6 pkt/+72 B, SW_UPLOAD Add-framed
  +3/+30 B, AIDING +3/+30 B; IDLE +9/+108 over heartbeat baseline (attributable to bursty
  heartbeats). RPC-1 probes answered RPC-4 throughout. Falsified: bridge MEIF RX serial desync
  as sole cause — double-fresh did NOT restore control replies.

### MCU receive-path RE completion (ram_image @0x800000, fresh capstone THUMB)
- Serial protocol @0x812f72: obj+0xf18={u8 flag,u16 expected@0xf1a}. First frame (flag==0&&r6==0)
  seeds expected=((frame_u16_at_+4)+0xFF)<<8; match requires ((expected>>8)+1)&0xFF == frame lo
  byte; on match merge lo into expected hi. Incrementing wire serials chain correctly.
- Dispatch gate @0x812fae: obj+8 != 0 required (obj+8 = CURRENT SM STATE, not a pointer).
  Cache frame at obj+0x1782 {msg_id,len-2,rx-lo}; T=*obj+0x1550; T->vtable[0x94](obj,frame)
  nonzero => log-only discard. Zero => dispatch: id in [0x8100..0x81FF] chain via T->vtable[0x40];
  else variant selector on obj+4 (==0xa variant 1 restricted; ==0 default variant 2 full catalog).
- CONTROL handler P+0xf0=0x81c165 decoded:
  * current=obj+8; **current==0 => SILENT TAIL (no ACK, no report)**.
  * requested==0 (RESET) => RESET path @0x81c1d4: log cat 0xe, per-state log TBB, then COMMIT
    obj+8:=requested @0x81c2f2, notify T=*obj+0x1550 via vtable[0x24](T,requested), RESET tail:
    vtable[0x7c](T,0)/vtable[0x28](T,0), obj+0x1780 byte branch, bl 0x81edd8, P+0x150(obj,0,5).
  * requested==current => same-state shortcut => silent tail.
  * else transition check bl 0x81ef82 -> completion vtable[0x118](obj,0x1001,0xffff,requested,str);
    IDLE-current branch @0x81c470: T->vtable[0x8c](T,&detail,&status) = THE BASEBAND TRANSACTION;
    status==0 => MEIF error 0x8006 static path via completion; converge vtable[0xe8].
- **ROOT CAUSE of e25/e26 silence: RESET(0) sent first commits obj+8:=0; every later control
  frame then hits the current==0 silent gate. e10 never sent RESET — straight SETUP worked.**

### E-opli-27 (double-fresh, NO RESET, e10 exact replay + continuation): MEIF ALIVE
Gen `...:2:1798100098`. Sequence and wire evidence:
- RPC-28 payload \x01: no reply (same as e10 — incidental).
- SETUP(1) serial 0 => RPC-31 STATE_REPORT {current=1 SETUP, requested=1, rx_serial=1}
  frame `a593 0400 1400 0100 0100 0100 ... 1b00 a568`. **First genuine MEIF app reply since e10.**
- IDLE(4) serial 1 => RPC-31 ERROR msg 2 code 0x8000, ASCII "GPS BB not responding -- ERR"
  (rpc31_len=54, rx_serial=258=0x0102) + follow-up STATE_REPORT {cur=1 SETUP, req=9 ERROR}
  serial 0x0103. **Baseband transaction attempted on IDLE and timed out; failure invalidates
  state toward ERROR.** This is BAM A's blocker in purest form.
- PASSTHROUGH(10) serial 2 => msg-0 ACK `a593 0000 0600 0402 0c00` + STATE_REPORT {cur=0 RESET,
  req=10} serial 1. peer_rx counter DROPPED (40,466)->(12,285) across this window — MCU-side
  BBD/transport state reset accompanied the IDLE failure path.
- ON(5) serial 3 => NACK msg 1 reason 0 "unexpected serial" code 0x0300 rx_serial=2 detail=3.
- idle-again serial (bridge resync stuck at low byte 0) => NACK reason 0 detail 0 rx_serial=3.
- **Serial regime finding: increments 0->1->2 accepted; 3 rejected with MCU app counter at 2.**
  Bridge resync formula chip_rcvd_seq=(rx_serial>>8)&0xFF yields 0 for these small u16 serials,
  pinning bridge TX serials at 0/1 while the MCU expects continuation — persistent NACK loop.
- Passive 60 s: heartbeats only (`040400000000`), no measurement stream (ASIC not initialized).
- Final health OK, sensors healthy, zero RPC-24 asserts, zero MCU resets beyond the failure-path one.

### Falsified this session
- "Bridge MEIF RX serial desync causes control silence" (e26 double-fresh still silent).
- "RPC-28 start is required for MEIF replies" (e27 SETUP worked; RPC-28 itself got no reply —
  the real discriminator was NOT sending RESET(0) first).
- "Constant-seq data frames dispatch fine on fresh MCU" (e25: all silent — RESET poisoning).

### Next justified experiment: E-opli-28
Double-fresh recipe (proven by e27): power cycle -> recovery -> bridge restart -> serial-bearing gen.
Then in LIVE SETUP state (no RESET!): SETUP(1) confirm; data channels CONFIG_GET(7) JD wire,
SW_UPLOAD(0x10) Add-framed BRI startup + ESW block RpcRecord(6,0x0C,stuffed FE/FD4C/addr@0x5FFF0/FC),
AIDING(9); then IDLE(4) to test whether primed ASIC makes the BB respond instead of 0x8000;
map accepted-serial regime across NACKs (bridge natural resync); passive listen for measurements.
