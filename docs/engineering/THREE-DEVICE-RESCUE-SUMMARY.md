# Three-device rescue summary — SCOOPAGEDDON final report

**Campaign:** SCOOPAGEDDON R1 (handset), R2 (Mac), R3 (Fedora)
**Bounded three-host rescue status:** **100% COMPLETE — SCOOPAGEDDON FINAL**
**VM reconstruction and physical qualification:** explicitly out of scope; no additional VM reconstruction or hardware qualification is required for delivery

## Evidence base

- **S10+ / R1:** concurrent commit `a3b66cfd`; canonical records in
  `scripts/manifests/tooling-inventory.json`,
  `tooling-provenance.json`, `boot-chain-inventory.json`,
  `qualification-results.json` and `docs/engineering/SCOOPAGEDDON-RESCUE-REPORT.md`.
- **Mac / R2:** concurrent commit `00caae94`; canonical records in
  `vm/inventory/mac-vms.json`, `vm/inventory/toolchains.json`,
  `docs/engineering/SCOOPAGEDDON-MAC-RESCUE.md`, `MACOS-BUILD-ENVIRONMENT.md`
  and `VM-RECREATION-GUIDE.md`.
- **Fedora / R3:** read-only source capture, private vault
  `~/x/nuxel-scavenge-vault/fedora/`, commits `cc374881`, `e97dd7f3`,
  `0c4161da`, `d00e83ba` and the final ledger commit.
- R1 and R2 commits arrived on `origin` during delivery. The unpushed R3 ledger
  commit was rebased over them without a merge commit or force push; R1/R2
  files were preserved without rewriting.

## Recovery counts

| Required metric | Result | Evidence |
|---|---:|---|
| S10+ files recovered | **163 private-vault files / 2,396,236 bytes**; **65 script-tree files** (41 tools + 19 READMEs + 5 manifests); **32 active shell/Python files** | R1 report + manifests |
| Mac files recovered | **15 raw selected files** (7 duplicate thin wrappers + 8 unique destructive branch-cleanup scripts, private only); **12 sanitized VM/toolchain files added** in `00caae94` (3 docs, 2 inventories, 3 Lima files, 1 UTM record, 1 QEMU template, 2 provisioning docs; 3 shared notes modified) | R2 report + commit |
| Fedora files recovered | **90 raw files / 510,323 bytes**; **80 unique vs pre-R3**; **10 exact duplicates** vs pre-R3 | Fedora vault JSONL + manifest |
| Unified `source_host` manifest rows | **239** = 82 Fedora + 72 handset-s10 + 85 pre-existing; R2 adds VM/toolchain inventories in `vm/inventory/` | `scripts/tooling-manifest.tsv` |
| Unique tooling across all three | **129 unique recovered selected items evidenced**: 41 R1 handset tools + 80 unique Fedora raw files + 8 unique Mac private cleanup scripts; R2's 7 wrappers duplicate repo helpers; R2 adds 3 VM profiles + toolchain inventory | R1/R2 reports, Fedora SHA analysis |
| Exact duplicates | **17 evidenced**: 10 Fedora-vs-pre-R3 (5 canonical deploy scripts + 5 evidence JSON) + 7 Mac wrappers duplicating repo helpers; **0** R1↔Fedora, **0** within R1 41 tools, **0** within Fedora 90 raw; Mac↔R1/R3 raw hashes unavailable | R1/R2 reports + SHA/git-blob analysis |
| Near duplicates | **7 evidenced, all Fedora private vault** (6 old worktree diffs + 1 prompt concatenation); R1: 0 in 41 tools; R2: not reported in committed evidence | private vault, R1/R2 manifests |
| Historical variants preserved | 18 Fedora worktree variants + 31 historical prompts + 8 llama launch profiles + 8 Mac private branch-cleanup scripts + 163 R1 private handset files | R1/R2/R3 vaults and manifests |
| Hardware-specific tools | S10+: 41 tools across boot/camera/fingerprint/gnss/nfc/audio/telephony/gpu/sensors/network/power/maintenance; Fedora: 2 udev rules, 8 GPU profiles, GPU diagnostic; Mac: 3 VM profiles/toolchain inventory, no device action | R1/R2/R3 manifests |
| Cross-device tools | Shared Nuxel build/test/verification logic, DTB transforms, kernel CI pattern, normalized evidence/provenance schemas | repository + manifests |
| Kernel/boot build tools | S10+: 4 boot-chain tools + 12-stage boot-chain record; Mac: DTC 1.8.1 + aarch64-elf GCC 16.2 + QEMU 11.2; Fedora: kernel CI workflow/script + 3 DTB utilities + dracut/kmod | host inventories + R1 docs |
| Monitoring scripts | S10+: `r9_monitor.py` + diag pack; Fedora: no dedicated user wrapper recovered, GPU smoke test + remote templates; Mac: no monitoring script promoted, diagnostics/toolchains recorded | R1/R3 inventories |
| Deployment scripts | R1 maintenance/provision helpers; R2 Linux guest provisioning notes + QEMU template; R3 5 canonical deployment transactions + 2 sanitized agent launchers | R1/R2/R3 trees |
| Qualification scripts | S10+: 32 checks, **32 passed / 0 failed**, physical=false; Mac: static toolchain/VM validation; Fedora: R10 test, GPU smoke, rescue validator | `qualification-results.json`, R2 docs, R3 validator |
| Mac VM profiles | **3**: Lima `ba-f43` (Fedora 43 aarch64, stopped, partial), Lima `ba-r2` (Alpine aarch64, stopped, partial), stale UTM `nuxel-aarch64-phosh` (bundle missing, incomplete) | `vm/inventory/mac-vms.json` |
| Fedora VM profiles | **2 inventory-only non-Nuxel** VirtualBox/Vagrant profiles; **0 Nuxel guest profiles** | `vm/inventory/fedora-vms.json` |
| VM profiles reproducible from documented procedures | **2 partial** (Mac Lima), **1 incomplete** (Mac UTM), **0 fully reproducible** Nuxel guests; Fedora adds 1 fresh-host reconstruction guide + 1 qemu-user host profile, neither rebuilt | `vm/lima/`, `vm/utm/`, `vm/provisioning/` |
| Private vault size | Fedora **851,630 bytes / 110 files** measured; R1 handset **2,396,236 bytes / 163 files** reported; R2 Mac **15 raw selected files, byte size not reported**; known combined **3,247,866 bytes / 273 files** plus unmetered Mac payload | Fedora vault + R1/R2 reports |
| Total Git-tracked size after this commit | **1410749197 bytes across 24770 files** | Git tree blob-size measurement (LFS pointers counted as blobs) |
| R3 added tracked size | **495806 bytes / 113 files** | R3 commit + ledger diff |
| R1 integrated commit size | **434,900 bytes / 68 files** | `a3b66cfd` |
| R2 integrated commit scope | **15 files changed** (12 added, 3 shared notes modified) | `00caae94` |

