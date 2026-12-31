# Shared provisioning conventions

- `source_host=fedora` identifies R3 Fedora-origin assets.
- Host-specific paths and private addresses belong in environment variables or
  placeholders, never committed literals.
- VM disks, NVRAM, TPM state, snapshots, guest credentials, SSH private keys and
  model weights never belong in Git.
- Do not merge Mac HVF, Fedora KVM, x86_64 VirtualBox and ARM64 guest profiles
  into one universal launcher; keep explicit backend/architecture adapters.

For Mac profiles, replace `SHARED_WORKSPACE`, `DISK_IMAGE`, and `FIRMWARE` with local placeholders at runtime.
