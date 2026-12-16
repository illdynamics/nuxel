# NFC report — PWNAGE 65000

## Final status: `RELEASE CANDIDATE — PHYSICAL PIXEL/TAG ACCEPTANCE OPEN`

The native controller service and v0.9.90-beta release candidate are prepared;
NFC is **OFF by default**. No Pixel HCE or passive-tag read is claimed.

## Live evidence

```
nuxel-nfcd.service: active (running), enabled
socket: /run/nuxel/nfc/nfc.sock (0600, root)
controller_present: true
device_open: false
enabled: false
state: OFF
mode: off
firmware.path: /lib/firmware/nfc/sec_s3nrn82_firmware.bin
firmware.size: 151852
firmware_file_verified: true
firmware.sha256: d315cd8b…c0bfb
protocol_adapter_ready: true
protocol_verified: false
transport: /dev/sec-nfc (10:107, 0600, root)
payment_supported: false
tag_writes_supported: false
```

`nuxel-nfc selftest`: **PASS** (ABI, NCI framing, NDEF parser; no hardware
opened). The bridge's `nfc_provider` talks only to the local Unix socket and
never opens `/dev/sec-nfc`. Quick Settings and Settings expose status, toggle
and a bounded tag test; no payment/eSE/HCE claims are made.

## Tests

- `tests/pwnage65000`: **17 passed**
- `tools/s10plus/a33/tests/hw-subsystems/test-nfc-diag.py`: **all checks PASS**

## Owner action

With a known NDEF tag, run `nuxel-nfc scan --timeout 10` (or the Settings
“Test tag read”) and compare the UID/text with the physical tag. The controller
stays OFF until explicitly enabled. A tag detection is the only physical proof.


## Release-candidate verification (2026-12-16)

- 46 NFC/HCE offline tests passed (36 service + 10 HCE); daemon selftest PASS; diagnostic PASS.
- Kernel NFC verification PASS; ARM64 native helper built with `-Werror`.
- Previous live Pixel attempt reached `RF POLL ARMED` and then `GET_TARGET NO_TAG`; owner requested skipping the final tap test in this release session. No physical success is claimed.
- Live handset observed kernel `#9` (`3032ad…`), while the last NFC-proven BOOT is `#5` (`429386…`); recovery remains `4cc71d62…`. A coordinated BOOT restore/consolidated build is required before physical retest.
- Full matrix: `reports/pwn-nfc-final/20261216T023212Z/pwn-nfc-final-results.md`.
