# Nuxel VM collection

This directory combines the existing Mac/UTM VM helpers, the Mac R2 rescue
inventory/profiles, and the Fedora R3 virtualization inventory and
reconstruction material.

## Existing files (retained untouched)

- `build-vm-image.sh`, `deploy-vm.sh`, `nuxel-vm-bootstrap.sh`,
  `nuxel-vm-snapshot.sh`, `phosh-phone-resolution.sh`
- `vm-verify-*.sh`, `utm-setup-guide.md`, `utm-state-report.md` and evidence
  reports

Those files describe the Mac ARM64/UTM workflow and were not overwritten by R3.

## Concurrent rescue additions

R1 handset rescue (`a3b66cfd`) added `scripts/` tools and boot-chain docs. R2 Mac
rescue (`00caae94`) added the `mac-vms.json`/`toolchains.json` inventories,
Lima profiles, a stale UTM evidence manifest, a placeholder QEMU/HVF template,
and macOS/Linux-guest provisioning notes. R3 Fedora rescue retained its own
distinct paths (`fedora-vms.json`, `fedora-toolchains.json`,
`provisioning/fedora-host/`, `qemu/linux-host/`, `libvirt/`, `virtualbox/`), so
no filenames collided with R2.

## Mac R2 additions

| Path | Purpose | Status |
|---|---|---|
| `inventory/mac-vms.json` | Mac virtualizers and three VM records | captured from R2 |
| `inventory/toolchains.json` | macOS 15.7.9 / M1 Max build chain | captured from R2 |
| `lima/profiles/ba-f43.yaml`, `ba-r2.yaml` | sanitized Lima/VZ ARM64 guest profiles | partial reproduction; stopped guests not booted |
| `utm/manifests/nuxel-aarch64-phosh.md` | stale UTM registry evidence | bundle missing; incomplete |
| `qemu/profiles/aarch64-vz-nuxel.example.sh` | placeholder QEMU/HVF launch template | not a recovered launch command |
| `provisioning/macos-host/`, `linux-guests/` | host/guest reconstruction notes | package names only; review before use |

## Fedora R3 additions

| Path | Purpose | Status |
|---|---|---|
| `inventory/fedora-toolchains.json` | Installed Fedora 43 build ecosystem and gaps | captured from host |
| `inventory/fedora-vms.json` | Actual Fedora virtualization installations and persistent VM configs | captured read-only |
| `libvirt/` | Libvirt domain/network rescue area | no libvirt installed; README only |
| `qemu/linux-host/` | QEMU user-mode emulation facts and future host guidance | no system VMs locally; aarch64 binfmt enabled |
| `qemu/profiles/` | Mac R2 HVF template + no recovered QEMU launch script | separate backends; no KVM equivalence |
| `virtualbox/` | Inventory-only profiles for two non-Nuxel VirtualBox/Vagrant configs | excluded from Nuxel rebuild |
| `provisioning/fedora-host/` | Host reconstruction instructions, sanitized DNF repos, package manifest, GPU worker profile | source-backed, not rebuilt |
| `provisioning/cloud-init/` | Cloud-init rescue area | no safe seed/config found |
| `provisioning/shared/` | Shared placeholder conventions | templates only |
| `validation/` | Offline validation tooling and check list | static checks only |

## Boundaries

- No VM was started, stopped, suspended or modified on any host.
- No disk image, snapshot, TPM state, NVRAM, guest credential or live memory
  state is committed.
- Mac R2 VM recreation is partial for two Lima guests and incomplete for the
  stale UTM entry; Fedora R3 recovered no Nuxel guest VM.
- Mac HVF, Fedora qemu-user, x86_64 VirtualBox and ARM64 guest profiles remain
  explicit host/backend adapters.
