#!/bin/sh
# Build the qualification fixture on-device (needs wayland-scanner + gcc).
# Usage: build-fake-toplevel.sh <ssh-target> <out-dir>
set -eu
HOST="${1:-nuxel-s10}"
ROOT="$(cd "$(dirname "$0")/../../../.." && pwd)"
OUT="${2:-/tmp/ft-build}"
ssh "$HOST" "mkdir -p $OUT"
scp -q "$ROOT/tools/s10plus/a68/fixtures/fake-toplevel.c" "$HOST:$OUT/fake.c"
scp -q "$ROOT/tools/s10plus/a59/wlr-foreign-toplevel-management-unstable-v1.xml" "$HOST:$OUT/proto.xml"
scp -q "$ROOT/tools/s10plus/a45/xdg-shell.xml" "$HOST:$OUT/xdg-shell.xml"
ssh "$HOST" "set -eu; OUT=$OUT; cd \$OUT
  wayland-scanner client-header proto.xml wlr-foreign-toplevel-unstable-v1-client-protocol.h
  wayland-scanner private-code  proto.xml protocol.c
  wayland-scanner client-header xdg-shell.xml xdg-shell-client-protocol.h
  wayland-scanner private-code  xdg-shell.xml xdg-shell-protocol.c
  gcc -O2 -Wall -Wextra -Wno-unused-parameter -std=gnu11 -I. \$(pkg-config --cflags wayland-client) \
      -o fake-toplevel fake.c xdg-shell-protocol.c protocol.c \$(pkg-config --libs wayland-client) -lrt
  file fake-toplevel | grep -q 'ELF 64-bit'
  echo built $OUT/fake-toplevel"
