# SCOOPAGEDDON R3 — Fedora rescue ledger

**Campaign:** SCOOPAGEDDON R3 / FEDORAGEDDON
**Branch:** `cs/pwn-scavenge-final`
**Worktree:** `/x/nuxel-pwn-scavenge-final` (`~/x/nuxel-pwn-scavenge-final`)
**Source:** Fedora 43 engineering laptop, executed locally as a read-only source
**Private vault:** `~/x/nuxel-scavenge-vault/fedora/`

## Connectivity and concurrent integration

The R3 executor ran directly on the Fedora source host. The source was therefore
read locally instead of over SSH; no IP address was invented and no networking
was modified. No Mac host, Mac worktree, R1/R2 manifest or existing
`~/x/nuxel-scavenge-vault` was present at the start of Fedora capture, so the
Fedora vault was created at the requested path on the available host.

Two concurrent rescue commits arrived on `origin` during delivery:

- `a3b66cfd` — R1 handset rescue (65 script-tree files, 41 inventory tools, 163
  private-vault handset files / 2,396,236 bytes reported, 32/32 offline checks,
  12 boot-chain stages)
- `00caae94` — R2 Mac VM/toolchain rescue (7 duplicate wrappers + 8 destructive
  branch-cleanup scripts archived privately, 3 VM records, macOS toolchain
  inventory, 12 sanitized Git additions plus 3 shared provisioning note edits)

The unpushed R3 ledger commit was rebased over those commits without creating a
merge commit or force push. R1/R2 source files were preserved, not rewritten.

Consequences:

- Fedora collection is grounded in direct read-only observations.
- R1 handset and R2 Mac evidence is integrated by reference; R3 did not
  recollect, alter or delete either rescue's files.
- Deduplication was proven against the Fedora pre-R3 checkout, R1 script tree
  and R2 report: Fedora has 10 exact duplicates against pre-R3, 0 exact
  duplicates with R1's 65 script files; R1's 41 tools are unique; R2 reports 7
  thin wrappers duplicating existing repo helpers and 8 unique destructive
  branch-cleanup scripts archived privately. Exact Mac-vault hashes were not
  available to R3.
- The existing `scoop03.md` prompt input and ignored `scoop03-run.log` were left
  untouched and not committed.

## Discovery coverage

Scoped locations inspected read-only:

- `~/bin`, `~/.local/bin`, `~/gpu_smoke`, `~/nuxel-rescue`, `~/s10plus-backup`
- `/x/nuxel-tools`, `/x/nuxel-old`, `/x/nuxel-r10-work`,
  `/x/nuxel-untracked-backup`, `/x/nuxel-pwnage-runs`, `/x/llama.cpp`
- `/usr/local/bin`, `/usr/local/sbin`
- `/etc/systemd/system`, `~/.config/systemd/user`, `/etc/udev/rules.d`,
  `/usr/lib/udev/rules.d`
- `/etc/yum.repos.d`, `/etc/os-release`, kernel/package metadata
- VirtualBox/Vagrant/Podman persistent VM metadata
- `source_host=fedora` scoped file selection; no unrestricted `/`, `/home`,
  `/usr`, `/var` or `/proc` traversal

Excluded by contract: private keys, credentials/tokens, browser profiles,
personal media, package caches, compiler output, Node module trees, journals,
swap/hibernation, model weights, VM disks and firmware/build archives.

## Recovery totals

- **90 raw selected files** copied into the Fedora private vault (`510,323`
  bytes).
- **80 of 90 raw files unique** relative to the pre-R3 repository tree by exact
  git blob hash; **10 exact duplicates** were detected (5 canonical deployment
  scripts already tracked + 5 evidence JSON/checksum files).
- Fedora private vault after inventory capture: **110 files, 851,630 file
  bytes** (`du -sh`: `1.2M`).
- Unified tooling manifest: **232 rows**:
  - **82 `source_host=fedora`** rows (72 origin-hash rows + 10 generated R3 docs)
  - **65 `source_host=handset-s10`** rows from integrated R1 commit `a3b66cfd`
    (41 provenance-backed tools + 19 category READMEs + 5 manifests)
  - **85 `unattributed-existing`** rows present before rescue work
- R2 Mac additions are inventoried under `vm/inventory/mac-vms.json` and
  `vm/inventory/toolchains.json`; R2 did not promote Mac scripts into
  `scripts/`.
- R3 commits through the dedupe milestone add **109 files, 431,043 bytes**; the
  final R3 ledger commit adds four engineering documents and integration edits.
