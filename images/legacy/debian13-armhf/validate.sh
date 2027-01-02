# shellcheck shell=bash
grep -q '^VERSION_ID="13"' "$root/etc/os-release"
[[ $(target dpkg --print-architecture) == armhf ]]
pass G03
readelf -h "$root/bin/bash" | grep 'hard-float ABI'
readelf -A "$root/bin/bash" | grep 'Tag_CPU_arch: v7'
pass G04
target uname -m | grep '^armv'
pass G05
target getconf GNU_LIBC_VERSION | grep glibc
pass G06
target bash -ec 'echo ARM | cat | grep ARM'
target apt-get check
target dpkg --audit >"$work/dpkg-audit"
[[ ! -s $work/dpkg-audit ]]
target dpkg-query -W -f='${Package} ${Version} ${Architecture}\n' >"$out/packages.txt"
for pkg in $packages; do grep -q "^$pkg " "$out/packages.txt"; done
pass G07
[[ $(systemctl --root="$root" get-default) == multi-user.target ]]
systemctl --root="$root" is-enabled NetworkManager.service
target systemd-analyze verify --man=no --recursive-errors=no ssh.service NetworkManager.service
pass G14
checklibs() {
  target /lib/ld-linux-armhf.so.3 --list "$1" >"$work/libs"
  grep -q libc.so "$work/libs"
  if grep 'not found' "$work/libs"; then exit 1; fi
}
checklibs /bin/bash
checklibs /usr/sbin/sshd
python3 tests/audit.py "$root"
pass G17
if grep -irE 'samsung|exynos|shannon|teegris' "$root/etc/systemd/system" --exclude-dir='*.wants' 2>/dev/null; then exit 1; fi
pass G18
expected='G16 locked accounts, empty machine ID, disabled SSH and no keys'
awk -F: '$2 !~ /^[!*]/ {exit 1}' "$root/etc/shadow"
# Absolute D-Bus links resolve against the builder outside the chroot.
target test -f /etc/machine-id
target test ! -L /etc/machine-id
target test ! -s /etc/machine-id
[[ $(target readlink /var/lib/dbus/machine-id) == /etc/machine-id ]]
target test ! -s /var/lib/dbus/machine-id
# Disabled is an expected nonzero status. Keep it out of the inherited ERR
# trap, but reject missing units, masks, and command errors.
check_disabled() {
  local state
  if state=$(systemctl --root="$root" is-enabled "$1"); then
    return 1
  fi
  [[ $state == disabled ]]
}
for unit in ssh.service ssh.socket phosh.service; do check_disabled "$unit"; done
[[ -z $(find "$root" \( -name 'ssh_host_*' -o -name authorized_keys \)) ]]
if grep -rlE '^-----BEGIN .*PRIVATE KEY-----' "$root/etc" "$root/home" "$root/root"; then exit 1; fi
pass G16
expected='G11 loadable Phoc and version output'
checklibs /usr/bin/phoc
target /usr/bin/phoc --version
pass G11
expected='G12 loadable Phosh and installed session launcher'
checklibs /usr/libexec/phosh
target test -x /usr/libexec/phosh
target test -x /usr/bin/gnome-session
target test -s /usr/share/phosh/phoc.ini
target test -s /usr/share/gnome-session/sessions/phosh.session
target /usr/bin/phosh-session --version
pass G12
expected='G13 resolved terminal and graphical libraries'
checklibs /usr/bin/kgx
checklibs /usr/lib/arm-linux-gnueabihf/libgtk-4.so.1
checklibs /usr/lib/arm-linux-gnueabihf/libadwaita-1.so.0
checklibs /usr/lib/arm-linux-gnueabihf/libwayland-client.so.0
checklibs /usr/lib/arm-linux-gnueabihf/libEGL_mesa.so.0
pass G13
expected='G20 root-owned setuid sudo and merged /usr'
[[ $(stat -c %u:%g:%a "$root/usr/bin/sudo") == 0:0:4755 && -L $root/bin ]]
pass G20
expected='G15 provisioned sudo user and valid SSH configuration'
ssh-keygen -q -t ed25519 -N '' -f "$work/key"
openssl rand -hex 24 | bash provision.sh "$root" r1probe --sudo --key "$work/key.pub" --ssh
target id r1probe | grep sudo
target passwd -S r1probe | grep '^r1probe P '
systemctl --root="$root" is-enabled ssh.service
cmp "$work/key.pub" "$root/home/r1probe/.ssh/authorized_keys"
target ssh-keygen -A
mkdir -p "$root/run/sshd"
target /usr/sbin/sshd -t
target /usr/sbin/sshd -T >"$work/sshd-effective"
for setting in 'permitrootlogin no' 'passwordauthentication no' 'kbdinteractiveauthentication no' 'pubkeyauthentication yes'; do
  grep -Fxq "$setting" "$work/sshd-effective"
done
pass G15
unset expected
expected='ARMHF Home frontend and WebKit runtime'
target python3 -c 'import gi; gi.require_version("Gtk","4.0"); gi.require_version("WebKit","6.0"); from gi.repository import Gtk, WebKit; assert WebKit.NetworkSession.new_ephemeral and WebKit.HardwareAccelerationPolicy.NEVER is not None'
target test -x /usr/bin/nuxel-home-preview
target test -s /usr/share/nuxel/preview/pwa/nuxel-home/index.html
target test -s /usr/share/applications/org.nuxel.HomePreview.desktop
pass G23
expected='opt-in Phosh startup and console rollback on extracted copy'
bash lumia-ui.sh "$root" enable r1probe
[[ $(systemctl --root="$root" get-default) == graphical.target ]]
for unit in phosh.service nuxel-lumia-report.service; do
  systemctl --root="$root" is-enabled "$unit"
done
target systemd-analyze verify --man=no --recursive-errors=no phosh.service nuxel-lumia-report.service
target sh -n /usr/local/sbin/nuxel-lumia-report
bash lumia-ui.sh "$root" disable
[[ $(systemctl --root="$root" get-default) == multi-user.target ]]
check_disabled phosh.service
[[ ! -e $root/etc/systemd/system/nuxel-lumia-report.service ]]
[[ ! -e $root/usr/local/sbin/nuxel-lumia-report ]]
# Exercise the old rootfs path without kbd on this disposable copy.
mv "$root/usr/bin/chvt" "$work/chvt"
bash lumia-ui.sh "$root" enable r1probe software
drop="$root/etc/systemd/system/phosh.service.d/80-nuxel-lumia.conf"
grep -Fxq 'Conflicts=getty@tty1.service' "$drop"
grep -Fxq 'TTYPath=/dev/tty1' "$drop"
target systemd-analyze verify --man=no --recursive-errors=no phosh.service
bash lumia-ui.sh "$root" disable
mv "$work/chvt" "$root/usr/bin/chvt"
[[ ! -e $drop && $(systemctl --root="$root" get-default) == multi-user.target ]]
check_disabled phosh.service
[[ ! -e $root/etc/systemd/system/nuxel-lumia-report.service ]]
[[ ! -e $root/usr/local/sbin/nuxel-lumia-report ]]
bash lumia-ui.sh "$root" enable r1probe auto
if grep -Eq 'GSK_RENDERER|LIBGL_ALWAYS_SOFTWARE|WLR_RENDERER_ALLOW_SOFTWARE' "$drop"; then exit 1; fi
bash lumia-ui.sh "$root" disable
check_disabled phosh.service
[[ ! -e $drop && $(systemctl --root="$root" get-default) == multi-user.target ]]
pass G24
unset expected
