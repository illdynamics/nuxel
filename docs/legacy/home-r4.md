# LEGACYGEDDON R4 · Native Home for Debian 13 armhf

R2 supplies console-first Debian, optional Phosh startup and Home Preview.
R3 is the physical Phoc, Phosh and touch test with Quentin. R4 can proceed
in parallel. R5 covers the service bridge, R6 session and lock integration,
and R7 individual application ports. Keep the existing Phosh session for R4.

## Install on a test copy

Use the nuxel-home-r4-armhf artifact from a successful legacy workflow.
Compare its archive digest against the trusted run summary. On Debian 13 armhf
install the runtime dependencies in the target OS before taking it offline.

```sh
sudo apt install python3 python3-gi gir1.2-gtk-4.0 gir1.2-adw-1 gir1.2-webkit-6.0
```

On the Linux host, mount the trusted test root at /mnt/saimaa. Run from
the unpacked artifact directory. The checks reject an existing installation.

```sh
(
  set -eu
  root=/mnt/saimaa
  mountpoint -q "$root"
  grep -q '^Nuxel experimental Debian 13 ARMHF ' "$root/etc/issue"
  sha256sum -c nuxel-home-r4-armhf.tar.xz.sha256
  for path in usr/lib/nuxel-home-r4 usr/share/applications/org.nuxel.HomeLegacy.desktop
  do
    test ! -e "$root/$path" && test ! -L "$root/$path" || exit 1
  done
  sudo tar --keep-old-files --no-overwrite-dir --numeric-owner -xJf nuxel-home-r4-armhf.tar.xz -C "$root"
  sync
  sudo umount "$root"
)
```

Boot into Phosh as in the Lumia handover. Open **Nuxel Home R4** manually.
Home shows the web frontend. Apps lists visible desktop applications using
GIO. Try opening Console, switch back and close Home. Check touch, memory
and repeated launches. Report the archive digest, kernel version and redacted
terminal errors. For diagnostics run `/usr/lib/nuxel-home-r4/home.py --check`
then run the same command without --check from the graphical session.

This is a parallel GTK4/libadwaita host using the shared AppDef model and
R2 loopback asset handler. WebKit runs with ephemeral storage and software
rendering. Native launch is restricted to the separate Apps tab. The web
frontend has no privileged bridge. Do not enter credentials or rely on its
lock UI. No session replacement, boot changes or hardware services.

To roll back, close the app and move only the two installed paths above
out of the offline root into a fresh backup directory on the host.
The R2 Preview remains independent.

## Build and verification

Run `bash images/legacy/debian13-armhf/package-home-r4.sh /absolute/output`
from a complete checkout. The archive uses Debian's native interpreter and
libraries. The source test exercises HTTP and launcher filtering. CI extracts
the archive into a disposable copy of the validated rootfs and runs --check
there. Neither test proves WebKit rendering or physical Phosh startup.
