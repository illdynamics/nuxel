# SCOOPAGEDDON R1B — final triple-source acceptance ledger

**Mission:** SCOOP01B / THE ULTIMATE TRIPLE SCOOPER FINAL EXTERMINATOR
**Feature branch:** `cs/pwn-scavenge-final`
**Scope:** handset (`nuxel-s10`, beyond2lte), MacBook M1 Max, Fedora 43 archive
**Final status:** **100% COMPLETE — SCOOPAGEDDON FINAL**
**VM reconstruction:** `VM_RECONSTRUCTION_REQUIRED=NO`, `VM_RECONSTRUCTION_STATUS=OUT_OF_SCOPE`
**Qualification:** `QUALIFICATION_STATUS=OUT_OF_SCOPE` (no further VM or physical qualification is required)
**Safety:** read-only collection, private preservation, offline validation; no handset, Mac, or Fedora source cleanup or deployment was executed.

## 1. Source evidence

### SCOOP01 handset baseline (verified, historical)

- Private vault: `~/x/nuxel-scavenge-vault/device-originals/`.
- `163 / 163` manifest records exist and match their SHA-256 digests; `2,396,236` bytes per R1 manifest.
- `41 / 41` R1 imported script-tree tools still match their recorded SHA-256 values.
- Existing R1 offline report: `32 / 32` syntax/static checks passed; physical qualification is **false**.
- Active sources include fingerprint (`r9_monitor.py`, `fingerprint_provider.py`, `native_tee_backend.py`, `teegris-client.c`), camera M18–M24 utilities, GNSS/NFC/audio/telephony diagnostics, boot-chain helpers, and manifests.
- The original R1 collection was bounded and declared `RESCUE_SCOPE_COMPLETE=NO`.

### SCOOP02 Mac reconciliation (complete for documented non-VM scope)

- Mac private vault contains 22 checksum-verified files (`22 / 22`, no missing files, no mismatches).
- Seven exact wrappers duplicate repository helpers; eight destructive historical cleanup scripts remain private-only.
- Existing Mac host/toolchain inventory and non-VM report are preserved. No broad Mac rediscovery was repeated and no VM environment was inspected or reconstructed.

### SCOOP03 Fedora archive reconciliation

- Supplied archive: `./scoop03-nuxel-scavenge-vault.tar.gz`.
- Size: **176,763 bytes**; SHA-256: `8ca49a3bd4348f6aa4b4b2f297367298e8bcbb0bb9f09feeb98e2c0eed8da158`.
- `gzip -t` integrity: **PASS**.
- Archive member inventory: 169 members = 110 regular files + 59 directories; 0 symlinks, 0 hardlinks, 0 device/special files; no absolute paths, parent traversal, or oversized members.
- Safe extraction: `.scoop03-import-staging/`, mode 0700, path-confined extraction using Python `tarfile` `data` filter; immutable permissions were not restored and no extracted code was executed.
- Extracted regular files: **110**; total bytes: **851,630**.
- Raw Fedora selection: **90** files / **510,323** bytes.
- The archive's `fedora-copied-files.jsonl` rows reconcile **90 / 90** by vault path, size, and SHA-256: **0 missing, 0 mismatches, 0 extra files**.
- 27 raw files are byte-identical to existing repository paths; 63 raw files are unique against the pre-import tree and are represented by the existing R3 import/private-only disposition. No second duplicate copy was introduced.
- All 110 extracted files, plus the original archive, were copied to the private vault under `~/x/nuxel-scavenge-vault/fedora/` without overwriting pre-existing originals.
- The original archive remains in the worktree, is excluded from Git by `.gitignore`, and is not deleted.

## 2. Final handset delta sweep (SCOOP01B)

A bounded, read-only discovery covered `/root/`, `/usr/local/bin/`, `/usr/local/sbin/`, `/usr/libexec/nuxel/`, `/usr/lib/nuxel/`, `/opt/nuxel/`, `/etc/nuxel/`, `/var/lib/nuxel/`, and known scratch/build directories. No unrestricted `find /` and no remote temporary files were used.

