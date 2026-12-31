# Nuxel VM collection

This directory combines the existing Mac/UTM VM helpers with the Fedora R3
virtualization inventory and reconstruction material.

## Existing files (retained untouched)

- `build-vm-image.sh`, `deploy-vm.sh`, `nuxel-vm-bootstrap.sh`,
  `nuxel-vm-snapshot.sh`, `phosh-phone-resolution.sh`
- `vm-verify-*.sh`, `utm-setup-guide.md`, `utm-state-report.md` and evidence
  reports

Those files describe the Mac ARM64/UTM workflow and were not overwritten by R3.
No R1/R2-specific manifest was present in this checkout when R3 began, so
collision checks against an external Mac vault could not be performed.

## R3 additions

| Path | Purpose | Status |
|---|---|---|
| `inventory/fedora-toolchains.json` | Installed Fedora 43 build ecosystem and gaps | captured from host |
| `inventory/fedora-vms.json` | Actual Fedora virtualization installations and persistent VM configs | captured read-only |
| `libvirt/` | Libvirt domain/network rescue area | no libvirt installed; README only |
| `qemu/linux-host/` | QEMU user-mode emulation facts and future host guidance | no system VMs; aarch64 binfmt enabled |
| `qemu/profiles/` | QEMU system profiles | none recovered |
| `virtualbox/` | Inventory-only profiles for the two non-Nuxel VirtualBox/Vagrant configs found | excluded from Nuxel rebuild |
| `provisioning/fedora-host/` | Host reconstruction instructions, sanitized DNF repos, package manifest, GPU worker profile | source-backed, not rebuilt |
| `provisioning/cloud-init/` | Cloud-init rescue area | no cloud-init configs found |
| `provisioning/shared/` | Shared placeholder conventions | templates only |
| `validation/` | Offline validation tooling and check list | static checks only |

## Boundaries

- No VM was started, stopped, suspended or modified.
- No disk image, snapshot, TPM state, NVRAM, guest credential or live memory
  state is committed.
- No `fedora` VM profile is claimed to reproduce a Nuxel guest: none was found
  on the Fedora host.
