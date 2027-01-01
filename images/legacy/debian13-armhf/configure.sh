# shellcheck shell=bash
target() { chroot "$root" "$@"; }
target passwd -l root
target systemctl disable ssh.service ssh.socket
target systemctl enable NetworkManager.service
target systemctl set-default multi-user.target
rm -f "$root"/etc/ssh/ssh_host_* "$root"/{etc/resolv.conf,var/lib/dbus/machine-id,var/lib/systemd/random-seed,etc/machine-id}
touch "$root/etc/machine-id" "$root/etc/resolv.conf"
ln -s /etc/machine-id "$root/var/lib/dbus/machine-id"
printf '127.0.0.1 localhost\n127.0.1.1 nuxel\n::1 localhost\n' >"$root/etc/hosts"
echo nuxel >"$root/etc/hostname"
echo "Nuxel experimental Debian 13 ARMHF $variant" | tee "$root/etc/issue" >"$root/etc/motd"
install -Dm644 ../../../assets/nuxel-background.png "$root/usr/share/nuxel/background.png"
install -Dm644 ../../../docs/legacy/lumia-handover.md "$root/usr/share/doc/nuxel/lumia-quickstart.md"
if [[ $variant == graphical ]]; then
  target systemctl disable phosh.service
  cat >"$root/usr/share/glib-2.0/schemas/99_nuxel.gschema.override" <<'END'
[org.gnome.desktop.background]
picture-uri='file:///usr/share/nuxel/background.png'
picture-uri-dark='file:///usr/share/nuxel/background.png'
END
  target glib-compile-schemas --strict /usr/share/glib-2.0/schemas
fi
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
