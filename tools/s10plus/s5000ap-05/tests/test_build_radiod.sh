#!/usr/bin/env bash
# Offline guardrails for build-radiod.sh.  No compiler, no sysroot writes.
set -euo pipefail
cd "$(dirname "$0")/.."
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

# A compiler whose default target is x86-64 must be refused before it can
# overwrite an existing artifact.
cat >"$work/bad-cc" <<'SH'
#!/bin/sh
echo 'x86_64-target' >/dev/null
exit 0
SH
chmod +x "$work/bad-cc"
mkdir -p "$work/out" "$work/sysroot/usr/lib64/pkgconfig" "$work/sysroot/usr/include"
printf 'old-artifact\n' >"$work/out/radiod"
for pkg in alsa libpulse-simple libpulse libsystemd sqlite3; do
  cat >"$work/sysroot/usr/lib64/pkgconfig/$pkg.pc" <<PC
prefix=/usr
exec_prefix=\${prefix}
libdir=\${prefix}/lib64
includedir=\${prefix}/include
Name: $pkg
Version: 1
Cflags: -I\${includedir}
Libs: -L\${libdir} -l$pkg
PC
done
cat >"$work/pkg-config" <<'SH'
#!/bin/sh
case " $* " in
  *" --exists "*) exit 0 ;;
  *) printf '%s\n' "-I$SYSROOT/usr/include" ;;
esac
SH
chmod +x "$work/pkg-config"
if CC="$work/bad-cc" PKG_CONFIG="$work/pkg-config" SYSROOT="$work/sysroot" \
   OUT="$work/out/radiod" bash build-radiod.sh >/dev/null 2>&1; then
  echo 'FAIL: non-aarch64 build unexpectedly succeeded' >&2
  exit 1
fi
[ ! -e "$work/out/radiod" ] || { echo 'FAIL: stale artifact survived failed build' >&2; exit 1; }

# Missing target pkg-config must fail, not silently link the host package.
cat >"$work/pkg-config-missing" <<'SH'
#!/bin/sh
exit 1
SH
chmod +x "$work/pkg-config-missing"
if CC="$work/bad-cc" PKG_CONFIG="$work/pkg-config-missing" SYSROOT="$work/sysroot" \
   OUT="$work/out/radiod" bash build-radiod.sh >/dev/null 2>&1; then
  echo 'FAIL: missing pkg-config unexpectedly succeeded' >&2
  exit 1
fi
echo 'radiod build input/architecture guard PASS'
