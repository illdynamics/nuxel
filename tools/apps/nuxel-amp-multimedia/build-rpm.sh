#!/bin/sh
# build-rpm.sh — reproducible on-device build of nuxel-amp-0.9.9-1.fc43.noarch.rpm
#
#   tools/apps/nuxel-amp-multimedia/build-rpm.sh [root@HOST]
#
# Pure-Python noarch package: builds on the handset with rpmbuild.  The source
# tarball is produced from the exact git checkout, the icon is the owner asset
# ./assets/nuxel-amp-appicon.png, and the resulting RPM is copied back to the
# repository root next to the previous nuxel-amp RPMs.
set -eu
ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
HOST="${1:-root@10.11.12.99}"
KEY="${SSH_KEY:-$HOME/.ssh/wicked_wqn_id_rsa}"
SSH="ssh -i $KEY -o BatchMode=yes -o StrictHostKeyChecking=no $HOST"
SCP="scp -i $KEY -o BatchMode=yes -o StrictHostKeyChecking=no"
VERSION="0.9.9"
REL="1.fc43"

WORK="$ROOT/build/out/amp-rpm-$VERSION"
rm -rf "$WORK"; mkdir -p "$WORK/nuxel-amp-$VERSION"
APPS="$ROOT/apps/nuxel-amp"
# Release tree: exactly what the spec installs (no __pycache__, no tests).
( cd "$APPS" && tar cf - \
    --exclude='__pycache__' --exclude='*.pyc' --exclude='*.pyo' \
    nuxelamp assets lockscreen CHANGELOG.md README.md nuxel.json.in \
    register-nuxel-launcher.py org.nuxel.Amp.desktop nuxel-amp-version org.nuxel.Amp.metainfo.xml VERSION \
  ) | ( cd "$WORK/nuxel-amp-$VERSION" && tar xf - )
find "$WORK/nuxel-amp-$VERSION" -name '__pycache__' -type d -prune -exec rm -rf {} + 2>/dev/null || true
cp "$ROOT/assets/nuxel-amp-appicon.png" "$WORK/org.nuxel.Amp.png"
tar czf "$WORK/nuxel-amp-$VERSION.tar.gz" -C "$WORK" "nuxel-amp-$VERSION"

$SSH "rm -rf /var/tmp/amp-rpmbuild; mkdir -p /var/tmp/amp-rpmbuild/{SOURCES,SPECS}"
$SCP "$WORK/nuxel-amp-$VERSION.tar.gz" "$WORK/org.nuxel.Amp.png" "$HOST:/var/tmp/amp-rpmbuild/SOURCES/" >/dev/null
$SCP "$ROOT/apps/nuxel-amp/nuxel-amp.spec" "$HOST:/var/tmp/amp-rpmbuild/SPECS/" >/dev/null
$SSH "set -e; cd /var/tmp/amp-rpmbuild
  rpmbuild -ba --define '_topdir /var/tmp/amp-rpmbuild' --define 'dist .fc43' SPECS/nuxel-amp.spec > build.log 2>&1 || { tail -30 build.log; exit 1; }
  ls -la RPMS/noarch/"
$SCP "$HOST:/var/tmp/amp-rpmbuild/RPMS/noarch/nuxel-amp-$VERSION-$REL.noarch.rpm" "$ROOT/" >/dev/null
$SCP "$HOST:/var/tmp/amp-rpmbuild/SRPMS/nuxel-amp-$VERSION-$REL.src.rpm" "$ROOT/" >/dev/null
cp "$WORK/nuxel-amp-$VERSION.tar.gz" "$ROOT/nuxel-amp-$VERSION-src.tar.gz"
sha256sum "$ROOT/nuxel-amp-$VERSION-$REL.noarch.rpm" "$ROOT/nuxel-amp-$VERSION-src.tar.gz" > "$ROOT/nuxel-amp-$VERSION-SHA256SUMS.txt"
cat "$ROOT/nuxel-amp-$VERSION-SHA256SUMS.txt"
