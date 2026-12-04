#!/usr/bin/env bash
# build-rpm.sh — reproducible on-device build of nuxel-amp-0.9.10-1.fc43.noarch.rpm
#
#   tools/apps/nuxel-amp-multimedia/build-rpm.sh [root@HOST]
#
# The handset has rpmbuild and gcc; this builds the pure-Python noarch player
# there (so the tarball is exactly this checkout) and copies the RPM back next
# to the previous nuxel-amp RPMs.  No boot/partition/firmware writes.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
HOST="${1:-root@10.11.12.99}"
KEY="${SSH_KEY:-$HOME/.ssh/wicked_wqn_id_rsa}"
SSH=(ssh -i "$KEY" -o BatchMode=yes -o StrictHostKeyChecking=no -o ConnectTimeout=10 "$HOST")
SCP=(scp -i "$KEY" -o BatchMode=yes -o StrictHostKeyChecking=no)
VERSION="0.9.10"
REL="1.fc43"
WORK="$ROOT/build/out/amp-rpm-$VERSION"
rm -rf "$WORK"; mkdir -p "$WORK/nuxel-amp-$VERSION"
APPS="$ROOT/apps/nuxel-amp"
( cd "$APPS" && tar cf - \
    --exclude='__pycache__' --exclude='*.pyc' --exclude='*.pyo' \
    nuxelamp assets lockscreen CHANGELOG.md README.md nuxel.json.in \
    register-nuxel-launcher.py org.nuxel.Amp.desktop nuxel-amp-version \
    org.nuxel.Amp.metainfo.xml VERSION \
  ) | ( cd "$WORK/nuxel-amp-$VERSION" && tar xf - )
# ONE copy of the boost model/limiter: it is shipped by nuxel-media-volume and
# placed in /usr/lib/nuxel (sys.path of the app), so the player, the CLI and the
# DSP cannot drift.  The RPM declares the dependency (nuxel-media-volume).
find "$WORK/nuxel-amp-$VERSION" -name '__pycache__' -type d -prune -exec rm -rf {} + 2>/dev/null || true
tar czf "$WORK/nuxel-amp-$VERSION.tar.gz" -C "$WORK" "nuxel-amp-$VERSION"
SHA=$(sha256sum "$WORK/nuxel-amp-$VERSION.tar.gz" | cut -d' ' -f1)
mkdir -p "$WORK/icons"
if [ -f "$ROOT/assets/nuxel-amp-applogo.png" ]; then
  cp "$ROOT/assets/nuxel-amp-applogo.png" "$WORK/icons/org.nuxel.Amp.png"
else
  cp "$APPS/assets/mascot.png" "$WORK/icons/org.nuxel.Amp.png"
fi
"${SSH[@]}" "rm -rf /var/tmp/amp-rpmbuild; mkdir -p /var/tmp/amp-rpmbuild/{SOURCES,SPECS}"
"${SCP[@]}" "$WORK/nuxel-amp-$VERSION.tar.gz" "$WORK/icons/org.nuxel.Amp.png" "$HOST:/var/tmp/amp-rpmbuild/SOURCES/" >/dev/null
"${SCP[@]}" "$APPS/nuxel-amp.spec" "$HOST:/var/tmp/amp-rpmbuild/SPECS/" >/dev/null
"${SSH[@]}" "set -e; cd /var/tmp/amp-rpmbuild
  rpmbuild -ba --define '_topdir /var/tmp/amp-rpmbuild' --define 'dist .fc43' SPECS/nuxel-amp.spec > build.log 2>&1 || { tail -40 build.log; exit 1; }
  echo '-- tarball sha256 expected: $SHA'
  sha256sum SOURCES/nuxel-amp-$VERSION.tar.gz
  ls -la RPMS/noarch/ SRPMS/ 2>/dev/null"
"${SCP[@]}" "$HOST:/var/tmp/amp-rpmbuild/RPMS/noarch/nuxel-amp-$VERSION-$REL.noarch.rpm" "$ROOT/" >/dev/null
"${SCP[@]}" "$HOST:/var/tmp/amp-rpmbuild/SRPMS/nuxel-amp-$VERSION-$REL.src.rpm" "$ROOT/" >/dev/null 2>&1 || true
cp "$WORK/nuxel-amp-$VERSION.tar.gz" "$ROOT/nuxel-amp-$VERSION-src.tar.gz"
( cd "$ROOT" && sha256sum "nuxel-amp-$VERSION-$REL.noarch.rpm" "nuxel-amp-$VERSION-src.tar.gz" > "nuxel-amp-$VERSION-SHA256SUMS.txt" )
cat "$ROOT/nuxel-amp-$VERSION-SHA256SUMS.txt"
