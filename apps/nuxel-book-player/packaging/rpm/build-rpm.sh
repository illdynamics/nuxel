#!/usr/bin/env bash
# Build the Fedora RPM natively on a Fedora host (works on the S10+).
#   packaging/rpm/build-rpm.sh <nuxel-bookplayer-1.0.0.tar.gz> [user@host]
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
SRC="${1:?usage: build-rpm.sh <tarball> [user@host]}"
HOST="${2:-root@10.100.10.1}"
PORT="${SSH_PORT:-2022}"
KEY="${SSH_KEY:-$HOME/.ssh/wicked_wqn_id_rsa}"
APP="$(cd "$HERE/../.." && pwd)"
ICON="$APP/nuxel-bookplayer-applogo.png"
SSH=(ssh -p "$PORT" -i "$KEY" -o BatchMode=yes -o StrictHostKeyChecking=no -o ConnectTimeout=10 "$HOST")
SCP=(scp -P "$PORT" -i "$KEY" -o BatchMode=yes -o StrictHostKeyChecking=no)
TOP=/var/tmp/bookplayer-rpmbuild
"${SSH[@]}" "rm -rf $TOP; mkdir -p $TOP/{SOURCES,SPECS}"
"${SCP[@]}" "$SRC" "$HOST:$TOP/SOURCES/"
"${SCP[@]}" "$HERE/nuxel-bookplayer.spec" "$HOST:$TOP/SPECS/"
"${SCP[@]}" "$ICON" "$HOST:$TOP/SOURCES/org.nuxel.BookPlayer.png"
"${SSH[@]}" "set -e; cd $TOP
  rpmbuild -ba --define '_topdir $TOP' --define 'dist .fc43' SPECS/nuxel-bookplayer.spec > build.log 2>&1 || { tail -50 build.log; exit 1; }
  ls -la RPMS/noarch SRPMS 2>/dev/null"
mkdir -p "$HERE/../../dist/rpm"
"${SCP[@]}" "$HOST:$TOP/RPMS/noarch/nuxel-bookplayer-1.0.0-1.fc43.noarch.rpm" "$HERE/../../dist/rpm/" 2>/dev/null || \
  "${SCP[@]}" "$HOST:$TOP/RPMS/noarch/"*.rpm "$HERE/../../dist/rpm/"
echo "RPM written to dist/rpm/"
