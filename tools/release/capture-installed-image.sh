#!/usr/bin/env bash
# =============================================================================
# capture-installed-image.sh — capture the EXACT bytes installed on the S10+
#
# The release must publish the image the owner's phone actually runs, not only a
# CI rebuild.  This script captures, over Wi-Fi SSH:
#
#   1. the complete BOOT partition (/dev/sda14, 57,671,680 bytes) as gzip;
#   2. a SHA-256 inventory of the installed Nuxel userspace;
#   3. INSTALLED-IMAGES.json — provenance, header fields and payload hashes.
#
# It is read-only: it never writes a device partition.
#
# Usage:
#   SSH_KEY=/path/to/key tools/release/capture-installed-image.sh user@host
#
# Env: SSH_KEY (required), OUT_DIR (default release/s10plus)
# Exit: 0 ok, 1 capture/verification failure, 2 usage/prerequisite error.
# =============================================================================
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
HOST="${1:?usage: capture-installed-image.sh user@host (set SSH_KEY)}"
KEY="${SSH_KEY:?set SSH_KEY to the authorized identity file}"
OUT="${OUT_DIR:-$ROOT/release/s10plus}"
BOOT_PART="${BOOT_PART:-/dev/sda14}"
EXPECT_BYTES="${EXPECT_BYTES:-57671680}"
SSH=(ssh -i "$KEY" -o BatchMode=yes -o StrictHostKeyChecking=yes "$HOST")

say() { printf '[capture] %s\n' "$*"; }
die() { printf '[capture][error] %s\n' "$*" >&2; exit 1; }

[ -r "$KEY" ] || die "SSH key not readable: $KEY"
mkdir -p "$OUT"
# Do not overwrite any accepted artifact until the complete capture verifies.
DEST="$OUT"
OUT="$(mktemp -d "$DEST/.capture.XXXXXX")"
trap 'rm -rf "$OUT"' EXIT
[[ "$BOOT_PART" =~ ^/dev/[a-zA-Z0-9]+$ ]] || die "invalid BOOT device path"
[[ "$EXPECT_BYTES" =~ ^[0-9]+$ ]] || die "invalid expected BOOT size"

say "reading device identity"
if ! "${SSH[@]}" 'bash -se' > "$OUT/identity.txt" <<'IDENTITY'
set -euo pipefail
model=$(tr -d '\0' < /sys/firmware/devicetree/base/model)
case "$model" in *BEYOND2LTE*EXYNOS9820*) ;; *) echo "unexpected board" >&2; exit 1;; esac
printf 'model=%s\nkernel=%s\n' "$model" "$(uname -r)"
python3 - <<'PY'
import json
from pathlib import Path
bridge = 'v' + json.loads(Path('/etc/nuxel/bridge-version.json').read_text())['host_version'].removeprefix('v')
installed = Path('/usr/share/nuxel/VERSION').read_text().strip()
if installed != bridge:
    raise SystemExit('installed version declarations disagree')
print('installed_version=' + installed)
PY
IDENTITY
then
    die "device identity/version verification failed"
fi
IDENT="$(cat "$OUT/identity.txt")"
"${SSH[@]}" "bash -se" <<PARTITION
set -euo pipefail
test -b '$BOOT_PART'
grep -qx 'PARTNAME=boot' '/sys/class/block/${BOOT_PART##*/}/uevent'
test "\$(blockdev --getsize64 '$BOOT_PART')" = '$EXPECT_BYTES'
PARTITION

say "capturing $BOOT_PART (read-only) -> $OUT/nuxel-installed-s10plus-boot.img.gz"
"${SSH[@]}" "bash -o pipefail -c 'dd if=$BOOT_PART bs=1M status=none | gzip -9 -n'" > "$OUT/nuxel-installed-s10plus-boot.img.gz"
GZ_BYTES="$(wc -c < "$OUT/nuxel-installed-s10plus-boot.img.gz" | tr -d ' ')"
IMG_BYTES="$(gunzip -c "$OUT/nuxel-installed-s10plus-boot.img.gz" | wc -c | tr -d ' ')"
[ "$IMG_BYTES" = "$EXPECT_BYTES" ] || die "decompressed boot capture is $IMG_BYTES bytes, expected $EXPECT_BYTES"
GZ_SHA="$(shasum -a 256 "$OUT/nuxel-installed-s10plus-boot.img.gz" | cut -d' ' -f1)"
IMG_SHA="$(gunzip -c "$OUT/nuxel-installed-s10plus-boot.img.gz" | shasum -a 256 | cut -d' ' -f1)"
say "boot partition: $IMG_BYTES bytes sha256 $IMG_SHA"
say "gzip stream   : $GZ_BYTES bytes sha256 $GZ_SHA"

