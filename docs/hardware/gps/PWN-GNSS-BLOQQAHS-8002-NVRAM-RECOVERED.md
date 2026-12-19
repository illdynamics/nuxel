# PWN GNSS — MEIF 0x8002 initialization envelope + NV-RAM RF subtype query recovered

Date: 2026-12-19 (Europe/Amsterdam)
Branch: cs/pwn-gnss-final
Artifact (hash-matched): vendor gpsd SHA-256
502447386fbf55b7174827d61bb8f5b32d53dcbddba860ab9c79b489e98133fd

## Blocker #1 — MEIF 0x8002 initialization envelope: complete 3-layer structure verified

The receiver-parameter DAC records / multi-carrier RF plan / sat-init records
are wrapped in a THREE-layer nesting. All three layers are recovered and
byte-exact verified against the vendor machine code:

  1. INNER  GlMeSrdPacketManager 0xe0-framed packet
            `e0 00 | escaped(body) | e0 01`  (body includes seq + CRC-8)
            0xe0 escape: 0xe0->e0 02, 0x11->e0 03, 0x13->e0 04
            (StartTransaction 0x4969c8 / AppendData 0x496a98)
  2. MIDDLE GlMeMeifCodec::EncodeData 0x8002 envelope (0x48637c)
            +0 u16 0x8002 | +2 u16 total_len | +4 u16 seq | +6 u16 declared
            +8 payload | checksum (byte-sum)
  3. OUTER  GlMeMeifCodec::WrapPacketAndSend 0x93a5 framing (0x485b08)
            `a5 93 | 0xa5-stuffed | a5 68`

The 3-layer structure is ALREADY implemented end-to-end in
services/nuxel-gnss/src/nuxel_gnss_version.py::version_meif() for the
get_version (0x00,0x00) method, byte-exact (verified: `a5 93 02 80 12 00
01 00 0a 00 e0 00 00 00 00 00 00 00 00 e0 01 60 02 a5 68`).

The prior "distinct 0x8002 receiver-parameter envelope" claim is resolved:
the envelope itself is IDENTICAL for every ESW RPC command; only the inner
`0xe0`-packet BODY differs (get_version = 5-byte version body; receiver-param
= the full DAC record stream with the tx sequence + CRC-8). The full DAC path
is GlMeSrdTransactionManager::SetDacData (0x494c3c) ->
GlMeSrdTransaction::Add/Complete -> GlMeSrdPacketManager Start/Append/Send ->
EncodeData -> WrapPacketAndSend.

## Blocker #2 — NV-RAM RF subtype query (Bri_RequestNvRamWord7) records recovered

Bri_RequestNvRamWord7 (0x4878d8) issues the firmware NV-RAM word-read requests
that materialize GlMeSrdAsicConfig +0x14 (RF init subtype, ctor sentinel 0xff).
It calls the NV-RAM request serializer 0x48e330 which applies the SAME 0xe0
byte-stuffing and transmits via the transport vtable slot +40.

Recovered request records (byte-exact from rodata 0x1557a3/0x1557b0/0x1557b9):

  Pike family 3 (RF version 4) records:
    record1 (13B): fe 00 fd 43 6c 00 00 c0 07 00 00 00 fc
    record2 ( 9B): ff 00 fd 09 6c 00 00 c0 fc
    record3 ( 9B): ff 00 fd 09 68 00 00 c0 fc

  family 1 record (10B): fe 00 fd 00 1b 07 00 00 00 fc

The 0xfe/0xff prefix and 0xfc suffix are NV-RAM record type markers; the middle
bytes are the word address/selector. Sequence counter at Bri obj +776
increments per request word. The RF subtype is DERIVED from the firmware
response (routed through InitializeAsic), NOT guessed or hardcoded.

## Additional NV-RAM init-sequence detail (bri_wait4version wrapper 0x487838)

The caller of Bri_RequestNvRamWord7 (function at 0x487838) issues the
*complete* NV-RAM initialization sequence in this exact order:

  1. 0x487858  Bri_RequestNvRamWord7  (the word-7 records above)
  2. 0x4878a8  serializer 0x48e330 with a 16-byte record filled with 0x80:
              `80 80 80 80 80 80 80 80 80 80 80 80 80 80 80 80`
              (this is a distinct NV-RAM word read, `mov x8,#0x8080...8080`
              + `stp x8,x8,[sp,#8]`, len w2=0x10)
  3. 0x4878b0  Bri_RequestNvRamWord7 again (second word-7 read)

This is the RF-subtype materialization chain: the word-7 reads + the 0x80
word populate the config fields (including GlMeSrdAsicConfig +0x14) that select
the RF version and hence the exact rf_apb register set.  The 0x80-filled word
is a firmware opcode/selector, not a software value.