- Integrated R1 commit `a3b66cfd` adds **68 files / 434,900 bytes**.
- Integrated R2 commit `00caae94` changes **15 files (12 added, 3 shared notes
  modified)**, including two inventory JSONs, three Lima files, one UTM record,
  one QEMU/HVF template, three docs and provisioning notes.

### Recovered categories

| Category | Count | Disposition / safety |
|---|---:|---|
| Device-tree pyfdt utilities | 3 | committed, shebang sanitized, `SAFE_OFFLINE` |
| GPU llama.cpp launch profiles | 8 | committed, host/model paths sanitized, no weights, `SAFE_LOCAL_ONLY_NO_WEIGHTS` |
| GPU smoke test | 1 | committed, hard-coded write removed, `SAFE_READ_ONLY_DEFAULT` |
| llama.cpp CMake evidence | 1 | committed, sanitized excerpt, `SAFE_REFERENCE` |
| Kernel CI script + workflow | 2 | committed archival variant, build-only, not executed |
| Historical CS42L43 audio / NetworkManager configs | 8 | committed archival variants |
| R10 qualification test + manifest | 2 | committed archival test definition, not runnable in place |
| Historical Nuxel prompts/tools | 35 | committed (31 prompts + 4 tools/docs); queue runner `REVIEW_REQUIRED` |
| Agent queue launchers | 2 | committed sanitized, `REVIEW_REQUIRED`, not executed |
| Device deployment transactions | 5 | exact duplicates of existing evidence paths; canonical paths recorded, `UNSAFE_DEVICE_MUTATION` |
| Android/Heimdall udev rules | 2 | committed, host-config review required |
| Remote access helpers | 3 | sanitized templates, `REVIEW_REQUIRED` |
| Old diff variants | 6 | private vault only (near duplicates) |
| Concatenated prompt reference | 1 | private vault only (near duplicate) |
| VM raw config | 1 | private vault only; sanitized inventory/profile in Git |
| Device evidence text | 2 | private vault only |

## Deduplication and historical variants

- **Exact duplicates within Fedora raw selection:** 0 duplicate groups.
- **Exact duplicates against pre-R3 repo:** 10 raw files (5 deployment scripts
  already at `docs/beta-finalization/live/evidence/deploy-20261104T112828+0100/scripts/`
  and 5 deployment evidence JSON/checksum files). The duplicate copies were not
  retained in Git; the manifest points at the canonical paths.
- **Cross-host:** 0 exact duplicates between R1's 65 script files and Fedora's
  90 raw files; R1's 41 tool hashes are unique. R2 reports 7 duplicate Mac
  wrappers and 8 unique branch-cleanup scripts in its private vault; exact
  Mac↔R1/R3 hash comparison was not possible from the available files.
- **Near duplicates:** 6 older/different `x-nuxel-old` files and the 152 KiB
  `ALL-31-REPAIR-PROMPTS-REFERENCE.md` concatenation; all retained only in the
  Fedora private vault. R1 reports 0 near duplicates in its 41 tools.
- **Historical variants preserved:** 10 unique `x-nuxel-old` files, 6 old diff
  variants, 2 R10 worktree files, 31 historical prompts, 8 model launch
  profiles, 8 Mac destructive cleanup scripts (private only), plus 163 R1
  handset vault files.

## Security review

- `SECRET_REVIEW=PASS` using Gitleaks 8.30.1 on each R3 commit plus the custom
  scan for private keys, common token prefixes, long credential assignments,
  forbidden names/suffixes, symlinks and private lab addresses.
- One unrelated personal Fedora helper containing a hard-coded token was
  excluded before any vault copy or commit.
- Two unrelated Fedora security-lab VM provisioning trees were excluded because
  they contained guest credentials, an operator SSH public-key path and private
  lab material.
- R1 excluded EFS/RPMB/secure-storage data, fingerprint templates, private keys,
  credentials and raw partition images. R2 excluded active shell/UTM preference
  contents containing credentials and did not copy any UTM bundle.
- No SSH private key, guest password, token, Secure Boot key, VM disk, NVRAM,
  TPM state, model weight, raw journal or personal file was committed.

## Incremental commits and remote parity