- Scoped live metadata inventory: **4,238** files; selected bounded source/config hash set: **720** files / **9,811,052** bytes.
- `692` selected contents differed from the R1 private originals; `337` selected files exactly match an existing repository content hash.
- Files needing independent safety review were streamed to the local private staging copy (24 files); none were executed.
- Newly inspected streamed candidates: **24**; **3** exact camera-module duplicates matched new main canonical files and were deduplicated; newly imported active tools in this delta: **4** (see table).
- Remaining delta consists of runtime state/evidence, generated reference/protocol files, pre-existing source variants, historical backup variants, or private-only unsafe helpers. Explicit dispositions are in `scripts/manifests/cross-source-rescue-manifest.json`.
- No handset file was deleted, moved, modified, rebooted, flashed, remounted, or reconfigured.

| New repository path | Source device path | Disposition | Safety / verification |
|---|---|---|---|
| `shell/nuxel-camera-native/nuxel_camera_caps.py` (canonical) | `/usr/lib/nuxel/nuxel-camera-native/nuxel_camera_caps.py` | EXACT_DUPLICATE | shared capability-model loader; hash + syntax PASS; no duplicate copy retained |
| `shell/nuxel-camera-portal/nuxel_camera_prefs.py` (canonical) | `/usr/lib/nuxel/nuxel-camera-native/nuxel_camera_prefs.py` | EXACT_DUPLICATE | versioned preference store; hash + syntax PASS; no duplicate copy retained |
| `shell/nuxel-camera-portal/nuxel_camera_switch.py` (canonical) | `/usr/lib/nuxel/nuxel-camera-native/nuxel_camera_switch.py` | EXACT_DUPLICATE | injectable hardware-double transaction logic; hash + syntax PASS; no duplicate copy retained |
| `scripts/boot/nuxel-cpbootd-manifest-check.sh` | `/usr/libexec/nuxel/nuxel-cpbootd-manifest-check.sh` | IMPORTED_ACTIVE_TOOL | read-only manifest SHA-256 preflight; `bash -n` PASS |
| `scripts/networking/nuxel-zerotier-trust.py` | `/usr/libexec/nuxel/nuxel-zerotier-trust.py` | IMPORTED_ACTIVE_TOOL | sanitized reusable copy; dry-run by default, changes only with explicit `--apply`; syntax PASS |
| `scripts/audio/nuxel-cs35.py` | `/usr/local/bin/nuxel-cs35.py` | IMPORTED_ACTIVE_TOOL | codec I2C diagnostic; syntax + static review PASS; requires explicit hardware/root |
| `scripts/gpu/nuxel-fb-snap.py` | `/usr/local/bin/nuxel-fb-snap.py` | IMPORTED_ACTIVE_TOOL | framebuffer PNG snapshot helper; syntax + static review PASS; requires explicit device path |

Historical/unsafe helpers such as `nuxel-rx.py` (writes arbitrary returned paths), PERF18C rollback/watchdog scripts (service mutation), and OPXL deathwatch/snapshot loops (unbounded monitoring) remain private-only and are not presented as safe production tools.

## 3. Subsystem reconciliation

