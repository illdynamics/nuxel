# LEGACYGEDDON R5 · Home services for Debian 13 armhf

R5 is a standalone opt-in application. Keep Phosh as the session and lock.
R4 can stay installed. Both use the same Home frontend and native Apps tab.
R5 adds System and a limited WebKit nuxelHost channel. No additional daemon,
root access, boot changes or Samsung services are needed.

## Install on a test copy

Use the nuxel-home-r5-armhf artifact from a successful legacy workflow.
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
  sha256sum -c nuxel-home-r5-armhf.tar.xz.sha256
  for path in usr/lib/nuxel-home-r5 usr/share/applications/org.nuxel.HomeLegacyR5.desktop
  do
    test ! -e "$root/$path" && test ! -L "$root/$path" || exit 1
  done
  sudo tar --keep-old-files --numeric-owner -xJf nuxel-home-r5-armhf.tar.xz -C "$root"
  sync
  sudo umount "$root"
)
```

Boot into Phosh as in the Lumia handover. Open **Nuxel Home R5** manually.
Home shows the web frontend. Apps lists visible desktop applications using
GIO. Try opening Console, switch back and close Home. Check touch, memory
and repeated launches. Report the archive digest, kernel version and redacted
terminal errors. For diagnostics run `/usr/lib/nuxel-home-r5/home.py --check`
then run the same command without --check from the graphical session.

## Test on the phone

1. Check the Apps tab launches Console. Verify that returning to Phosh works.
2. Open System and tap Refresh. Compare the battery with sysfs and the network
   state with NetworkManager. Missing hardware should report unavailable.
3. At a comfortable volume test one step down and back up. Check mute and
   restore it. Test brightness only with a working recovery route. logind
   decides whether the current session can change it.
4. Send the fixed test notification and verify it appears in Phosh.
5. Exit and reopen. Keep USB, kernel, firmware and boot settings intact.
   Never enter credentials in the web UI. The real lock integration is R6.

The existing NuxelHost.statusRead accepts battery-capacity, battery-status,
network-state, brightness, volume, capabilities and runtime. The capabilities
read returns a comma-separated list of readable sources. Write permissions
are checked separately by the system on each request. NuxelHost.action accepts
volume-up, volume-down, volume-mute, brightness-up and brightness-down.
The System tab uses these same service adapters. Notification testing and
app activation are native UI only. No notification history, arbitrary D-Bus
calls, terminal commands, settings writes or media grants are exposed.
The full Samsung quick settings panel is outside this interface.

To remove, close Home R5, power off and move only the two installed paths in
the loop above into a new backup directory outside the mounted root.

## Reproduce

Run `bash images/legacy/debian13-armhf/package-home-r4.sh /absolute/output r5`.
CI runs mock service tests, an amd64 GTK/WebKit Xvfb smoke test and ARMHF
imports in an extracted Debian root. Physical rendering and live services
still require the Lumia. R3 and R5 may proceed in parallel.
