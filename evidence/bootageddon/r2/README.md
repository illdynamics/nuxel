# BOOTAGEDDON R2 — offline evidence (2026-12-27)

All evidence here is from an isolated ARM64 Linux guest (Alpine 3.24 aarch64,
Lima/vz, GCC 15.2.0) and a Fedora 43 aarch64 guest (systemd 258), both driven
from the host without touching the handset.  No handset was accessed,
flashed, rebooted or deployed.

| file | what it is |
| --- | --- |
| `prod-patch-apply.txt` | full patch stack applied to the pristine pinned tree (`f7194c1d15ed`); 27 APPLIED, documented optional 0027 CONFLICT, stub/ALREADY skips |
| `prod-image-hashes.txt` | Image / Image.gz / vmlinux SHA-256 |
| `prod-dtbo-hashes.txt` | the 10 `exynos9820-beyond2lte_eur_open_*.dtbo` SHA-256 |
| `prod-config-verify.txt` | `verify-kernel-config.py` — 54/54 live capabilities PASS |
| `kernel-gates.txt` | config + NFC + USBNET + USERNS gates output (all PASS) |
| `systemd-verify-r2.txt` | `systemd-analyze verify` of the 21 canonical units on systemd 258 — 0 diagnostics |
| `candidate-boot-report.txt` | `build-candidate.sh` report for the beyond2lte candidate boot image |
| `candidate-boot-sha256.txt` | candidate boot image SHA-256 |
| `combined-patch-apply.txt` | disposable-tree combined stack (main 0034 + our renumbered 0036) apply log |

Build metadata: kernel release `4.14.253-gf7194c1d15ed-dirty`; defconfig
`exynos9820-beyond2lte_defconfig` + `nuxel-drm-kbase.fragment`; monolithic
(0 `=m`, 0 `.ko`); `Image` sha256
`55b55b63fb0bbb557a3cf36684db551126053ce8055cee01f8cb63babfe546ef`;
candidate boot sha256
`aea86bb758315caba6014fc66b1acb90af44327894da2834b21f86ebb4ecbe72`.
See `docs/performance/BOOTAGEDDON-OFFLINE-LEDGER.md` §13–§18.
