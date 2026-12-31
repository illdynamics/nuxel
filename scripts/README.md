# Nuxel scripts catalog

This directory contains the repository's existing script packs plus the
Fedora-side tooling recovered by **SCOOPAGEDDON R3 / FEDORAGEDDON**.

## Provenance

- `source_host=fedora`: recovered from the Fedora 43 engineering laptop during
  R3. Exact origin paths, original SHA-256 values, delivered SHA-256 values,
  transformations and safety classes are in
  [`tooling-manifest.tsv`](tooling-manifest.tsv).
- `source_host=unattributed-existing`: files already present in this checkout
  when R3 began. Their R1/R2 source manifests and the Mac private vault were not
  present in the available environment, so no source host is invented for them.
- Raw Fedora copies remain outside Git under
  `~/x/nuxel-scavenge-vault/fedora/` on the rescue host.

## Existing script packs

- [`nuxel-adb-flash-pack/`](nuxel-adb-flash-pack/README.md) — guarded ADB
  backup/flash/verification pack. Device-mutating operations require review.
- [`s10plus-debug-pack/`](s10plus-debug-pack/README.md) — evidence collection,
  triage and recovery helpers for the S10+.

## Fedora R3 additions

| Path | Contents | Safety |
|---|---|---|
| [`fedora/device-tree/`](fedora/device-tree/README.md) | pyfdt-based DTB dump/merge/JSON converters | offline, safe |
| [`fedora/gpu/`](fedora/gpu/README.md) | RTX 3060 / CUDA worker profile, 8 sanitized llama.cpp launchers, llama.cpp build configuration, read-only-by-default GPU smoke test | no model weights; do not expose unauthenticated server |
| [`fedora/remote-access/`](fedora/remote-access/README.md) | sanitized VibeTunnel service/locator templates and tmux user unit | review auth/bind before use |
| [`fedora/device/`](fedora/device/README.md) | Android/Samsung udev rules for ADB and Heimdall | host configuration; install only after review |
| [`fedora/device-deployment/`](fedora/device-deployment/README.md) | deduplication record for five historical guarded deployment scripts already tracked under `docs/beta-finalization/live/evidence/deploy-20261104T112828+0100/scripts/` | **UNSAFE_DEVICE_MUTATION — do not execute without separate review** |
| [`fedora/nuxel-tools/`](fedora/nuxel-tools/R3-PROVENANCE.md) | historical 31-mission repair prompts, audit, execution order and 88-PR queue runner | `REVIEW_REQUIRED`; references historical repository layout |
| [`fedora/nuxel-pwnage-runs/`](fedora/nuxel-pwnage-runs/README.md) | sanitized autonomous-agent queue launchers | `REVIEW_REQUIRED`; host paths and endpoints are placeholders |
| [`fedora/nuxel-variants/`](fedora/nuxel-variants/README.md) | unique uncommitted kernel/audio/network and R10 test variants found in other Fedora worktrees | archival only; restore to recorded paths before running |

## Safety contract

- No recovered deployment, queue, hardware-test or flashing script was executed.
- No SSH private key, credential, token, guest password, VM disk, TPM/NVRAM state,
  model weight or personal data was committed.
- Files that modify a device are explicitly classified `UNSAFE_DEVICE_MUTATION`.
- Automated agent launchers are classified `REVIEW_REQUIRED`.
