# LEGACYGEDDON R7 · Debian 13 ARMHF apps

This optional overlay installs six independent desktop entries. Launch them
from Phosh or the Apps tab of Home R4, R5 or R6. Home is optional. This
overlay has no autostart, system service, kernel or lockscreen changes.

| App | What to test |
| --- | --- |
| Calculator | Multiply 6 by 7. Check scientific mode and history. The bundled Nuxel calculator has no bridge. History ends on exit. |
| Notes | Create a titled note, save, reopen, search the body, edit, then delete a disposable note. |
| Contacts | Store a name with free-form phone, email and details. Search, edit and reopen. No sync, calling or SIM access. |
| Files | Browse visible home folders, open a UTF-8 text file up to 64 KiB, then go back. Read-only, with links omitted. |
| Settings | Check the R5 status panel and test notifications. Try one volume step and restore it. Test brightness only with recovery access. |
| Browser | Enter a full HTTPS URL. Check navigation and Back. The single ephemeral view shares no bridge, cookies or storage with Home. No downloads or permission grants are provided by the app. |

Notes and Contacts use separate local SQLite databases under
`$XDG_DATA_HOME/nuxel-r7` (default `~/.local/share/nuxel-r7`).
They are unencrypted. Use dummy data during lab autologin testing. Back up
that directory with both apps closed. No existing PWA data is imported.

## Install on a test copy

Use the nuxel-apps-r7-armhf artifact from a successful legacy run. Compare
the tar.xz SHA-256 with that run's summary. The current unified Debian image
includes python3, python3-gi, gir1.2-gtk-4.0, gir1.2-adw-1, gir1.2-webkit-6.0
and wireplumber. Install those in the target OS first if missing.

On Linux, mount the trusted offline test root at /mnt/saimaa. Run the
following in Bash from the unpacked artifact. Keep your recovery copy.

```bash
(
  set -eu
  root=/mnt/saimaa
  mountpoint -q "$root"
  grep -q '^Nuxel experimental Debian 13 ARMHF ' "$root/etc/issue"
  sha256sum -c nuxel-apps-r7-armhf.tar.xz.sha256
  for path in usr/lib/nuxel-apps-r7 usr/share/applications/org.nuxel.LegacyR7.{Browser,Calculator,Contacts,Files,Notes,Settings}.desktop
  do
    test ! -e "$root/$path" && test ! -L "$root/$path" || exit 1
  done
  sudo tar --keep-old-files --numeric-owner -xJf nuxel-apps-r7-armhf.tar.xz -C "$root"
  sync
  sudo umount "$root"
)
```

Boot Phosh, check the six launchers, and exercise each app separately.
Check the on-screen keyboard, scrolling, app switching and available memory.
For diagnostics run `/usr/lib/nuxel-apps-r7/apps.py --check` then launch with
a name such as `/usr/lib/nuxel-apps-r7/apps.py Notes`. Redact personal data.

For rollback or before upgrading, close the apps and move only the seven
paths listed in the loop to a fresh backup outside the offline root. Retain
the user's database directory. Existing Home overlays keep working.

## Reproduce

From a full checkout run
`bash images/legacy/debian13-armhf/package-apps-r7.sh /absolute/output`.
CI compares repeated builds, runs unit tests and amd64 Xvfb UI smoke tests,
then checks ARMHF imports and R6 discovery on an extracted image. Browser
CI checks rejection of a local file URL without contacting external sites.
Physical performance, real services and online browsing need separate tests.
Camera, telephony, messages and multimedia are outside this first wave.
