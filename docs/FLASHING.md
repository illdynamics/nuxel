# Nuxel v1.0.0 installation

Use a spare Exynos handset. Unlocking erases data and custom recovery permanently trips Knox. Save personal data before unlocking. Verify a separate stock recovery path before any write.

| Device | 1 · Unlock and install TWRP | 2 · Install and roll back |
| --- | --- | --- |
| Galaxy S10+ SM-G975F · board 26 | [beyond2lte preparation](beyond2lte-recovery.pdf) | [S10+ flash guide](beyond2lte-flash-and-rollback.pdf) |
| Galaxy S10 SM-G973F · experimental | [beyond1ltexx preparation](beyond1ltexx-recovery.pdf) | [S10 flash guide](beyond1ltexx-flash-and-rollback.pdf) |

**S10 correction for v1.0.0** — The original PDF documents an earlier candidate. Replace run #143, its branch and its commit with the [published release](https://github.com/illdynamics/nuxel/releases/tag/v1.0.0) and a fresh checkout of its tag. Use the helper from that checkout. Check candidate.json against the release commit and follow the helper's current help. Stop on any mismatch. S10 hardware boot remains unverified.

## Verify the download on Linux

Choose the archive for your exact model and download SHA256SUMS.txt. Ignore source bundles and historical installed-phone captures. If the archive is split, download every numbered part for your model and SHA256PARTS.txt into a new empty directory. Run these commands in Bash, changing the device for the S10. Stop on any error.

```bash
set -eo pipefail
device=beyond2lte  # SM-G973F uses beyond1ltexx
a=nuxel-v1.0.0-$device.tar.gz
if [[ -f "$a.part000" ]]; then
  awk -v p="$a.part" 'index($2,p)==1' SHA256PARTS.txt | sha256sum --strict -c -
  cat "$a".part[0-9][0-9][0-9] > "$a"
fi
awk -v a="$a" '$2==a' SHA256SUMS.txt | sha256sum --strict -c -
```

Require an OK result for the complete archive. Never flash individual parts. A successful build alone cannot confirm bootability.
