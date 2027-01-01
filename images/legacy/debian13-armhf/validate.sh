# shellcheck shell=bash
pass() { echo "PASS $1"; }
grep -q '^VERSION_ID="13"' "$root/etc/os-release"
[[ $(target dpkg --print-architecture) == armhf ]]
pass G04
readelf -h "$root/bin/bash" | grep 'hard-float ABI'
readelf -A "$root/bin/bash" | grep 'Tag_CPU_arch: v7'
pass G05
target uname -m | grep '^armv'
pass G06
target getconf GNU_LIBC_VERSION | grep glibc
pass G07
target bash -ec 'echo ARM | cat | grep ARM'
pass G08
target apt-get check
[[ -z $(target dpkg --audit) ]]
target dpkg-query -W -f='${Package} ${Version} ${Architecture}\n' >"$out/$variant-packages.txt"
for pkg in $packages; do grep -q "^$pkg " "$out/$variant-packages.txt"; done
pass G09
[[ $(target systemctl get-default) == multi-user.target ]]
target systemctl is-enabled NetworkManager.service
target systemd-analyze verify --man=no --recursive-errors=no ssh.service NetworkManager.service
pass G10
checklibs() {
  target /lib/ld-linux-armhf.so.3 --list "$1" >"$work/libs"
  grep -q libc.so "$work/libs"
  if grep 'not found' "$work/libs"; then exit 1; fi
}
checklibs /bin/bash
checklibs /usr/sbin/sshd
pass G11
python3 tests/audit.py "$root"
pass G12
if grep -irE 'samsung|exynos|shannon|teegris' "$root/etc/systemd/system" --exclude-dir='*.wants' 2>/dev/null; then exit 1; fi
pass G13
awk -F: '$2 !~ /^[!*]/ {exit 1}' "$root/etc/shadow"
[[ ! -s $root/etc/machine-id && ! -s $root/var/lib/dbus/machine-id ]]
for unit in ssh.service ssh.socket; do [[ $(target systemctl is-enabled "$unit") == disabled ]]; done
[[ -z $(find "$root" \( -name 'ssh_host_*' -o -name authorized_keys \)) ]]
if grep -rlE '^-----BEGIN .*PRIVATE KEY-----' "$root/etc" "$root/home" "$root/root"; then exit 1; fi
pass G14
if [[ $variant == graphical ]]; then
  checklibs /usr/bin/phoc
  checklibs /usr/bin/phosh
  checklibs /usr/bin/kgx
  target phoc --version
  pass G16
fi
[[ $(stat -c %u:%g:%a "$root/usr/bin/sudo") == 0:0:4755 && -L $root/bin ]]
pass G18
ssh-keygen -q -t ed25519 -N '' -f "$work/key"
openssl rand -hex 24 | bash provision.sh "$root" r1probe --sudo --key "$work/key.pub" --ssh
target id r1probe | grep sudo
target passwd -S r1probe | grep '^r1probe P '
target systemctl is-enabled ssh.service
cmp "$work/key.pub" "$root/home/r1probe/.ssh/authorized_keys"
target ssh-keygen -A
mkdir -p "$root/run/sshd"
target /usr/sbin/sshd -t
pass G15
