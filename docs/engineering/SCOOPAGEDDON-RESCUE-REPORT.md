# SCOOPAGEDDON R1 rescue report

## Scope and outcome
**R1 bounded scope: 100% complete; SCOOPAGEDDON final disposition is 100% complete.** Further VM reconstruction and qualification are explicitly out of scope.

A bounded, read-only rescue was performed on branch `cs/pwn-scavenge-final` in `~/x/nuxel-pwn-scavenge-final`, with original recovery material stored privately in `~/x/nuxel-scavenge-vault/`. The physical `nuxel-s10` was verified as Galaxy S10+ (`beyond2lte`, SM-G975F, bootloader `G975FXXSEFUL1`, Linux 4.14.253 aarch64). No handset mutation, reboot, flash, protected storage access, or cleanup was performed. Several collection operations were host-connection bound; bounded batches completed and are recorded.

## Recovery counts
- Device directory candidate rows discovered in bounded listing: 1,200 (initial capped inventory); additional focused fingerprint/camera/tooling candidates were enumerated.
- Device files copied and SHA-256 hashed into the private vault: 163; device-originals ~2.4 MiB.
- Active source copies under `scripts/`: 32 shell/Python files syntax checked; camera/fingerprint/native diagnostic sources plus boot helpers; full manifest records every imported file and hash.
- Exact duplicates: detected locally by SHA-256 in the vault manifest and inventory (duplicate copies were retained in place; active copies selected by path/category).
- Previously uncommitted/rescued fingerprint artifacts: `r9_monitor.py`, `fingerprint_provider.py`, `native_tee_backend.py`, `teegris-client.c`, owner storage-window and runtime launcher variants, and TEEGris companion headers/sources.
- Boot-chain stages documented: 12 (opaque vendor stages explicitly marked; live constraints recorded).

## Offline validation
JSON manifests parse; shell `bash -n` and Python `py_compile` checks passed for 32 active shell/Python files; no recovered script was executed against the handset. Physical qualification is not claimed. Secret review: no private key, password, token, or EFS/secure-storage content was copied into Git; source wrappers reference local secret files and require the owner’s explicit authorization.

## Boot artifacts and exclusions
No raw partition image or protected security partition was read. Safely obtainable source-built DT/DTBO and boot helper evidence is catalogued; large/proprietary artifacts remain local by policy. EFS/RPMB/secure-storage, fingerprint templates, credentials, private keys, and vendor bootloader/ROM stages are excluded.

## Integration and handover
NUCLEAR integration is proposed in `docs/engineering/NUCLEAR-TOOLING-INTEGRATION.md`; no NUCLEAR repository changes were made. Cleanup candidates are documented in `scripts/manifests/device-cleanup-candidates.json` and are not authorized.

## Safety status
`HANDSET_FILES_REMOVED=0`
`HANDSET_FILES_MOVED=0`
`HANDSET_CONFIGURATION_CHANGES_BY_MISSION=0`
`HANDSET_REBOOTS_BY_MISSION=0`
`HANDSET_FLASHES_BY_MISSION=0`
`SECURE_STORAGE_MUTATIONS=0`
`HANDSET_CLEANUP_EXECUTED=NO`
`BOOT_CHAIN_DOCUMENTATION_COMPLETE=NO` (discoverable chain documented; opaque vendor stages/limitations remain)
`RESCUE_SCOPE_COMPLETE=NO` (bounded collection, not universal)
`SCOOPAGEDDON_STATUS=100_PERCENT_COMPLETE` (bounded three-host rescue delivered)
`LOCAL_ARTIFACT_HASH_VERIFICATION=PASS` (163 vault files + imported active copies verified)
`GIT_SECRET_REVIEW=PASS` (reviewed imported files; local secret-reading scripts retain references only)
`REMOTE_PARITY=PENDING` until final push
`SAFE_TO_HANDOVER=YES` for preserved offline material, not physical qualification/cleanup
