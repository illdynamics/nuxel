#!/usr/bin/env bash
# Reproducible aarch64 build + packaging for SMOOTHAGEDDON R2.
#
# Runs the canonical Fedora 43 aarch64 userspace recipe from
# images/s10plus/build-phone-rootfs-inside-fedora.sh in an isolated
# linux/arm64 container (QEMU user emulation is fine; no handset, GPU or
# deployment access is used).  Produces:
#   build/out/smoothageddon-arm64/bin/...                 compiled native tools
#   build/out/smoothageddon-arm64/evidence/...            ELF/symbol/smoke evidence
#   build/out/smoothageddon-arm64/nuxel-smoothageddon-r2-userspace-arm64.tar.gz
#   build/out/smoothageddon-arm64/...tar.gz.sha256
#
# Override:
#   NUXEL_CONTAINER_ENGINE=docker|podman  (default: auto)
#   NUXEL_ARM64_IMAGE=fedora:43           (default; prebuilt builder image also works)
#   NUXEL_SMOOTHAGEDDON_ARTIFACT_DIR=...  (default: build/out/smoothageddon-arm64)
set -Eeuo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
OUT="${NUXEL_SMOOTHAGEDDON_ARTIFACT_DIR:-$ROOT/build/out/smoothageddon-arm64}"
IMAGE="${NUXEL_ARM64_IMAGE:-fedora:43}"
ENGINE="${NUXEL_CONTAINER_ENGINE:-}"
if [ -z "$ENGINE" ]; then
  if command -v docker >/dev/null 2>&1; then ENGINE=docker
  elif command -v podman >/dev/null 2>&1; then ENGINE=podman
  else echo 'ERROR: docker or podman is required' >&2; exit 2; fi
fi
VERSION="$(tr -d '[:space:]' < "$ROOT/VERSION")"
COMMIT="$(git -C "$ROOT" rev-parse HEAD)"
EPOCH="$(git -C "$ROOT" show -s --format=%ct HEAD)"
mkdir -p "$OUT/bin" "$OUT/evidence" "$OUT/stage/usr/lib/nuxel/nuxel-bridge" \
         "$OUT/stage/usr/share/nuxel/pwa/nuxel-apps/photos/js"

echo "[smoothageddon-arm64] engine=$ENGINE image=$IMAGE out=$OUT"
"$ENGINE" run --rm --platform linux/arm64 --user root \
  --mount "type=bind,source=$ROOT,target=/nuxel,readonly" \
  --mount "type=bind,source=$OUT,target=/out" \
  -e "NUXEL_VERSION=$VERSION" \
  -e "NUXEL_SOURCE_COMMIT=$COMMIT" \
  -e "NUXEL_SOURCE_DATE_EPOCH=$EPOCH" \
  --entrypoint /bin/bash "$IMAGE" /nuxel/tools/performance/build-smoothageddon-arm64-inside.sh

echo "[smoothageddon-arm64] artifact:"
ls -l "$OUT"/nuxel-smoothageddon-r2-userspace-arm64.tar.gz* "$OUT/manifest.json" "$OUT/SHA256SUMS"
cat "$OUT/nuxel-smoothageddon-r2-userspace-arm64.tar.gz.sha256"
