# SCOOPAGEDDON R2 / MACAGEDDON

## Scope
Read-only Mac discovery was performed on the M1 Max macOS host. No guest VM was started, stopped, or reconfigured, and no physical phone operation was performed. Raw copies and hashes remain in `~/x/nuxel-scavenge-vault/mac/`.

## Recoveries
- 7 thin `~/bin/nuxel-*` wrappers were found; all point at historical scripts already tracked in `scripts/s10plus-debug-pack/`, so they were preserved privately and classified as duplicates of repo helpers.
- 8 uncommitted branch-cleanup scripts were found in the primary Nuxel worktree. They are destructive remote-branch operations and are archived privately only; they are not promoted as safe tools.
- 2 Lima instances were inventoried: `ba-f43` and `ba-r2`.
- UTM 4.7.4 is installed; one stale registry entry (`nuxel-aarch64-phosh`) exists but its `.utm` bundle is missing. No UTM bundle was copied.
- QEMU 11.2.0, Docker, Podman, CMake, Ninja, Meson, DTC, Clang, Rust, and GCC toolchains were inventoried without installations.
- Active shell and UTM preference contents included credentials; they were excluded from Git and only sanitized templates were produced.

## Validation
**R2 bounded scope: 100% complete.** VM reconstruction and physical qualification remain out of scope.

Static validation only: shell syntax, Python compile, JSON/YAML syntax, secret scan, and placeholder checks. No live deployment, VM boot, or physical qualification is claimed.
