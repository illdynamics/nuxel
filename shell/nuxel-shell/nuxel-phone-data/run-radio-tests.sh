#!/usr/bin/env bash
# Offline test runner for the native Radio1 client (GIO + json-glib only).
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../../.." && pwd)"
OUT="${ROOT}/build/nuxel-phone-data"
CC="${CC:-cc}"
mkdir -p "$OUT"
PKGS="gio-2.0 json-glib-1.0"
CFLAGS_PKG="$(pkg-config --cflags $PKGS)"
LIBS_PKG="$(pkg-config --libs $PKGS)"
echo "== building nuxel-radio-client test with ${CC} =="
if ! $CC -std=c11 -Wall -Wextra -Werror -O1 $CFLAGS_PKG \
      -I"$HERE" "$HERE/nuxel-radio-client.c" "$HERE/nuxel-radio-client-test.c" \
      $LIBS_PKG -o "$OUT/nuxel-radio-client-test"; then
    echo "FAIL build"
    exit 1
fi
echo "PASS build ($OUT/nuxel-radio-client-test)"
"$OUT/nuxel-radio-client-test"
rc=$?
[ "$rc" -eq 0 ] && echo "== radio client OK ==" || echo "== $rc failing check(s) =="
exit "$rc"
