# PWN GNSS — Session XIX execution ledger

Date: 2026-12-18 (Europe/Amsterdam)
Branch: cs/pwn-gnss-final
Baseline: 65d209c8
Final HEAD: 6a6be0a2 (see latest push)

## Objective

Continue the Gate A config-graph resolution begun in Session XVIII (which removed
the relocated-vtable blocker). Map the real beyond2lte gps.xml values into the
receiver configuration object, prove the accessor -> field -> wire value chain,
and identify (without fabricating) the remaining hardware-gated fields.

## What was attempted / executed / failing boundary / change / evidence

1. **Recover the real gps.xml** — the prior sessions had the matched gpsd binary
   but not the /etc/gnss/gps.xml it parses. Extracted `/etc/gnss/gps.xml` (1847 B)
   + `gps.cer` from the matched G975FXXS9DTK9 `vendor.raw.img` using debugfs
   1.47.4 into the owner-local artifact dir (NOT committed). Evidence: gps.xml
   now readable with FrqPlan/RfType/MultiCarrRFMode/LnaMask attributes.

2. **Resolve gps.xml strings to enum values** — read the actual string->enum
   tables in gpsd `.data.rel.ro` (RF type base 0x787620, freq-plan base
   0x787870, multi-carr mode base 0x7881f0). Results:
     RfType GL_RF_4755_BRCM_EXT_LNA            -> 0x23
     FrqPlan FRQ_PLAN_26MHZ_2PPM_49_152MHZ_300PPB -> 0x2f
     MultiCarrRFMode GL_MULTI_CARR_RF_MODE_L1  -> 0x1
   New asic_config_tables.py + test_asic_config_tables.py (3 tests). Commit 5b6d9bd9.

3. **Prove config accessor values** — acquisition_driver_harness.py drives
   ctor(0x4a6538)+SetHwAsicVersion(0x4a7210)+SetRfType(0x23)+SetConfigParameters
   (0x4a8c68) and records accessors. Verified GetRfType=0x23,
   GetHwAsicVersion/GetImageAsicVersion=0x4775b0, GetNumMemoryBins=110,
   GetMILengthsMs=1000ms, GetMaxNumParallelAcqs=16/Trks=48/Snfs=20.
   Honest boundary: GetMaxNumSats/Carriers/ClockFrequencyHz stay 0 (firmware
   capability gated); GetSampleClockHz returns a double in D0 (not int ptr).
   3 tests. Commit cdbac64f.

4. **Recover FrqPlan->clock** — GlSettingsImpl::SetFrequencyPlan (0x387300)
   jump-table branch for FrqPlan 0x2f materializes clock=0x2EE0000 (49,152,000 Hz)
   + 2ppm/300ppb doubles. Verified SetClockFrequency(0x4a88c4) ->
   GetClockFrequencyHz(0x4a88d0)==49152000. Commit 6a6be0a2.

## Remaining blockers (offline, NOT fabricated)

- The full 0x54ade8 ProgramReceiverParameters walk still requires the
  GlReqSm/GlMeSrdCtrlSm interface graph (its indirect dispatch reaches a deep
  .data.rel.ro vtable at 0x7a9278). The config values it would consume are now
  real; the interface objects remain to be modeled, or the driver driven through
  the shared-owner path on hardware.
- GetMaxNumSats/GetMaxNumCarriers are populated by the firmware capability
  report (bri_wait4asic_ready 0x4896f4), not offline; must come from a live ASIC.
- Count-in (CNTIN) config via SetCntinConfiguration (0x4a88b4) not yet recovered.

## Hardware gates (unchanged)

- /run/nuxel/ssp-06_01/gnss-owner-authorized is absent; no acquisition authorized.
- Phone must be moved outdoors with open sky before any live acquisition.

## Tests actually executed (this host)

- 241 passed: orientation + gnss + provider + completion + location provider +
  location source policy + maps integration + mcu shared ownership.
- 167 passed, 1 skipped (host boot_id): ssp-runtime offline Python suites
  (including the 6 + 3 + 3 new Session XIX asic-config tests).
- ssp-native build/check OK (8 watchdog + lease + guard; 1 host-boot_id skip).
- test_lhd_response.py: 56 pre-existing failures on this macOS host due to a
  missing hardware-capture fixture (packs/sensors/acquired/vendor-bin-hw-lhd);
  unrelated to Session XIX changes (only present on the handset).

## No fabricated results

No BAM markers emitted. No hardware command sent. No coordinate/measurement/ACK
invented. No enum or config value guessed — all recovered from the matched
binary's machine code + rodata tables and driven through real vendor functions.
