# PWN NFC FINAL — final session results

UTC evidence timestamp: 2026-12-16T02:32:12Z  
Branch: `cs/pwn-nfc-final` (merged with current `main` v0.9.81 before the
v0.9.90-beta release bump).

## Scope and status

This is a **release candidate**, not a claim of physical NFC success. The
owner explicitly asked to skip the final owner-present tap test for this
session and proceed with versioning, documentation, PR integration and the
release trigger. No synthetic response, fake PASS or fabricated tag UID is
recorded.

| Gate | Result |
|---|---|
| NFC daemon selftest | PASS (ABI, NCI framing, NDEF; no hardware opened) |
| NFC service pytest | 36 passed |
| NFC HCE pytest | 10 passed |
| Total NFC/HCE tests | **46 passed** |
| NFC diagnostic suite | PASS (all fixture/stage checks) |
| `verify-kernel-nfc.py` | PASS (NCI, s3fwrn5_i2c, 7-0027 DT) |
| Native ARM64 helper build | PASS, `aarch64`, static ELF, `-Werror` |
| NuxTore signed catalog | PASS (`--confirm-unsigned org.example.UnsignedDemo`) |
| Release preflight gates (local) | PASS (payload, assets, orientation, SSP, JS, catalog) |
| Physical Pixel HCE RF exchange | **NOT ACCEPTED** — previous attempt armed polling but returned `NO_TAG`; this session intentionally skipped owner tap |
| Ten-tap acceptance | NOT RUN (owner requested skip) |
| Passive NTAG read | NOT RUN (no physical fixture acceptance in this session) |
| Live BOOT restore / flash | NOT PERFORMED (no new owner approval; handset currently on kernel `#9`) |

## NCI/BOOT provenance

Previously live-proven NFC kernel:
- `uname`: `4.14.253-gf7194c1d15ed-dirty #5`
- `/dev/sda14` BOOT SHA256:
  `429386ffd238ca0a3283fda7ac4c37ecc4671fc6079ee659d75935b82aefae0f`
- Recovery `/dev/sda15`:
  `4cc71d6277e020cdec729b85934cfb6111e9abee8db2fbcc344aad3173335d87`

Handset observed in this session:
- Kernel: `4.14.253-g73727632c863-dirty #9`, boot ID
  `d1358eea-9f79-42b0-8e3b-97ae88b72cdb`
- `/dev/sda14` BOOT SHA256:
  `3032ad402859ef474d5635ca006b28c20bd685bb9a9721fb66f14a5288ec88f5`
- Recovery unchanged: the verified `4cc71d62…` image above.
- `/sys/class/nfc/nfc0` bound under `108e0000.hsi2c/i2c-7/7-0027`;
  `nuxel-nfcd.service` active. The `#9` kernel lacks the 0033 wake/re-power
  behavior, so live NCI initialization is not claimed for this boot.

The cause of the `#9` BOOT replacement remains unknown; no causal claim is
made without process/bootloader evidence. No unrelated partition was touched.

## Implementation milestone

- Native helper `nuxel-nfc-aid` supports legacy single-command mode and a
  persistent `--session` mode with one connected AF_NFC activation across
  dynamically chosen Type-2 READ pages.
- Batch ISO-DEP mode keeps one socket between SELECT and challenge, stops on
  non-9000, and fails closed on malformed/short responses.
- `kernel_nci.py`: netlink ACK/error, multipart DONE, device/target selection,
  EALREADY handling, poll re-arm, session lifecycle, RF deactivation.
- `daemon.py` / `policy.py`: permission fail-closed checks for pending,
  expired, revoked, denied and consumed grants; atomic one-shot consumption;
  per-app cache isolation; bounded cancellation; stale-target cleanup.
- Rootfs/prepare integration compiles the helper from source and installs
  nfcd preflight, provider and systemd/udev mappings.
- Physical Pixel attempt previously reached:
  `GET_DEVICE OK`, `DEV_UP OK`, `START_POLL OK`, `RF POLL ARMED`, then
  `GET_TARGET NO_TAG` after the discovery window. That is an honest RF
  discovery failure, not a controller-initialization timeout and not a PASS.

## Remaining physical gates

1. Restore the verified NFC-proven `#5` BOOT (`429386ff…`) or build a
   consolidated v0.9.90 image containing all mainline kernel changes plus
   patch 0033, then verify BOOT/recovery hashes and normal boot.
2. Deploy matching v0.9.90 userspace helper/Python/APK versions and run the
   bounded `run-hce-test.py --timeout 30 --apdu-timeout 3` with the owner.
3. Complete 10/10 fresh-challenge Pixel taps and negative controls.
4. Verify production daemon/CLI/bridge/Settings/Quick Settings lifecycle,
   permissions, cancellation and reboot persistence.
5. Run passive NTAG213/215/216 NDEF reads on two benign tags if available.

## Rollback

- Preserve `/dev/sda14` current image before any BOOT update.
- Preserve `/dev/sda15` golden TWRP (`4cc71d62…`) until a replacement recovery
  is independently verified.
- Keep `/tmp/nuxel-current-boot.img` / `/tmp/nuxel-nfc-reinit-boot.img`
  (`429386ff…`) available as the known-good NFC rollback.
- Never write firmware/eSE data or unrelated partitions during NFC recovery.