say "capturing installed userspace inventory"
INV_TMP="$OUT/inventory.txt"
"${SSH[@]}" 'bash -s' > "$INV_TMP" <<'REMOTE'
set -euo pipefail
roots="/usr/lib/nuxel /usr/libexec/nuxel /usr/bin /usr/local/bin /usr/share/nuxel \
       /opt/nuxel-penguru /opt/nuxel-llama /usr/share/nuxel-penguru /usr/share/applications \
       /etc/nuxel/bridge-version.json /etc/nuxel/app-registry /etc/nuxel/browser/firefox.json \
       /etc/nuxel/camera/camera.json /etc/nuxel/display/screen-timeout.json \
       /etc/nuxel/firewall/policy.json /etc/nuxel/firewall/policy.schema.json \
       /etc/nuxel/portals.conf /etc/nuxel/remote-desktop/vnc/wayvnc.conf.example \
       /etc/systemd/system /etc/dbus-1 /etc/polkit-1 /etc/nftables \
       /etc/pam.d/wayvnc /etc/pam.d/xrdp-sesman /etc/profile.d/nuxel-banner.sh \
       /etc/sysctl.d/90-nuxel-tether.conf /etc/xdg-desktop-portal/portals.conf /etc/xrdp \
       /usr/lib/systemd /usr/lib/udev/rules.d/90-nuxel-nfc.rules /usr/local/libexec/nuxel \
       /usr/share/dbus-1/services /usr/share/doc/nuxel /usr/share/xdg-desktop-portal/portals"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
# regular files: content hash + size
for r in $roots; do
  [ -e "$r" ] || continue
  find "$r" -type f -print0 | sort -z | while IFS= read -r -d '' f; do
    hash=$(sha256sum < "$f" | cut -d' ' -f1)  # stdin: no filename-escape of backslash/newline paths
    size=$(stat -c %s "$f")
    printf 'F %s %s %s\n' "$hash" "$size" "$f"
  done
done > "$tmp/files"
# symlinks: hash of the resolved target's bytes (or of the link text if broken)
for r in $roots; do
  [ -d "$r" ] || continue
  find "$r" -type l -print0 | sort -z | while IFS= read -r -d '' f; do
    if [ -f "$f" ]; then
      h="$(sha256sum < "$f" | cut -d' ' -f1)"  # stdin: no filename-escape of backslash/newline paths
    else
      target=$(readlink "$f")
      h="$(printf '%s' "$target" | sha256sum | cut -d' ' -f1)"
    fi
    printf 'L %s %s\n' "$h" "$f"
  done
done >> "$tmp/files"
LC_ALL=C sort -k3,3 "$tmp/files"
REMOTE
[ -s "$INV_TMP" ] || die "userspace inventory is empty"
gzip -9 -n -c "$INV_TMP" > "$OUT/nuxel-installed-s10plus-userspace-files.txt.gz"
INV_ENTRIES="$(wc -l < "$INV_TMP" | tr -d ' ')"
INV_FILES="$(grep -c '^F ' "$INV_TMP" || true)"
INV_LINKS="$(grep -c '^L ' "$INV_TMP" || true)"
INV_BYTES="$(wc -c < "$INV_TMP" | tr -d ' ')"
INV_SHA="$(shasum -a 256 "$INV_TMP" | cut -d' ' -f1)"
INV_GZ_BYTES="$(wc -c < "$OUT/nuxel-installed-s10plus-userspace-files.txt.gz" | tr -d ' ')"
INV_GZ_SHA="$(shasum -a 256 "$OUT/nuxel-installed-s10plus-userspace-files.txt.gz" | cut -d' ' -f1)"
rm -f "$INV_TMP"
say "userspace inventory: $INV_ENTRIES entries ($INV_FILES files, $INV_LINKS symlinks)"

python3 "$ROOT/tools/release/update-installed-manifest.py" \
  --asset-dir "$OUT" \
  --boot-gz "$OUT/nuxel-installed-s10plus-boot.img.gz" \
  --boot-gz-sha256 "$GZ_SHA" --boot-gz-bytes "$GZ_BYTES" \
  --boot-sha256 "$IMG_SHA" --boot-bytes "$IMG_BYTES" \
  --inv-gz "$OUT/nuxel-installed-s10plus-userspace-files.txt.gz" \
  --inv-gz-sha256 "$INV_GZ_SHA" --inv-gz-bytes "$INV_GZ_BYTES" \
  --inv-sha256 "$INV_SHA" --inv-bytes "$INV_BYTES" \
  --inv-entries "$INV_ENTRIES" --inv-files "$INV_FILES" --inv-links "$INV_LINKS" \
  --device-identity "$IDENT" --boot-partition "$BOOT_PART"

say "verifying the capture fail-closed"
python3 "$ROOT/tools/release/verify-installed-image.py" --asset-dir "$OUT" --json >/dev/null
# Publish manifest last; an interrupted publish is rejected by checksum checks.
for asset in nuxel-installed-s10plus-boot.img.gz nuxel-installed-s10plus-userspace-files.txt.gz INSTALLED-IMAGES.json; do
    mv "$OUT/$asset" "$DEST/$asset"
done
say "CAPTURE_OK $DEST"