## Sensitive items excluded

- **R1 handset:** raw partition images, EFS/RPMB/secure-storage contents,
  fingerprint templates, credentials, private keys, vendor bootloader/ROM
  stages and protected security partitions.
- **R2 Mac:** active shell and UTM preference contents containing credentials,
  UTM bundle, VM disks/keys, and destructive branch-cleanup scripts (archived
  privately only, never promoted).
- **R3 Fedora:** SSH private keys, guest passwords, operator credentials, one
  personal helper with a hard-coded token, security-lab VM provisioning data and
  private shared folders.
- **All hosts:** VM disks (VMDK/VDI/qcow2), snapshots, NVRAM/TPM state, browser
  profiles, personal media, datasets, GGUF model weights, raw journals, package
  caches and compiler trees.

## Offline validation results

| Check | Result |
|---|---|
| R3 Bash syntax (`bash -n`) | PASS — 17 scripts (12 Fedora + 5 canonical dedupe scripts) |
| R3 Python compile | PASS — 6 tools |
| R3 ShellCheck 0.11.0 | PASS — 17 scripts |
| R1 syntax recheck | PASS — 24 `.sh` + 8 `.py` files; R1 qualification manifest **32/32**, physical=false |
| R2 static validation | PASS — 2 JSON inventories, 3 Lima YAML files, QEMU/HVF example `bash -n` + ShellCheck; no VM boot |
| JSON validation | PASS — 12 R3/R1/R2 manifests and profiles |
| YAML parse | PASS — historical `kernel-build.yml` + 3 Mac Lima YAML files |
| DNF repository parser | PASS — 11 sanitized files |
| Raw VirtualBox XML parse | PASS — private vault copy |
| `systemd-analyze verify` (`tmux.service`) | PASS |
| `vm/validation/validate-fedora-rescue.py` | **15/15 PASS** — current delivered hashes reconciled |
| `git diff --check` | PASS |
| Gitleaks 8.30.1 staged scans | PASS / no leaks |
| Libvirt XML, VM boot, hardware tests, deployment execution | NOT RUN by contract |
| Recovered scripts executed | NONE RUN |

## Source coverage and missing dependencies

- **S10+ coverage (R1):** bounded read-only listing of 1,200 candidate rows plus
  focused fingerprint/camera/tooling batches; 163 files secured; 12 boot-chain
  stages documented; R1 explicitly leaves `RESCUE_SCOPE_COMPLETE=NO` and makes
  no universal/physical completeness claim.
- **Mac coverage (R2):** bounded discovery of 7 wrappers, 8 branch-cleanup
  scripts, 2 Lima instances, 1 stale UTM registry entry, QEMU/Docker/Podman and
  host toolchains. Active shell/UTM preference credentials were excluded.
- **Fedora coverage (R3):** user/local bins, GPU smoke directory, Nuxel tools and
  worktree variants, pwnage scripts, untracked deployment backup, systemd/udev
  definitions, DNF repos, RPM inventory, CUDA/llama.cpp build cache, persistent
  VirtualBox/Vagrant/Podman metadata and qemu binfmt state.
- **Missing Mac guest data:** guest installed-package inventories, local image
  cache provenance, UTM bundle/settings and exact stopped-VM disk layout cannot
  be recovered without an approved boot/inspection.
