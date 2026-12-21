#!/bin/sh
set -eu
src=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
build=$(mktemp -d)
trap 'rm -rf "$build"' EXIT HUP INT TERM
cc -O2 -Wall -Wextra "$src/camera-rawdump.c" -o "$build/nuxel-camera-rawdump"
install -D -m 755 "$build/nuxel-camera-rawdump" /usr/local/libexec/nuxel-camera-rawdump
sha256sum /usr/local/libexec/nuxel-camera-rawdump
