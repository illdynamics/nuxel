# Debian 13 ARMHF engineering

[Build instructions](../../images/legacy/debian13-armhf/README.md) · [Hardware checklist](compatibility-matrix.md) · [Contributor guide](lumia-handover.md)

The builder uses Trixie minbase with explicit packages, no recommends, official signed main, updates and security indexes. Preserve Debian os-release and apt trust. One bootstrap includes both manifests. Phoc uses Debian wlroots. No kernel, firmware bundle or device boot files ship. Bring your own supported kernel, console and writable root. Keep Alpine available.

R1 follows the trixie suite without a dated snapshot or exact package pins so rebuilds pick up security fixes. Retain the SHA, package manifest, tool versions, runner details and checksums with each sample. Rebuilding historical versions requires corresponding Debian and security snapshots and matching builder inputs. Sorted tar entries and a source timestamp ceiling reduce variation. Mutable mirrors, generated caches and toolchain changes preclude a byte-identity claim.

Use a trusted push for rootfs builds. PRs run source checks only. The disposable container needs root, mounts and ARM binfmt. Do not run it against unreviewed changes on persistent infrastructure. The validation artifact contains allowlisted results only. Compare the recorded archive digest against the run summary before provisioning. Each tar size is the uncompressed stream length, not filesystem free-space guidance.

## Deferred

R2 tracks native Nuxel recompilation, dependency compatibility, packaging, extracting shared userspace, Debian service changes and memory tuning. Distribution abstraction and NUCLEAR are later work. Physical qualification belongs to the Lumia hardware effort.
