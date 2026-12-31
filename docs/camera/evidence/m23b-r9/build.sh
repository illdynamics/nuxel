#!/usr/bin/env bash
# Inside a fresh Fedora 43 aarch64 container with /evidence and /out mounted.
set -euo pipefail
test "$(uname -m)" = aarch64
test "$(rpm -E %fedora)" = 43
echo "${GITHUB_SHA:-local}"
df -h /
while true; do
  date -u
  df -B1 /
  grep -E '^(MemAvailable|SwapFree|SwapTotal):' /proc/meminfo
  cat /sys/fs/cgroup/memory.{peak,events,swap.current} 2>/dev/null || true
  sleep 60
done >> /out/storage &
trap 'kill "$!" || true' EXIT
dnf -y install rpm-build redhat-rpm-config dnf5-plugins git-core patch tar xz findutils
git clone --single-branch -b f43 https://src.fedoraproject.org/rpms/firefox.git /src
cd /src
git switch --detach 1465e7dfc36e96ec3825c12f3dbed41c426e080d
git rev-parse HEAD
echo 'bc4c75cf7bfbd63781433fa28c97cb01f5433acf114b483015cd7abd56ebc807  firefox.spec' | sha256sum -c
cp /evidence/m23b-r7/firefox-stop-candidate.patch .
patch --fuzz=0 -p1 < /evidence/m23b-r8/firefox.spec.patch
echo '3a479d2e8f710e397d645542b418a32d9d9fe9b65eede026d1c12963d673ab6d  firefox.spec' | sha256sum -c
# Avoid masking a failed mach build with cat's status in the Fedora spec.
grep -Fxq './mach build -v 2>&1 | cat - || exit 1' firefox.spec
sed -i 's|^\./mach build -v 2>\&1 .*|./mach build -v 2>\&1|' firefox.spec
grep -Fxq './mach build -v 2>&1' firefox.spec
cp firefox.spec sources firefox-stop-candidate.patch /out/
while read -r algo file eq hash; do
  test "$algo" = SHA512 && test "$eq" = '=' || exit 1
  file=${file:1:-1}
  curl --retry 3 -fsSL "https://src.fedoraproject.org/repo/pkgs/rpms/firefox/$file/sha512/$hash/$file" -o "$file"
done < sources
sha512sum --check sources
cc=third_party/libwebrtc/modules/video_capture/linux/video_capture_pipewire.cc
tar -xOJf firefox-157.0.1.source.tar.xz --wildcards "*/$cc" > /tmp/pipewire.cc
patch -F0 /tmp/pipewire.cc < firefox-stop-candidate.patch
echo '04b8b7d29cf6fb9672f25b5dac55ca481335a28403a0cb8a7992093102c1f71b  /tmp/pipewire.cc' | sha256sum -c
dnf -y builddep firefox.spec
# Fedora Koji firefox/157.0.1/1.fc43/data/logs/aarch64/root.log.
# Cargo 1.100 defaults to upstream locks incompatible with the Fedora vendor set.
base=https://kojipkgs.fedoraproject.org/packages/rust/1.98.1/1.fc43
mkdir /tmp/toolchain
for pkg in rust rust-std-static cargo; do
  rpm=$pkg-1.98.1-1.fc43.aarch64.rpm
  curl -fsSL --retry 3 "$base/aarch64/$rpm" -o /tmp/payload
  curl -fsSL --retry 3 "$base/data/sigcache/31645531/aarch64/$rpm.sig" -o /tmp/header
  # Restore the original Fedora signature block, including its 8-byte padding.
  python3 - "/tmp/toolchain/$rpm" <<'PYRPM'
import struct, sys
from pathlib import Path
data = Path('/tmp/payload').read_bytes()
sig = Path('/tmp/header').read_bytes()
def size(header):
    assert header[:4] == bytes.fromhex("8eade801")
    count, length = struct.unpack_from(">II", header, 8)
    return (16 + 16 * count + length + 7) & ~7
assert len(sig) == size(sig)
Path(sys.argv[1]).write_bytes(data[:96] + sig + data[96 + size(data[96:]):])
PYRPM
  rpmkeys -Kv "/tmp/toolchain/$rpm" | tee /tmp/check
  grep -iq '31645531.*OK' /tmp/check
done
sha256sum /tmp/toolchain/*.rpm > /out/toolchain
dnf -y downgrade /tmp/toolchain/*.rpm
cargo --version
dnf clean all
rpm -qa | sort > /out/packages
df -h /
# Mozilla's 30 GB floor, after dependencies and archives.
test "$(df -B1 --output=avail / | tail -1)" -ge 30000000000
rpmbuild -bb --define '_sourcedir /src' --define '_rpmdir /tmp/rpms' firefox.spec
rpmfile=/tmp/rpms/aarch64/firefox-157.0.1-1.fc43.nuxel.r8.1.aarch64.rpm
rpm -qip "$rpmfile" > /out/metadata
rpm -qpR "$rpmfile" > /out/requires
cp "$rpmfile" /out/
cd /out
sha256sum ./*.rpm firefox.spec sources firefox-stop-candidate.patch > SHA256SUMS
