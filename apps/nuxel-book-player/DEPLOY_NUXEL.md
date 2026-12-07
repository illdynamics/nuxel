# Deploying on Nuxel

Tested against the S10+ at `root@10.100.10.1` port **2022** over USB SSH with
key `~/.ssh/wicked_wqn_id_rsa`. The device runs a Fedora 43 aarch64 userspace.

## What is deployed

- `/usr/bin/nuxel-bookplayer` launcher
- `/usr/share/nuxel-bookplayer/` sources, CSS and version
- `/usr/share/applications/org.nuxel.BookPlayer.desktop`
- `/usr/share/metainfo/org.nuxel.BookPlayer.metainfo.xml`
- `/usr/share/icons/hicolor/*/apps/org.nuxel.BookPlayer.png` (owner PNG)
- `/usr/share/man/man1/nuxel-bookplayer.1.gz`
- `/usr/share/locale/nl/LC_MESSAGES/nuxel-bookplayer.mo`

No boot image, kernel, DTB, partition, service, audio route or security
configuration is touched. Nuxel Amp and its MPRIS name are untouched.

## Build and install live (implemented and verified)

```sh
cd apps/nuxel-book-player
make dist                                    # source archive
SSH_PORT=2022 packaging/rpm/build-rpm.sh dist/nuxel-bookplayer-1.0.0.tar.gz root@10.100.10.1
scp -P 2022 -i ~/.ssh/wicked_wqn_id_rsa dist/rpm/nuxel-bookplayer-1.0.0-1.fc43.noarch.rpm root@10.100.10.1:/var/tmp/
ssh -p 2022 -i ~/.ssh/wicked_wqn_id_rsa root@10.100.10.1 \
  'dnf install -y --setopt=install_weak_deps=False /var/tmp/nuxel-bookplayer-1.0.0-1.fc43.noarch.rpm'
```

Verified on device: `nuxel-bookplayer --version` → 1.0.0; `--diagnostics`
reports GTK 4.20.4, libadwaita 1.8, GStreamer 1.26.11; desktop file validates;
icon installed; MPRIS registers; second invocation forwards to the running app.

## Launcher

The canonical launcher registries in this repository already contain
`org.nuxel.BookPlayer`. For a live `/etc` registry:

```sh
ssh -p 2022 -i ~/.ssh/wicked_wqn_id_rsa root@10.100.10.1 \
  'python3 /usr/share/nuxel-bookplayer/register-nuxel-launcher.py'          # dry run
ssh -p 2022 -i ~/.ssh/wicked_wqn_id_rsa root@10.100.10.1 \
  'python3 /usr/share/nuxel-bookplayer/register-nuxel-launcher.py --apply'  # admin step
```

The helper backs up the registry, only changes this entry and refuses unknown
schemas.

## Running from a desktop session

The GUI needs the user session environment:

```sh
sudo -u nuxel env XDG_RUNTIME_DIR=/run/user/1000 \
  DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus \
  WAYLAND_DISPLAY=wayland-0 GDK_BACKEND=wayland nuxel-bookplayer
```

## Rollback

```sh
ssh -p 2022 -i ~/.ssh/wicked_wqn_id_rsa root@10.100.10.1 'dnf remove nuxel-bookplayer'
# and, only if it was applied:
ssh -p 2022 -i ~/.ssh/wicked_wqn_id_rsa root@10.100.10.1 \
  'python3 /usr/share/nuxel-bookplayer/register-nuxel-launcher.py --remove --apply'  # before removal
```

User data under `/home/nuxel/.config|.local/share|.cache/nuxel-bookplayer` is
kept on removal. No system state needs restoring.

## Notes

- Screencopy is not functional on the currently running compositor build; UI was
  validated by live launches and a 39-check GUI smoke on device rather than by
  screenshots.
- Bluetooth was inactive on the device during testing, so Bluetooth routes are
  BLOCKED in the matrix rather than claimed.
