# LEGACYGEDDON R6 · Home session for Debian 13 armhf

R6 starts maximized on Apps. System retains the R5 controls.
Preview loads the web frontend on first use. Its lock artwork is a demo.
Never enter credentials there. Use only Phosh for authentication.
R4 and R5 may stay installed. Keep console and USB recovery available.
Lab autologin still permits physical access after reboot. Use a non-admin
test account and verify Phosh lock and unlock before enabling startup.

## Install on a test copy

Use the nuxel-home-r6-armhf artifact from a successful legacy workflow.
Compare its archive digest against the trusted run summary. On Debian 13 armhf
install the runtime dependencies in the target OS before taking it offline.

```sh
sudo apt install python3 python3-gi gir1.2-gtk-4.0 gir1.2-adw-1 gir1.2-webkit-6.0 wireplumber
```

On the Linux host, mount the trusted test root at /mnt/saimaa. Run from
the unpacked artifact directory. The checks reject an existing installation.

```sh
(
  set -eu
  root=/mnt/saimaa
  mountpoint -q "$root"
  grep -q '^Nuxel experimental Debian 13 ARMHF ' "$root/etc/issue"
  sha256sum -c nuxel-home-r6-armhf.tar.xz.sha256
  for path in usr/lib/nuxel-home-r6 usr/share/applications/org.nuxel.HomeLegacyR6.desktop
  do
    test ! -e "$root/$path" && test ! -L "$root/$path" || exit 1
  done
  sudo tar --keep-old-files --numeric-owner -xJf nuxel-home-r6-armhf.tar.xz -C "$root"
  sync
  sudo umount "$root"
)
```

## Acceptance and recovery

1. Open Nuxel Home R6 manually. Launch Console and switch back using Phosh.
   Reopening R6 should present the same window. Swipe the labeled strip above the bottom controls
   horizontally to change tabs or tap the header tabs. Test System and Preview.
   Compare available memory with `free -m` before launch, after opening Preview
   and after Exit Home. Exit releases the host without restarting it.
2. Tap Lock via Phosh. R6 sends only org.gnome.ScreenSaver.Lock on the user
   bus. A reply is not proof of locking. Verify the system lock blocks access,
   then unlock through Phosh. If it fails, lock manually and report the failure.
   Check suspend, resume and the hardware power key separately.
3. For optional startup run `/usr/lib/nuxel-home-r6/home.py --enable-autostart`
   **as the session user**. Log out and back in. Check XDG_CURRENT_DESKTOP
   includes Phosh if the session ignores the XDG autostart entry.
4. To revert run `/usr/lib/nuxel-home-r6/home.py --disable-autostart` as that
   user and exit Home. For offline recovery move the user's
   `$XDG_CONFIG_HOME/autostart/org.nuxel.HomeLegacyR6.desktop` (default
   `~/.config/autostart/org.nuxel.HomeLegacyR6.desktop`) to backup storage.
   Move the two installed paths above out of the offline root to remove R6.
   The R2 lumia-ui.sh disable command remains available for console recovery.

Build with `bash images/legacy/debian13-armhf/package-home-r4.sh /absolute/output r6`.
CI uses mock services, amd64 Xvfb and ARMHF import checks. Actual Phosh
startup, authentication, gestures and memory use need device testing.