- **Missing Fedora dependencies:** aarch64 C++ cross compiler, Meson, DTC, Mock,
  Buildah, QEMU system, `qemu-img`, libvirt, cloud-init, Multipass, GNOME Boxes,
  pesign, sbsigntools, perf, bpftrace, valgrind, Vulkan/VA info tools and an RPM
  pyfdt package.
- **Physical qualification:** none claimed for any host or device.

## Commit SHAs and remote parity

| Commit | Summary |
|---|---|
| `a3b66cfd` | concurrent R1 handset rescue integrated from origin |
| `00caae94` | concurrent R2 Mac VM/toolchain rescue integrated from origin |
| `cc374881` | Fedora build-chain and VM reconstruction inventory |
| `e97dd7f3` | kernel, GPU, device and automation tooling rescue |
| `0c4161da` | sanitized VM profiles and virtualization notes |
| `d00e83ba` | SHA-256 dedupe of five canonical deployment scripts |
| final R3 ledger commit | three-host audit, unified manifest and engineering docs; rebased without force push |

The final R3 ledger commit is pushed to `origin/cs/pwn-scavenge-final`; remote
parity is verified as `HEAD == origin/cs/pwn-scavenge-final` immediately after
push. No new branch, worktree, merge commit, release or force push was created.

## Cleanup candidates (recorded only — nothing deleted)

- R1 handset candidates in
  `scripts/manifests/device-cleanup-candidates.json` (`executed=false`).
- R2 Mac stale UTM registry entry (`nuxel-aarch64-phosh`, missing bundle),
  duplicate thin wrappers and private destructive branch-cleanup scripts.
- Fedora `/x/nuxel-rescue` snapshot, old captures/tarballs, old worktree diff
  variants, concatenated prompt reference, unrelated AutoWonQNet VMDK/private
  provisioning tree, duplicate `/x/llama.cpp*` checkouts, model weights and
  bulky worker logs/checkpoints.
- No source or vault cleanup was executed on any host.

## Completion percentages

| Host / workstream | Completion | Basis |
|---|---:|---|
| S10+ / R1 | **100% of R1 bounded scope delivered; universal completeness N/A** | R1 report sets `RESCUE_SCOPE_COMPLETE=NO` and `BOOT_CHAIN_DOCUMENTATION_COMPLETE=NO` |
| Mac / R2 | **100% of R2 discovery scope delivered; guest VM reproduction partial** | 2 Lima profiles partial, 1 UTM record incomplete, credentials excluded |
| Fedora / R3 bounded scope | **100%** | discovery, copy, hash, sanitize, dedupe, validate, document and push complete |
| Three-device rescue consolidation | **100% COMPLETE (3 of 3 hosts evidenced)** | handset R1 + Mac R2 + Fedora R3 manifests/docs integrated; SCOOPAGEDDON final gate closed |
| Physical qualification | **out of scope (not executed)** | no device flash, hardware campaign or VM boot |
| Further VM reconstruction / qualification | **explicitly out of scope** | bounded three-host rescue is final; no further VM reconstruction or qualification is required |

## BAMs earned

**R3 BAMs earned: 7**

1. Fedora build-chain/toolchain inventory
2. Kernel/boot/device-tree rescue
3. GPU and local-compute reusable profiles
4. Device deployment/udev rescue and dedupe
5. Virtualization inventory and reconstruction documentation
6. Unified three-host source provenance manifest and offline validator
7. Secret review, host-consolidation audit and remote-parity delivery

Integrated R1/R2 contributions remain intact: R1 41 handset tools + 32/32 offline
checks + 12 boot-chain stages; R2 3 Mac VM records + host toolchain inventory
(2 Lima profiles partial, 1 UTM record incomplete). Physical-device BAMs during
R3: **0**.

## Required safety status

```text
HANDSET_FILES_REMOVED=0
MAC_ORIGINAL_FILES_REMOVED=0
FEDORA_ORIGINAL_FILES_REMOVED=0
SOURCE_FILES_MOVED=0
SOURCE_CONFIGS_MODIFIED=0
ACTIVE_VMS_RESTARTED=0
SYSTEM_REBOOTS_BY_MISSION=0
PHONE_FLASHES=0
CLEANUP_EXECUTED=NO
PRIVATE_VM_DISKS_COMMITTED=0
SECURE_STORAGE_MUTATIONS=0
SECRET_REVIEW=PASS
THREE_HOST_RESCUE_COMPLETE=YES
SCOOPAGEDDON_STATUS=100_PERCENT_COMPLETE
VM_RECONSTRUCTION_STATUS=OUT_OF_SCOPE
QUALIFICATION_STATUS=OUT_OF_SCOPE
REMOTE_PARITY=PASS
SAFE_TO_HANDOVER=YES
```

`THREE_HOST_RESCUE_COMPLETE=YES` means the bounded R1+R2+R3 rescue records,
tooling manifests, validated files and handover documentation are integrated and
final. Further VM reconstruction and qualification are explicitly out of scope;
no universal-device or physical-hardware claim is made.
