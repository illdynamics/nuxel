#!/bin/bash
set -Eeuo pipefail
trap 'echo "FAIL ${BASH_SOURCE[0]##*/} line $LINENO command=$BASH_COMMAND expected=${expected:-success}" >&2' ERR
cd "$(dirname "$0")"
[[ $EUID == 0 && $(uname -s) == Linux && $# == 1 ]]
out=$(realpath -m "$1")
mkdir -p "$out"
[[ -z $(ls -A "$out") ]]
work=$(mktemp -d)
trap 'rm -rf --one-file-system "$work"' EXIT
root=$work/root
export LC_ALL=C SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:?}"
mount --make-rprivate /
packages=$(cat packages-minimal.txt packages-graphical.txt)
# mmdebstrap manages mounts inside the disposable Linux build environment.
mmdebstrap --mode=root --variant=minbase --architectures=armhf \
  --aptopt='APT::Install-Recommends "false"' --include="$(xargs <<<"$packages" | tr ' ' ',')" \
  trixie "$root" 'deb https://deb.debian.org/debian trixie main' \
  'deb https://deb.debian.org/debian trixie-updates main' \
  'deb https://deb.debian.org/debian-security trixie-security main'
pass() { echo "PASS $1"; echo "$1" >>"$work/gates"; }
pass G01
source configure.sh
source package.sh
