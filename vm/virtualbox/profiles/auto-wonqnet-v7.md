# AutoWonQNet-v7 (inventory only — excluded from Nuxel rebuild)

## Classification

- **Backend:** VirtualBox 7.2.22 (Vagrant-managed)
- **Guest OS:** `Debian_64` / Parrot Security HTB box
  (`cloudkats/parrotsec-hackthebox` version `6.5.0` per private Vagrantfile)
- **Architecture:** x86_64
- **Persisted state at capture:** `poweroff` (Vagrant machine index; no live
  VBoxManage query was run to avoid starting VBoxSVC)
- **Nuxel relevance:** none — unrelated red-team lab platform
- **Rescue disposition:** inventory + sanitized profile only. Provisioning
  repository, credentials, shared folders and disk images excluded.

## Resource requirements

- 6 vCPU
- 12,288 MiB RAM
- 128 MiB VRAM, VMSVGA, 3D acceleration enabled
- Legacy BIOS, IOAPIC enabled, nested hardware virtualization enabled
- xHCI and OHCI USB controllers

## Installation media requirements

- Base box `cloudkats/parrotsec-hackthebox` `6.5.0`
- VirtualBox Guest Additions ISO (`VBoxGuestAdditions.iso`)
- No installation ISO image was copied.

## Storage placeholders

| Controller | Type | Placeholder | Declared size | Copied |
|---|---|---|---:|---|
| SATA 0 | VMDK | `<VM_DIR>/box-disk001.vmdk` | 47,276,556,288 B | no |
| SATA 1 | VDI | `<DATA_DISK_DIR>/autowonqnet-data.vdi` | 2,097,152 B | no |
| SATA 2 | DVD | `<VBOX_GUEST_ADDITIONS_ISO>` | n/a | no |

No snapshots were present in the captured config. No NVRAM/TPM state or disk
image was copied.

## Network layout

- Adapter 0: NAT `82540EM` with 15 loopback/host TCP forwards
- Adapter 1: host-only `vboxnet0` `82540EM`
- Nine writable VirtualBox shared folders pointed into a private project tree;
  host paths are intentionally not reproduced.

## Required host packages

VirtualBox `7.2.22`, Vagrant `2.4.9`, the `cloudkats/parrotsec-hackthebox`
`6.5.0` box and Guest Additions ISO. The private project's provisioning
packages are not documented or imported because they are unrelated to Nuxel
engineering and include credential-bearing automation.

## Provisioning procedure

**Not reproduced.** The private Vagrantfile provisions a password-authenticated
guest and mounts private project directories. Recreating it is outside the
Nuxel toolkit; do not run the recovered private provisioning scripts from this
repository because they were intentionally not imported.

## Expected build products

None for Nuxel. This profile exists only to record the actual Fedora VM
inventory without losing configuration metadata.

## Verification

No VM was started. Persistent metadata only was inspected read-only:

- `.vbox` SHA-256:
  `0dd49960e76351b4125878c6f108cf915b68492b89342718a04802631aebd392`
- Machine index state: `poweroff`

## Reproducibility limitations

- Private provisioning source, credentials and data are intentionally excluded.
- Box availability and upstream content are not verified.
- Disk images are not present in Git and may hold private state.
- This x86_64 VirtualBox profile is not equivalent to an ARM64 UTM/KVM guest.