| Domain | Existing / recovered coverage | Remaining scope note |
|---|---|---|
| Camera | 5-sensor/CSI/ISP/DMA-BUF/render/qualification source and M18–M24 helpers, including the three new M24 camera model/switch modules | No live qualification performed; physical M24 gates remain outside rescue |
| Fingerprint | `r9_monitor.py`, `fingerprint_provider.py`, native TEE backend, TEEGris client, gatekeeper/authorization/enrollment helpers | No authentication secrets or secure-storage contents copied |
| GNSS | BCM47752/SSP/MEIF/RPC/lifecycle/acquisition source and diagnostics | No live GNSS execution |
| NFC | S3NRN82/NCI/RF/HCE/APDU diagnostics and source | No NFC storm driven by rescue |
| Audio / telephony | ALSA/PipeWire/WirePlumber diagnostics, CS35 helper, call/audio routing and recovery source | No calls, routing changes, or service restarts |
| Graphics | EGL/Panfrost/Wayland/Phoc/DMA-BUF/MemFd/zero-copy helpers and framebuffer snapshot tool | No GPU/display qualification executed |
| Boot | boot image construction, kernel/build tasks, DTB/DTBO, initramfs, startup helpers, read-only manifest check, 12-stage boot-chain inventory | Vendor-controlled stages remain opaque; existing known-good artifact references preserved |
| System / networking | diagnostics, profiling, firewall/ZeroTier helper, deploy/rollback source and manifests | Device routing/service changes excluded; no cleanup |

Existing `scripts/boot/`, `scripts/manifests/`, R1/R2/R3 reports, `NUXEL-BOOT-CHAIN.md`, `NUCLEAR-TOOLING-INTEGRATION.md`, and VM documentation remain preserved. VM docs were not modified by this delta.

## 4. Deduplication and private preservation

Exact duplicate rules used SHA-256 first, then source comparison for near duplicates:

- R1 private records: **163** unique records; vetted R1 imported tools: **41** unique tool hashes.
- R2 private records: **22** hash-verified files; 7 wrapper duplicates and 8 private cleanup scripts documented.
- R3 archive: **110** extracted files; **90** raw selection rows; **27** exact repository matches across the 90 raw files; no raw files left silently unreconciled.
- R1B delta: **24** newly inspected files; **4** imported; **3** exact duplicates of new main canonical camera modules; **17** private-only/unrelated.
- The native current-tree comparisons intentionally preserve meaningful platform/device variants rather than replacing newer main implementations.

All raw originals remain outside Git under `~/x/nuxel-scavenge-vault/`. The archive, staging directory, raw/private files, and VM material are excluded from the commit.

## 5. Cleanup candidate manifest

`scripts/manifests/device-cleanup-candidates.json` is updated with the final sweep's inspected directories, preservation locations, dependency uncertainty, and `SAFE_CANDIDATE_AFTER_APPROVAL` / `REQUIRES_DEPENDENCY_VERIFICATION` / `REQUIRES_ADDITIONAL_RESCUE` / `PROTECTED_DO_NOT_DELETE` classifications. **Cleanup executed: NO**. A directory is never classified safe merely because scripts were copied.

## 6. Validation and secret review

Offline validation is limited to static/mocked checks; no recovered hardware, deployment, recovery, flashing, cleanup, or VM action was run.

- New Python syntax: 6 tools **PASS**; new shell syntax: 1 script **PASS**.
- Existing R1/R2/R3 evidence: R1 `32/32`, R2 static checks PASS, R3 `15/15` validator PASS; historical reports re-read and retained.
- JSON/JSONL manifest parsing: **PASS**.
- SHA-256: R1 `163/163`, R1 imported `41/41`, R2 `22/22`, R3 raw inventory `90/90`; all **PASS**.
- Gitleaks/secret pattern review plus targeted inspection found no credentials, private keys, tokens, personal data, or forbidden protected storage in newly staged content; **SECRET_REVIEW=PASS**.
- `git diff --check`, staged artifact list, and remote parity are checked before delivery.

Physical qualification: **not claimed**. No VM reconstruction is required or performed. SCOOPAGEDDON is marked **100% complete** for the bounded three-host rescue; further VM reconstruction and qualification are explicitly out of scope.

## 7. Known environment limitation

The `/Users/wicked/x/nuxel-scavenge-final` checkout is a worktree with limited remaining host disk headroom; the 173 KiB archive and 0.98 MB extraction were safely staged locally, and no large binary, raw image, or VM artifact was introduced into Git. The handset was busy but no physical qualification process was interrupted.


## 8. Final disposition

`SCOOPAGEDDON_STATUS=100_PERCENT_COMPLETE`
