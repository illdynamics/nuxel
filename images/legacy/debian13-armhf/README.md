# Legacy ARMHF builder

Run on a disposable Linux VM. On macOS use an Ubuntu 24.04 Linux VM with Docker and binfmt support. Follow the workflow Build and verify step from repository root with GITHUB_SHA set to git rev-parse HEAD. The container runs `bash build.sh /out` once with both package lists. The unified archive defaults to console login and supports Phosh from a local VT. Use a fresh output directory per build. Privileged containers require trusted source. No mounts persist outside the container.

See [handover](../../../docs/legacy/lumia-handover.md).

See the handover for optional SD-card Phosh startup, offline logs, console recovery and the unprivileged WebKitGTK Nuxel Home preview.
