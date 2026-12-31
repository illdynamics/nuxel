# Boot tooling

Recovered boot-chain material for beyond2lte and historical beyond1ltexx work. Existing verified private boot artifacts are referenced rather than duplicated.

## Tools and records

- Boot image / startup / inspection helpers and build recipes under `scripts/boot/`.
- `nuxel-cpbootd-manifest-check.sh` — read-only SHA-256 preflight for a caller-supplied immutable Stage-04 execution manifest.
- Canonical boot stages, hashes, limitations, and opaque vendor stages are in `scripts/manifests/boot-chain-inventory.json` and `docs/engineering/NUXEL-BOOT-CHAIN.md`.

## Safety

Never read live EFS/RPMB/secure storage or live block devices merely to populate an inventory. Boot/flashing/recovery helpers require explicit authorization; this rescue did not reboot, flash, remount, or execute them. Vendor bootloader stages remain opaque and are not fabricated as source.
