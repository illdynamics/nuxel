# PWN FINGER FINAL — DTK9 vs EFUL1 compatibility matrix

Date: 2026-12-14. Side-by-side of G975FXXS9DTK9 (Android 10) vs G975FXXSEFUL1 (Android 11).
Identical hashes are byte identity only; they do NOT prove runtime compatibility, signature
acceptance, supported ABI, or authorization. See evidence/pwn-finger-final-eful1/
compatibility-matrix.json for the machine-readable form.

## Generation identity

| Field | DTK9 | EFUL1 |
| --- | --- | --- |
| Model | SM-G975F | SM-G975F |
| AP/BL | G975FXXS9DTK9 | G975FXXSEFUL1 |
| CP | G975FXXS9DTK9 | G975FXXSEFUJ2 |
| CSC | G975FODX9DTJ7 | G975FODXEFUJ2 |
| Android | 10 (Q) | 11 (R) |
| Changelist | 20034833 | 22340597 |
| Opened | 2020-12-21 | 2021-12-22 |
| ro.vendor.build.fingerprint | (DTK9) | samsung/beyond2ltexx/beyond2:11/RP1A.200720.012/G975FXXSEFUL1:user/release-keys |

## Component comparison (extracted + directly compared)

| Component | DTK9 | EFUL1 | Byte-equal |
| --- | --- | --- | --- |
| bin/tzdaemon | 0553e045... (59152 B) | 0553e045... (59152 B) | **IDENTICAL** |
| bin/tzts_daemon | c7c9349a... (22168 B) | c7c9349a... (22168 B) | **IDENTICAL** |
| lib64/libteecl.so | ec5e6817... (42456 B) | ec5e6817... (42456 B) | **IDENTICAL** |
| lib64/libiwt.so | 24b689b7... (25288 B) | 24b689b7... (25288 B) | **IDENTICAL** |
| etc/init/teegris_v3.rc | b5995daf... (896 B) | b5995daf... (896 B) | **IDENTICAL** |
| bin/tz_message_receiver | absent (debug-only) | absent (debug-only) | ABSENT_BOTH |
| build.prop | fb2758e7... (4624 B) | 62bae05f... (4611 B) | changed |
| lib64/libbauthtzcommon.so | 002d40aa... (40272 B) | 8f234b76... (36616 B) | changed |
| lib64/libbauthserver.so | 5777f561... (462864 B) | 83b83a96... (453600 B) | changed |
| lib64/hw/fingerprint.default.so | 15344 B | ead32e2a... (11680 B) | changed |
| tee/...46494e474502 (fingerprint TA) | 6dde50a9... (2844141 B) | 01301b31... (3480597 B) | changed (SEC3 in both) |

## Storage driver TAs (vendor/tee/driver)

| TA | DTK9 | EFUL1 | Result |
| --- | --- | --- | --- |
| SST (00535453540b) | 7843d267... (14653 B) | 5bbf3b16... (59817 B) | CHANGED (~4x) |
| MSTmst (4d53546d7374) | ec1f6515... (18925 B) | ec1f6515... (18925 B) | **IDENTICAL** |
| Sboxdv (53626f786476) | 80c911c1... (27041 B) | ae8bc356... (27041 B) | CHANGED |
| VLTKDV (564c544b4456) | 3f240dd9... (6541 B) | 238f31a8... (6437 B) | CHANGED |

## Key conclusions

1. **The normal-world trusted-storage service is BYTE-IDENTICAL across Android 10 -> 11.**
   tzdaemon (storage init), tzts_daemon (driver loader), libteecl (TEE client), libiwt
   (transport) and teegris_v3.rc are all unchanged. The trusted-storage backing ABI
   (normal-world side) did not change between DTK9 and EFUL1.
2. **The secure world changed**: the fingerprint TA and three of four storage driver TAs
   (SST, Sboxdv, VLTKDV) were updated; MSTmst is unchanged. SST grew ~4x.
3. **The daemon model is confirmed unchanged**: tzdaemon = storage init, tzts_daemon =
   driver loader; no `tsdaemon` service exists in either generation.
4. EFUL1 is the correct matching generation for the live `G975FXXSEFUL1` bootloader
   (Android 11), superseding the stale DTK9 (Android 10) assumption.

Distinguish identical hashes from proven runtime compatibility: an identical byte digest
is identity evidence only; it does not validate a signature, authorize a service, or prove
biometric readiness.
