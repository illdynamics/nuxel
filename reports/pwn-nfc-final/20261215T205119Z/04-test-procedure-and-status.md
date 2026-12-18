# PWN NFC FINAL — Pixel HCE test pair and hardware qualification status

## Artifacts

- Pixel external HCE APK: `artifacts/nuxel-hce-test.apk`
  - package `org.nuxel.hcetest`, dedicated non-payment AID `F04E5558454C0001`
  - registered under `android:category="other"` (no payment category)
  - Pixel activity displays `HELLO NUXEL`
- Native Nuxel helper: `artifacts/nuxel-nfc-aid`
  - static Linux aarch64 ELF; no Android libraries
  - source `tools/nuxel-nfc-hce/nuxel-nfc-aid.c`
  - one AF_NFC `SOCK_SEQPACKET` ISO-DEP command/response per invocation

## Test protocol

1. On Pixel: install APK, launch `org.nuxel.hcetest/.MainActivity`, enable
   NFC, disable Wi-Fi and Bluetooth, keep screen unlocked.
2. On Nuxel: disable Wi-Fi and Bluetooth and confirm both radios are off
   before testing (do not count a test if either radio is on).
3. On Nuxel, run the native harness:

```sh
NUXEL_NFC_AID_HELPER=/usr/libexec/nuxel/nuxel-nfc-aid \
  python3 tools/nuxel-nfc-hce/run-hce-test.py --timeout 10
```

The harness performs generic-netlink discovery/ISO-DEP activation, sends the
dedicated SELECT AID, then sends a random 16-byte challenge and verifies the
Pixel's 16-byte HMAC-SHA256 response.  It emits JSON and sets `"success": true`
only when the hardware response exactly matches; a missing target is `NO_TAG`.

4. Positive: perform 10 consecutive taps with `tools/nuxel-nfc-hce/test-pixel-hce.sh`
   (or record each equivalent run manually).  Every run must have:
   - `"success": true`
   - SELECT status `9000`
   - 16-byte response matching the expected HMAC (`"challenge_verdict": "MATCHED"`)
   - `"nuxel_display": "HELLO PIXEL"`
5. Negative: disable NFC on the Pixel (or remove the Pixel), tap/scan at least
   three times; every run must report `"error": "NO_TAG"` (never success).
6. Reboot both devices (non-destructive normal reboot), verify Wi-Fi and
   Bluetooth are off again, then repeat 10 positive taps plus negative controls.
7. Preserve raw stdout/stderr, command lines, timestamps, exit codes, and
   `dmesg`/`journalctl` diagnostics under this run directory.

## Current status (honest)

- Pixel APK: built, signed, and inspected at commit
  `f62e7457ad574248cf12fca28b01f57bbae644d1`; artifact hash in
  `02-artifacts.txt`.
- Native helper: built as static aarch64 Linux ELF and inspected.
- Nuxel kernel (S10+): `Image.gz` and `vmlinux` built with NFC config and
  `verify-kernel-nfc.py` PASS.  This is a BUILT artifact, not a flashed image.
- Nuxel SSH at `10.11.12.99:22`: **UNREACHABLE** at the time of this run
  (`Operation timed out`); the S10+ was in TWRP usb recovery (ADB serial
  `R58M75KDB2X`).
- Pixel installation and hardware tap tests: **NOT TESTED / BLOCKED**; no
  physical NFC response has been observed in this run.  Do not mark any
  positive tap, negative control, Wi-Fi/BT-off result, or post-reboot result
  as PASS until the raw hardware JSON evidence exists.
