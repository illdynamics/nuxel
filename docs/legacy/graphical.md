# Lumia 550 · Nuxel graphical test build

## Already running Debian 13 ARMHF and Phosh

Choose **nuxel-graphical-overlay-armhf**. Unzip the Actions download on
Linux. The tar.xz inside contains root-relative files for Home R6 (including
the native service bridge), Calculator, Contacts, Notes, Files, Settings and
Browser. No kernel, DTB, modules, networking, accounts or session settings
are changed. R4 and R5 are older alternatives and are unnecessary.

On the phone check dependencies before taking it offline. The current Nuxel
Debian image includes these packages. If missing, install them on the target
using apt before proceeding.

```sh
dpkg --print-architecture
dpkg-query -W python3 python3-gi gir1.2-gtk-4.0 gir1.2-adw-1 gir1.2-webkit-6.0 wireplumber
```

Keep your working card and recovery route. Power off, mount the trusted
**copy** of the Debian root at /mnt/saimaa on Linux, and open Bash in the
unzipped artifact. Compare the archive digest to the trusted Actions summary.
Inspect the .list file. The commands below refuse an existing R6 or R7
installation. If already installed, back up those paths first as described below.

```bash
(
  set -eu
  root=/mnt/saimaa
  mountpoint -q "$root"
  test -s "$root/usr/share/phosh/phoc.ini"
  grep -q '^VERSION_ID="13"' "$root/etc/os-release"
  test -e "$root/usr/lib/arm-linux-gnueabihf/libc.so.6"
  archive=nuxel-graphical-overlay-armhf.tar.xz
  sha256sum -c "$archive.sha256"
  for path in usr/lib/nuxel-home-r6 usr/lib/nuxel-apps-r7 \
    usr/share/applications/org.nuxel.HomeLegacyR6.desktop \
    usr/share/applications/org.nuxel.LegacyR7.{Browser,Calculator,Contacts,Files,Notes,Settings}.desktop
  do
    test ! -e "$root/$path" && test ! -L "$root/$path" || exit 1
  done
  sudo tar --keep-old-files --numeric-owner -xJf "$archive" -C "$root"
  sync
  sudo umount "$root"
)
```

Boot normally. Launch **Nuxel Home R6** from Phosh. Check Apps, System
and Preview, open Notes and Calculator, and switch back. Preview is a web
demo. Never type credentials into it. Phosh owns authentication. Confirm
real lock and unlock, keyboard, touch and USB recovery before enabling startup.

For automatic Home launch at each Phosh login, run as the session user
without sudo: `/usr/lib/nuxel-home-r6/home.py --enable-autostart`.
To undo, use `--disable-autostart` and Exit Home. See home-r6.md for
offline recovery. For rollback or replacement, shut down and move only the
two application directories and seven desktop files named in the loop into
a fresh backup outside the mounted root. Preserve user data. See apps-r7.md
for app limitations and database locations.

## Fresh test root only

Choose **nuxel-debian13-armhf-rootfs** instead. Its rootfs tar.xz already
contains Phosh, Phoc, Squeekboard, Mesa, GTK, WebKit and the entire overlay.
Do not extract this over a working system or reinstall the overlay.
Follow lumia-quickstart.md in that artifact for fresh extraction, user
provisioning and the Lumia kernel, DTB, firmware, USB and boot setup.
It defaults to console for recovery. To opt into graphical lab autologin
on the offline copy after provisioning a non-admin user named quentin,
run `sudo bash lumia-ui.sh /mnt/saimaa enable quentin software` on the host.
This permits physical login after reboot. Use only on a controlled device.
Revert with `sudo bash lumia-ui.sh /mnt/saimaa disable`. For Home startup
follow the per-user step above. This is userspace, not a flashable image.
