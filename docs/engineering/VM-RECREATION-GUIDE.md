# VM recreation guide

## Lima
Use `vm/lima/profiles/ba-f43.yaml` (Fedora aarch64, 4 vCPU, 4 GiB, 12 GiB) or
`ba-r2.yaml` (Alpine aarch64, 6 vCPU, 8 GiB, 30 GiB). Supply
`SHARED_WORKSPACE`; the profiles intentionally omit guest SSH keys and disks.
Both images include pinned URLs and digests. The original guest package state
is not recoverable without starting a stopped VM, so recreation is partial.

## UTM
The UTM registry names `nuxel-aarch64-phosh`, but the `.utm` bundle is absent
and `utmctl list` is empty. Use `vm/utm/manifests/nuxel-aarch64-phosh.md` only
as an evidence record and recreate from legal installer media; exact settings
remain unknown.

## QEMU
`vm/qemu/profiles/aarch64-vz-nuxel.example.sh` is a placeholder-only launch
template for Apple Silicon HVF. Supply an image and firmware explicitly. Do
not describe it as a recovered launch command; no original QEMU script was
found.

## Verification
Run only offline static checks in this repository. VM creation and boot are
separate, explicitly approved operations and are not part of this rescue.