| Commit | Purpose |
|---|---|
| `a3b66cfd` | concurrent R1 handset rescue integrated from origin (not authored by R3) |
| `00caae94` | concurrent R2 Mac VM/toolchain rescue integrated from origin (not authored by R3) |
| `cc374881` | Fedora build-chain and VM reconstruction inventory |
| `e97dd7f3` | kernel, GPU, device and automation tooling rescue |
| `0c4161da` | sanitized VM profiles and virtualization notes |
| `d00e83ba` | SHA-256 dedupe of five canonical deployment scripts |

When `origin` advanced with `a3b66cfd` and `00caae94`, the unpushed R3 ledger
commit was rebased over them; no merge commit or force push was created. This
ledger is committed and pushed last on `cs/pwn-scavenge-final`. No new branch or
worktree, release or version bump was created. Remote parity is verified after
the final push.

## Offline validation

- R3 `bash -n` and ShellCheck 0.11.0: **PASS** on 17 scripts (12 Fedora + 5
  canonical dedupe scripts)
- R3 Python `py_compile`: **PASS** on 6 tools
- R1 syntax recheck: **PASS** for 24 `.sh` + 8 `.py` files; R1
  `qualification-results.json`: **32/32 passed**, `physical_qualification=false`
- R2 offline static checks: 2 Mac JSON manifests parse; 3 Lima YAML files parse;
  QEMU/HVF example script passes `bash -n` and ShellCheck; no VM boot claimed
- JSON validation: **PASS** on 12 R3/R1/R2 manifests and profiles
- YAML parse: historical `kernel-build.yml` plus 3 Mac Lima YAML files **PASS**
- DNF `.repo` parser: **PASS** on 11 sanitized files
- Raw `.vbox` XML parse (`xmllint --noout`): **PASS** on private vault copy
- `systemd-analyze verify`: **PASS** for `tmux.service`
- `vm/validation/validate-fedora-rescue.py`: **15/15 PASS**
- `git diff --check` and Gitleaks 8.30.1 staged scans: **PASS / no leaks**
- Unavailable checks: libvirt XML (none installed), QEMU system launch (not
  recovered on Fedora), VM boot (no host started), hardware tests, package
  installation and recovered deployment scripts (all intentionally not run)

## Final disposition

Fedora R3 bounded scope is **100% complete** and the combined SCOOPAGEDDON three-host rescue is **100% complete**. Further VM reconstruction and qualification are explicitly out of scope.

## Gaps and unverified assumptions

1. R2 Mac guest package inventories, UTM bundle/settings and local image-cache
   provenance are unavailable without an approved boot; two Lima profiles are
   partial and the UTM record is incomplete. R3 did not re-audit the Mac host.
2. R1 handset report explicitly sets `RESCUE_SCOPE_COMPLETE=NO` and
   `BOOT_CHAIN_DOCUMENTATION_COMPLETE=NO`: it is a bounded rescue, not universal
   device completeness or physical qualification.
3. No Nuxel guest VM was present on Fedora; both discovered Fedora VMs are
   unrelated security-lab systems and are excluded from rebuild.
4. No dedicated Fedora user-created monitoring wrapper was found beyond the GPU
   smoke test, remote-access templates and repository tools; profiling packages
   are mostly absent.
5. Missing Fedora build dependencies: `aarch64-linux-gnu-g++`, Meson, DTC, Mock,
   Buildah, QEMU system emulators, `qemu-img`, libvirt, cloud-init, Multipass,
   GNOME Boxes, pesign, sbsigntools, perf, bpftrace, valgrind, Vulkan/VA tools,
   and an RPM package for pyfdt.
6. Exact EVR reproducibility depends on rolling repositories and has not been
   re-test built.
7. The Fedora source host was not scanned exhaustively by design; coverage is
   the bounded engineering scope listed above.

## Cleanup candidates (recorded only — nothing deleted)

- R1 handset candidates in `scripts/manifests/device-cleanup-candidates.json`
  (`executed=false`; recorded only, not authorized)
- Fedora `/x/nuxel-rescue` historical snapshot (128 files, 4.8 MB; overlaps
  earlier handset work and private configs) and backup tarballs/captures
- Old `x-nuxel-old` diff variants in private vault after review
- `ALL-31-REPAIR-PROMPTS-REFERENCE.md` near-duplicate concatenation
- Unrelated Fedora `AutoWonQNet-v7` 47 GB VMDK and private provisioning tree
- Multiple `/x/llama.cpp*` checkouts and model weights (never Git assets)
- `/x/nuxel-pwnage-runs` bulky worker logs and historical checkpoints
- R2's 8 destructive Mac branch-cleanup scripts are private archival only and
  must not be promoted or run

No cleanup was executed on any host or in the vault.
