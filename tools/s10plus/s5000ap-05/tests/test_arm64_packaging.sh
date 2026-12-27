#!/usr/bin/env bash
# Offline ARM64 telephony packaging gate.
# Requires a target-only Fedora 43 aarch64 sysroot and cross compiler.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../../../.." && pwd)"

CC="${CC:-aarch64-linux-gnu-gcc}"
PKG_CONFIG="${PKG_CONFIG:-pkg-config}"
SYSROOT="${SYSROOT:-}"
[[ -n "$SYSROOT" && -d "$SYSROOT" ]] || {
  echo "SYSROOT must point at an isolated aarch64 sysroot" >&2
  exit 2
}
command -v "$CC" >/dev/null 2>&1 || { echo "missing cross compiler: $CC" >&2; exit 127; }
command -v "$PKG_CONFIG" >/dev/null 2>&1 || exit 127
command -v readelf >/dev/null 2>&1 || exit 127

OUT="$(mktemp -d "${TMPDIR:-/tmp}/nuxel-arm64-package.XXXXXX")"
STAGE="$(mktemp -d "${TMPDIR:-/tmp}/nuxel-arm64-stage.XXXXXX")"
cleanup() { rm -rf -- "$OUT" "$STAGE"; }
trap cleanup EXIT

CC="$CC" SYSROOT="$SYSROOT" PKG_CONFIG="$PKG_CONFIG" \
PKG_CONFIG_SYSROOT_DIR="$SYSROOT" \
PKG_CONFIG_LIBDIR="$SYSROOT/usr/lib64/pkgconfig:$SYSROOT/usr/share/pkgconfig" \
PKG_CONFIG_PATH= NUXEL_SKIP_MESSAGES=1 \
  bash "$REPO/tools/s10plus/a43/build-sms-userspace.sh" "$OUT"

for bin in nuxel-radiod nuxel-radio-bridge nuxel-ofono-bridge; do
  path="$OUT/$bin"
  [[ -x "$path" ]] || { echo "missing executable $path" >&2; exit 1; }
  readelf -h "$path" | grep -q 'Class:.*ELF64' || { echo "$bin not ELF64" >&2; exit 1; }
  readelf -h "$path" | grep -q 'Machine:.*AArch64' || { echo "$bin not AArch64" >&2; exit 1; }
  readelf -l "$path" | grep -q 'interpreter: /lib/ld-linux-aarch64.so.1' || {
    echo "$bin has wrong AArch64 interpreter" >&2; exit 1; }
  while read -r lib; do
    lib="${lib#[}"
    lib="${lib%]}"
    find "$SYSROOT/lib" "$SYSROOT/lib64" "$SYSROOT/usr/lib" "$SYSROOT/usr/lib64" \
      -maxdepth 2 -name "$lib" -print -quit 2>/dev/null | grep -q . || {
      echo "$bin NEEDED library missing from sysroot: $lib" >&2; exit 1; }
  done < <(readelf -d "$path" | awk '/NEEDED/{print $5}')
done

# The Python relay must parse with the production interpreter without writing
# cache files into the checkout.
/usr/bin/python3 - "$REPO/services/nuxel-callaudio-bridge/nuxel-callaudio-bridge.py" <<'PY'
import pathlib, sys
path = pathlib.Path(sys.argv[1])
compile(path.read_text(), str(path), "exec")
PY

# Stage the target paths the Fedora phone rootfs builder installs and prove
# every telephony artifact, unit, policy and boot link is present.
install -d "$STAGE/usr/libexec/nuxel" "$STAGE/etc/systemd/system" \
           "$STAGE/etc/systemd/system/multi-user.target.wants" \
           "$STAGE/etc/dbus-1/system.d" \
           "$STAGE/etc/dbus-1" "$STAGE/usr/share/nuxel/etc/dbus-1"
for bin in nuxel-radiod nuxel-radio-bridge nuxel-ofono-bridge; do
  install -m 0755 "$OUT/$bin" "$STAGE/usr/libexec/nuxel/$bin"
done
install -m 0755 "$REPO/services/nuxel-callaudio-bridge/nuxel-callaudio-bridge.py" \
  "$STAGE/usr/libexec/nuxel/nuxel-callaudio-bridge.py"
