# Nuxel NFC HCE AID test pair

This directory is an external, benign hardware test fixture.  It is **not**
part of the Nuxel phone runtime and does not add an Android userspace
dependency to Nuxel.

## Test protocol

The Pixel test APK (`android/`) registers one HCE service under the dedicated
non-payment AID `F04E5558454C0001` (ASCII `NUXEL`, item `0001`):

| Step | APDU | HCE response |
|---|---|---|
| SELECT AID | `00 A4 04 00 08 F0 4E 55 58 45 4C 00 01 00` | `90 00` |
| challenge | `80 10 00 00 10 <16 random bytes> 00` | `80 10 00 00 10 <HMAC-SHA256(K, nonce)[0:16]> 90 00` |

The Pixel activity shows **HELLO NUXEL** (and the last APDU status) only from
the test app; the Linux harness prints `"nuxel_display": "HELLO PIXEL"` after
the HMAC has matched.  The HCE key and nonce are synthetic test data
(`NUXEL-NFC-HCE-TEST-V1`, fixed in source).  No payment, eSE, financial
credential or user identity is used.
A successful harness requires the SELECT status, a 16-byte response, and an
exact expected HMAC match; an HCE absence or wrong AID is a negative result.

## Nuxel native client

`nuxel-nfc-aid.c` is a small Linux-only AF_NFC helper used by
`services/nuxel-nfc/nuxel_nfc/kernel_nci.py` for one ISO-DEP APDU exchange.
The daemon owns discovery and target activation through generic netlink; the
helper only performs the pinned `socket(AF_NFC, SOCK_SEQPACKET, NFC_SOCKPROTO_RAW)`
connect/send/recv operation.  It links no Android library and opens no I2C or
controller device directly.

Build a static aarch64 helper with the pinned kernel UAPI headers:

```sh
make -C tools/nuxel-nfc-hce CROSS_COMPILE=aarch64-linux-gnu- clean all
make -C tools/nuxel-nfc-hce CROSS_COMPILE=aarch64-linux-gnu- install DESTDIR=/tmp/stage
```

The daemon invokes `/usr/libexec/nuxel/nuxel-nfc-aid` (override only for
testing with `NUXEL_NFC_AID_HELPER`).


## Pixel-side APK

Build with Android SDK build-tools 35 and API 35 (`aapt2`, `d8`,
`zipalign`, `apksigner`; Java 8 source compatibility).  The built APK is
`android/build/nuxel-hce-test.apk`:

```sh
ANDROID_BUILD_TOOLS=/path/to/build-tools/35.0.0 \
ANDROID_PLATFORM=/path/to/platforms/android-35/android.jar \
  tools/nuxel-nfc-hce/android/build-apk.sh
```

Install on the Pixel (the APK is an external test tool only):

```sh
adb install -r tools/nuxel-nfc-hce/android/build/nuxel-hce-test.apk
adb shell am start -n org.nuxel.hcetest/.MainActivity
```

Keep the activity open, NFC enabled, screen unlocked, and the Pixel's NFC
antenna aligned with the Nuxel S10+ upper-back antenna.  The Pixel view shows
`HELLO NUXEL`; a matching Nuxel SELECT + HMAC exchange makes the Linux harness
emit `HELLO PIXEL`.

## Fresh positive / negative / reboot qualification

1. Put **both** phones in airplane mode / disable Wi-Fi and Bluetooth; use
   USB or wired diagnostic access only.  Verify with:
   `adb shell settings get global wifi_on` and
   `adb shell settings get global bluetooth_on` (expect `0`) on the Pixel,
   and capture `ip -o link` / `rfkill list` on the Nuxel side before testing.
2. Confirm the APK's `F04E5558454C0001` AID is registered in Android's
   `dumpsys nfc` (service `org.nuxel.hcetest/.TestHceService`, category
   `other`; there must be no payment category).
3. Run the native helper and harness on Nuxel (as root or via an owner
   deployment; no Android userspace is installed on Nuxel):
   `NUXEL_NFC_AID_HELPER=/usr/libexec/nuxel/nuxel-nfc-aid python3
   tools/nuxel-nfc-hce/run-hce-test.py --timeout 10`.
4. Repeat **10 consecutive taps** with `tools/nuxel-nfc-hce/test-pixel-hce.sh`;
   each positive run must show `"success": true`, status `9000`, and a
   matching 16-byte HMAC response.  A SELECT-only or mismatched response is a
   failure.
5. With Pixel NFC disabled (or the Pixel removed), repeat at least three
   negative runs.  Expected outcome is `NO_TAG`; any claimed success is a
   failure.
6. Reboot both devices (non-destructive owner reboot), then repeat the ten
   positive taps and negative controls.  Preserve the JSONL logs and device
   command transcripts under `tools/nuxel-nfc-hce/evidence/<UTC>/`.

## Session continuity (offline follow-up)

Rebuild and deploy both the C helper and kernel_nci.py together. The HCE
harness uses one connected AF_NFC socket for SELECT and challenge, not two
separate activations. Batch mode outputs one hex datagram per line, and stops
on a non-9000 status. Single-frame binary mode remains compatible. Tap only
after the harness prints RF POLL ARMED. A DEV_UP/START_POLL failure is not
NO_TAG. The public test key proves fixture interoperability, not device identity.
