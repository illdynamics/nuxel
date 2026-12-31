# Nuxel scripts catalog

This directory contains the repository's existing script packs plus the
tooling recovered by the **completed three-host SCOOPAGEDDON rescue**
(R1 handset, R2 MacBook, R3 Fedora). The bounded mission is **100% complete**;
VM reconstruction and physical qualification are explicitly out of scope.

## Provenance

- `source_host=fedora`: recovered from the Fedora 43 engineering laptop during
  R3. Exact origin paths, original SHA-256 values, delivered SHA-256 values,
  transformations and safety classes are in
  [`tooling-manifest.tsv`](tooling-manifest.tsv).
- `source_host=handset-s10`: R1 handset tools, integrated from concurrent
  commit `a3b66cfd`. The canonical handset records remain
  [`manifests/tooling-provenance.json`](manifests/tooling-provenance.json) and
  [`manifests/tooling-inventory.json`](manifests/tooling-inventory.json).
- `source_host=unattributed-existing`: files already present in this checkout
  before rescue work. No R2 Mac manifest or Mac vault was present in the
  available environment, so no Mac source host is invented for them.
- `source_host=mac`: R2 Mac recovery is recorded in
  `vm/inventory/mac-vms.json`, `vm/inventory/toolchains.json` and
  `docs/engineering/SCOOPAGEDDON-MAC-RESCUE.md` (commit `00caae94`). R2 found
  7 thin wrappers that duplicate existing repository helpers and 8 destructive
  branch-cleanup scripts archived privately only; no Mac wrapper was promoted
  into `scripts/`.
- `tooling-manifest.tsv` is the unified TSV view across Fedora R3, handset R1
  and pre-existing rows; the R1 JSON manifests remain authoritative for their
  detailed device paths and collection timestamps. R2 supplied VM/toolchain
  inventories rather than script entries.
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


## R1 handset rescue addition


This tree consolidates recovered Nuxel source tooling. The authoritative originals are preserved outside Git in `~/x/nuxel-scavenge-vault/`; copied tools here are reviewable, sanitized-at-import entries with provenance in `scripts/manifests/tooling-provenance.json`.

## Safety
The physical handset is read-only during rescue. Recovered tools are not auto-trusted: inspect, select an explicit target, and use dry-run/preflight before live hardware actions. No cleanup or rollback is performed by this collection.

## Categories
- `boot/`: boot-chain inspection, startup guards, image/build helpers, and manifests.
- `camera/`: ISP, sensor, capture, and preview diagnostics/build helpers.
- `fingerprint/`: TEEGris/Gatekeeper diagnostics, native backend, authorization-window tooling, and regression helpers.
- `gnss/`, `nfc/`, `audio/`, `telephony/`, `gpu/`, `sensors/`, `networking/`, `power/`: subsystem diagnostics and qualification helpers.
- `recovery/`, `deploy/`, `monitoring/`, `diagnostics/`, `qualification/`, `maintenance/`: operational wrappers and manifests.
- `archive/`: preserved historical variants not selected as the active implementation.
- `manifests/`: machine-readable inventory, provenance, boot chain, cleanup candidates, and qualification results.

## Verification levels
`source-preserved`: byte-for-byte copied and syntax checked. `source-reviewed`: reviewed for obvious secrets and destructive behavior. `offline-validated`: passed local syntax/tests. `physically-qualified`: not claimed by this rescue mission.

## Device support
Primary: Galaxy S10+ (`beyond2lte`, SM-G975F). Secondary source-backed: Galaxy S10 (`beyond1lte`/`beyond1ltexx`), not physically verified here.

## Provenance and limitations
Each tool's original device path, collection timestamp, SHA-256, and classification is in `scripts/manifests/`. Large binaries, raw partition images, EFS/RPMB/secure-storage contents, credentials, and vendor-opaque bootloader stages are intentionally kept out of Git. Collection was bounded and staged; universal handset completeness is not claimed.

## R1B final handset delta additions

The final bounded handset delta sweep added seven active source tools whose
contents were unique or canonical against the R1 vault and current repository:

- [`shell/nuxel-camera-native/nuxel_camera_caps.py`](../shell/nuxel-camera-native/nuxel_camera_caps.py) — shared schema-v2
  camera capability model loader (exact duplicate retained at canonical path).
- [`shell/nuxel-camera-portal/nuxel_camera_prefs.py`](../shell/nuxel-camera-portal/nuxel_camera_prefs.py) — versioned
  per-role camera preference store (exact duplicate retained at canonical path).
- [`shell/nuxel-camera-portal/nuxel_camera_switch.py`](../shell/nuxel-camera-portal/nuxel_camera_switch.py) — seventeen
  ordered camera switch boundaries with injectable hardware doubles (exact duplicate retained at canonical path).
- [`boot/nuxel-cpbootd-manifest-check.sh`](boot/nuxel-cpbootd-manifest-check.sh)
  — read-only manifest SHA-256 preflight.
- [`networking/nuxel-zerotier-trust.py`](networking/nuxel-zerotier-trust.py) —
  scoped ZeroTier nftables helper; dry-run by default.
- [`audio/nuxel-cs35.py`](audio/nuxel-cs35.py) — CS35L40/41 I2C diagnostic
  helper.
- [`gpu/nuxel-fb-snap.py`](gpu/nuxel-fb-snap.py) — framebuffer snapshot to PNG.

Every imported tool's source path, SHA-256, safety class, and verification
record is in `scripts/manifests/tooling-provenance.json`,
`scripts/manifests/tooling-inventory.json`, `scripts/tooling-manifest.tsv`, and
`scripts/manifests/cross-source-rescue-manifest.json`.

The Fedora archive was safely extracted into an isolated staging directory,
reconciled 90/90 inventory rows, and preserved privately under
`~/x/nuxel-scavenge-vault/fedora/` without overwriting originals. The original
archive and staging directory are ignored and were not committed. The final
disposition is in `scripts/manifests/cross-source-rescue-manifest.json`
(`SCOOPAGEDDON` **100% complete** for this bounded rescue); further VM
reconstruction and qualification are explicitly out of scope.
