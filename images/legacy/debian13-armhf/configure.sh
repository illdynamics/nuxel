# shellcheck shell=bash
target() { chroot "$root" "$@"; }
target passwd -l root
systemctl --root="$root" disable ssh.service ssh.socket
systemctl --root="$root" enable NetworkManager.service
systemctl --root="$root" set-default multi-user.target
rm -f "$root"/etc/ssh/ssh_host_* "$root"/{etc/resolv.conf,var/lib/dbus/machine-id,var/lib/systemd/random-seed,etc/machine-id}
touch "$root/etc/machine-id" "$root/etc/resolv.conf"
ln -s /etc/machine-id "$root/var/lib/dbus/machine-id"
printf '127.0.0.1 localhost\n127.0.1.1 nuxel\n::1 localhost\n' >"$root/etc/hosts"
echo nuxel >"$root/etc/hostname"
echo "Nuxel experimental Debian 13 ARMHF unified" | tee "$root/etc/issue" >"$root/etc/motd"
install -Dm644 ../../../assets/nuxel-background.png "$root/usr/share/nuxel/background.png"
install -Dm644 ../../../docs/legacy/lumia-handover.md "$root/usr/share/doc/nuxel/lumia-quickstart.md"
systemctl --root="$root" disable phosh.service
cat >"$root/usr/share/glib-2.0/schemas/99_nuxel.gschema.override" <<'END'
[org.gnome.desktop.background]
picture-uri='file:///usr/share/nuxel/background.png'
picture-uri-dark='file:///usr/share/nuxel/background.png'
END
compiler=/usr/bin/glib-compile-schemas
schemas=/usr/share/glib-2.0/schemas
target test -x /lib/ld-linux-armhf.so.3
target test -x "$compiler"
[[ $(target sh -c 'command -v glib-compile-schemas') == "$compiler" ]]
target "$compiler" --version
pass G08
target "$compiler" --strict "$schemas"
target test -s "$schemas/gschemas.compiled"
pass G09
for key in picture-uri picture-uri-dark; do
  [[ $(target env GSETTINGS_BACKEND=memory gsettings get org.gnome.desktop.background "$key") == "'file:///usr/share/nuxel/background.png'" ]]
done
pass G10
mkdir -p "$root/etc/systemd/system/ssh.service.d"
cat >"$root/etc/systemd/system/ssh.service.d/keys.conf" <<'END'
[Service]
ExecStartPre=
ExecStartPre=/usr/bin/ssh-keygen -A
ExecStartPre=/usr/sbin/sshd -t
END
printf 'PermitRootLogin no\nPasswordAuthentication no\nKbdInteractiveAuthentication no\n' >"$root/etc/ssh/sshd_config.d/00-nuxel.conf"
find "$root/var/log" -type f -delete
rm -f "$root/usr/bin/qemu-arm-static"
bash install-home.sh "$root"
