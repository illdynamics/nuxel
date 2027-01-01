#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
[[ $EUID == 0 && $(uname -s) == Linux && $1 =~ ^(minimal|graphical)$ ]]
variant=$1
out=$(realpath -m "$2")
mkdir -p "$out"
[[ -z $(ls -A "$out") ]]
work=$(mktemp -d)
trap 'rm -rf --one-file-system "$work"' EXIT
root=$work/root
export LC_ALL=C SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:?}"
packages=$(cat packages-minimal.txt)
if [[ $variant == graphical ]]; then packages+=" $(cat packages-graphical.txt)"; fi
# mmdebstrap manages mounts inside the disposable Linux build environment.
mmdebstrap --mode=root --variant=minbase --architectures=armhf \
  --aptopt='APT::Install-Recommends "false"' --include="$(xargs <<<"$packages" | tr ' ' ',')" \
  trixie "$root" 'deb https://deb.debian.org/debian trixie main' \
  'deb https://deb.debian.org/debian trixie-updates main' \
  'deb https://deb.debian.org/debian-security trixie-security main'
echo 'PASS G01'
source configure.sh
source package.sh
