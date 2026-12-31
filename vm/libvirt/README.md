# Libvirt rescue area

Read-only discovery found **no libvirt installation** on the Fedora source host:

- `libvirtd.service` → `not-found`
- no `virsh`, `virt-install` or `virt-manager`
- no `/etc/libvirt`, `~/.config/libvirt`, `~/.local/share/libvirt` domain,
  network or storage-pool definitions

Therefore no domain XML, network XML, storage pool or live VM state was copied
or fabricated. `domains/` and `networks/` exist as explicit empty rescue areas.
