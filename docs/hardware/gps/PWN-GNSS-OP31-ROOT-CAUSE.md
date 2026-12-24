# Operation XXXI — Definitive Root-Cause Analysis (2026-12-19)

## Live baseline (verified this session)
- Kernel `4.14.253-g73727632c863-dirty #17`, boot `a32a8f0f`, CMA256.
- MCU firmware loaded (WHOAMI 0x55, serial 2), bridge single owner, sensors live.
- Kernel RX demux LIVE: `peer_rx_packets=2 peer_rx_bytes=20 peer_rx_dropped=0`.
- SPI `tx=123072 rx=0`. `rx` counts MCU-initiated standalone SPI transfers.
- Bridge: `gnss_requests=2 gnss_rx_packets=2 gnss_rx_rpcs=0 last_rx_rpc=null`;
  `recent_packets` = 2x pure transport ACKs (payload_size=0).

## Decisive finding: RPC-30/31 application responds with ACK only
The GNSS application (MEIF 0x8002 responder) is NOT answering because it has
NEVER been initialized. The bridge sends a bare `gcm_get_version` (RPC-30) with
no preceding receiver initialization. The sensor-hub firmware ACKs transport
reliably (hence the 2 ACK packets), but the uninitialized GNSS app emits no
RPC-30/31 application payload.

## Disproved hypotheses (with evidence)
1. "RX demux drops replies" -> FALSE. Patch live; 2 packets reached peer intact.
2. "Serializer wrong" -> FALSE. test_version_wire proves version_request ==
   reference lhd RpcTxNavigationEncoder byte-for-byte.
3. "GPSD:CORE_ON starts GNSS app" -> FALSE. Kernel bbd.c/ssp_bbd.c:
   CORE_ON only sets `IsGpsWorking` (debug/status flag); no MCU command.
4. "ESW:READY starts GNSS app" -> FALSE. Only marks sensor-hub ready
   (initialize_mcu/WHOAMI).

## Required initialization (reference gpsd order, all recovered byte-exact)
1. GlReqSm::SetAsicParams -> SetRefClockParams(26_000_000 Hz, 2000, 300)
                             SetCntInClockParams(49_152_000 Hz, 300, 1000)
   (RF ref clock 26 MHz; CNTIN 49.152 MHz from FrqPlan 0x2f).
2. ProgramReceiverParameters -> 271 JD records (family 3 Pike/BCM47752):
   tm(1) sm(9) common(904B) band_noise(52B) search(114x16B) binning(145x8B).
3. gcm_rf_set_frequency_plan (GCM 0/1) — needs rf_init_type/rf_rccal_type
   from GlMeSrdRfInit4755::GetRfInit (0x4baffc) RF calibration tables.
4. esw_sat_rpc_init (SAT 6/0).
5. gcm_get_version (GCM 0/0) — the RPC-30 query, already implemented.

## RF subtype (corrected, evidence-backed)
- gps.xml RfType=GL_RF_4755_BRCM_EXT_LNA -> enum 0x23, NOT handled by
  SetRfType switch. Vendor normalizes 0x23 -> 0x22 (GL_RF_4755_BRCM).
- 0x22 -> asic family 3 (Pike), 70 sats, 3 carriers, BCM47752.
- external-LNA behavior from MultiCarrLnaMask=L1_EXT_ON (not the RF enum).

## CNTIN production values (recovered, Session XXIV verified)
- SetCntInClockParams(49152000, 300, 1000), SetRefClockParams(26000000, 2000, 300).
- 49152000 = CNTIN freq (Hz); 300 = 300 ns/ppb coeff (3e-7); 1000 = MI length ms.
- 26000000 = reference clock (Hz); 2000 = 2 ppm coeff (2e-6); 300 = 300 ppb.

## Outstanding to implement (native, ordered)
A. RF calibration extraction (GlMeSrdRfInit4755::GetRfInit -> rf_init/rccal).
B. Native init orchestration module (assembles + transmits steps 1..5).
C. Deploy + live acceptance (genuine RPC-30/31 application payload).
D. Acquisition start/stop + measurement decode + fix (nav engine already done).
E. Production stack (daemon/GeoClue/Settings/QS/Maps/Weather/reboot).

No gate emitted. No fabrication. This is analysis, not acceptance.
