# Shared provisioning conventions

- `source_host=fedora` identifies R3 Fedora-origin assets.
- `source_host=handset-s10` identifies R1 handset-origin assets (`a3b66cfd`).
- `source_host=mac` identifies R2 Mac-origin assets (`00caae94`).
- Host-specific paths and private addresses belong in environment variables or
  placeholders, never committed literals.
- VM disks, NVRAM, TPM state, snapshots, guest credentials, SSH private keys and
  model weights never belong in Git.
- Do not merge Mac HVF, Fedora KVM, x86_64 VirtualBox and ARM64 guest profiles
  into one universal launcher; keep explicit backend/architecture adapters.

For Mac profiles, replace `SHARED_WORKSPACE`, `DISK_IMAGE`, and `FIRMWARE` with local placeholders at runtime.