install -m 0644 "$REPO/tools/s10plus/s5000ap-05/nuxel-radiod.service" \
  "$STAGE/etc/systemd/system/nuxel-radiod.service"
install -m 0644 "$REPO/services/nuxel-radio-bridge/systemd/nuxel-radio-bridge.service" \
  "$STAGE/etc/systemd/system/nuxel-radio-bridge.service"
install -m 0644 "$REPO/services/nuxel-ofono-bridge/systemd/nuxel-ofono-bridge.service" \
  "$STAGE/etc/systemd/system/nuxel-ofono-bridge.service"
install -m 0644 "$REPO/services/nuxel-callaudio-bridge/systemd/nuxel-callaudio-bridge.service" \
  "$STAGE/etc/systemd/system/nuxel-callaudio-bridge.service"
install -m 0644 "$REPO/tools/s10plus/s5000ap-05/nl.nuxel.Radio1.conf" \
  "$STAGE/etc/dbus-1/system.d/nl.nuxel.Radio1.conf"
install -m 0644 "$REPO/services/nuxel-radio-bridge/dbus/nl.nuxel.Radio1-bridge.conf" \
  "$STAGE/etc/dbus-1/system.d/nl.nuxel.Radio1-bridge.conf"
install -m 0644 "$REPO/services/nuxel-ofono-bridge/dbus/org.ofono.conf" \
  "$STAGE/etc/dbus-1/system.d/org.ofono.conf"
install -m 0644 "$REPO/services/nuxel-s10/dbus/session-local.conf" \
  "$STAGE/etc/dbus-1/session-local.conf"
install -m 0644 "$REPO/services/nuxel-s10/dbus/session-local.conf" \
  "$STAGE/usr/share/nuxel/etc/dbus-1/session-local.conf"
for unit in nuxel-radiod.service nuxel-radio-bridge.service \
            nuxel-ofono-bridge.service nuxel-callaudio-bridge.service; do
  ln -sf "../$unit" "$STAGE/etc/systemd/system/multi-user.target.wants/$unit"
  test -f "$STAGE/etc/systemd/system/$unit"
  test -L "$STAGE/etc/systemd/system/multi-user.target.wants/$unit"
done
test -x "$STAGE/usr/libexec/nuxel/nuxel-callaudio-bridge.py"

# Static packaging contract: the Fedora rootfs and release workflow must carry
# all four telephony binaries and the receiver unit/policies, not a legacy
# SMS-only or Mach-O fallback.
ROOTFS="$REPO/images/s10plus/build-phone-rootfs-inside-fedora.sh"
for needle in \
  'build-sms-userspace.sh "$TELEPHONY_DIR"' \
  'for _tel_bin in nuxel-radiod nuxel-radio-bridge nuxel-ofono-bridge nuxel-messages' \
  'nuxel-callaudio-bridge.py' \
  'nuxel-radiod.service' \
  'nuxel-radio-bridge.service' \
  'nuxel-ofono-bridge.service' \
  'nuxel-callaudio-bridge.service' \
  'nl.nuxel.Radio1.conf' \
  'org.ofono.conf' \
  'session-local.conf'; do
  grep -Fq "$needle" "$ROOTFS" || {
    echo "rootfs packaging missing: $needle" >&2; exit 1; }
done
REL="$REPO/.github/workflows/release.yml"
for needle in \
  'alsa-lib-devel pulseaudio-libs-devel' \
  'opencore-amr-devel vo-amrwbenc-devel' \
  'nuxel-radiod nuxel-radio-bridge nuxel-ofono-bridge nuxel-messages'; do
  grep -Fq "$needle" "$REL" || {
    echo "release workflow packaging missing: $needle" >&2; exit 1; }
done

printf 'ARM64 telephony packaging: PASS\n'
printf '  radiod:      %s\n' "$(sha256sum "$OUT/nuxel-radiod" | cut -d' ' -f1)"
printf '  radio-bridge:%s\n' "$(sha256sum "$OUT/nuxel-radio-bridge" | cut -d' ' -f1)"
printf '  ofono-bridge:%s\n' "$(sha256sum "$OUT/nuxel-ofono-bridge" | cut -d' ' -f1)"
