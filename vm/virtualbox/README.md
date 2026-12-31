# VirtualBox / Vagrant inventory

VirtualBox `7.2.22` and Vagrant `2.4.9` are installed on the Fedora host. Two
persistent non-Nuxel configurations were discovered from scoped metadata:

1. `AutoWonQNet-v7` — VirtualBox VM, persisted `poweroff`, 6 vCPU / 12 GiB,
   `Debian_64` Parrot HTB box, NAT + host-only networking, private disks present.
2. `phackinux` — Vagrantfile only, no registered machine in the global machine
   index, 2 vCPU / 2 GiB / 32 GiB, NAT + bridged networking.

Both belong to unrelated security-lab projects and contain credential or
private-operation assumptions. Their disks and provisioning repositories were
not copied. Sanitized inventory profiles are documented under `profiles/` with
`rescue_disposition=excluded-from-rebuild`.
