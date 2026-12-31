# phackinux (inventory only — excluded from Nuxel rebuild)

## Classification

- **Backend:** Vagrant 2.4.9 + VirtualBox
- **Guest OS:** ParrotOS, box `scastellarin/parrotOS`
- **Architecture:** x86_64
- **Registration:** no instance in `~/.vagrant.d/data/machine-index/index`;
  `.vagrant/machines/phackinux/virtualbox` contains only `vagrant_cwd`
- **Nuxel relevance:** none — unrelated security-lab VM
- **Rescue disposition:** inventory only. Vagrantfile not committed because its
  provisioning injects an operator SSH public key into guest `root` and
  `vagrant` accounts and configures a host-bridged interface.

## Resource requirements

- 2 vCPU
- 2,048 MiB RAM
- 32 GiB disk (via Vagrant disk-size configuration)
- Host network bridge selected through `BRIDGED_IF`

## Installation media requirements

- Vagrant box `scastellarin/parrotOS`
- VirtualBox provider
- No box archive, disk or private key was copied.

## Storage placeholders

`<VAGRANT_HOME>/boxes/scastellarin-VAGRANTSLASH-parrotOS/**` and
`<PROJECT>/.vagrant/machines/phackinux/virtualbox/disk.vmdk` (placeholder; no
registered disk was found or copied).

## Network layout

- Adapter 0: Vagrant NAT for provisioning
- Adapter 1: public/bridged network via `BRIDGED_IF`
- Forwarded ports: guest 3389 → host 127.0.0.1:2233 (RDP), guest 4443 → host
  127.0.0.1:2244 (SSL), guest 5900 → host 127.0.0.1:2255 (VNC)
- Synced folder `.` → `/vagrant` disabled

## Required host packages

Vagrant `2.4.9`, VirtualBox `7.2.22`, VirtualBox provider plugin and the
`scastellarin/parrotOS` box. None were installed or updated during rescue.

## Provisioning procedure

**Not reproduced.** The original Vagrantfile contains host-specific SSH key
paths and modifies guest `authorized_keys`. It was classified private and kept
out of Git; only this sanitized inventory is retained.

## Expected build products

None for Nuxel.

## Verification

Not verified and not started. No registered machine or disk was found in the
scoped persistent metadata.

## Reproducibility limitations

- No registered guest or disk was present to inspect.
- Box availability/content was not verified.
- Private SSH-key provisioning and bridged networking were intentionally
  excluded.
- Not equivalent to an ARM64 target VM.
