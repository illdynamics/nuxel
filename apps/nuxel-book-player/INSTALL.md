# Installation

## Fedora (and the Nuxel phone)

```sh
sudo dnf install ./nuxel-bookplayer-1.0.0-1.fc43.noarch.rpm
```

This installs `/usr/bin/nuxel-bookplayer`, the application sources under
`/usr/share/nuxel-bookplayer`, the desktop entry, the AppStream metadata, the
man page, the Dutch catalog and the application icon at all standard hicolor
sizes (16 to 512 px) as `org.nuxel.BookPlayer.png` from the owner-provided PNG.

Verify:

```sh
nuxel-bookplayer --version            # 1.0.0
nuxel-bookplayer --diagnostics        # JSON report of audio/database state
desktop-file-validate /usr/share/applications/org.nuxel.BookPlayer.desktop
```

## Debian / Ubuntu

```sh
sudo apt install ./nuxel-bookplayer_1.0.0_all.deb
```

(both packages are `Architecture: all` because the application is pure Python;
it runs on x86_64 and aarch64 wherever the GTK4/GStreamer stack exists).

## Running without installing

```sh
cd apps/nuxel-book-player
python3 -m nuxel_bookplayer
```

## Nuxel launcher

The package includes the sources and an opt-in registration helper:

```sh
python3 /usr/share/nuxel-bookplayer/register-nuxel-launcher.py            # dry run
sudo python3 /usr/share/nuxel-bookplayer/register-nuxel-launcher.py --apply
```

The canonical launcher registries in this repository
(`pwa/nuxel-common/app-registry.json`, `shell/nuxel-home-native/nuxel_home/app_registry.json`)
already contain the `org.nuxel.BookPlayer` entry, so the app appears in the
launcher after the launcher picks up the updated registry. The helper only adds
or removes this one entry and refuses unknown registry schemas.

## Default location and data

```text
~/.config/nuxel-bookplayer/settings.json
~/.local/share/nuxel-bookplayer/library.sqlite3
~/.cache/nuxel-bookplayer/artwork, thumbnails
```

Nothing is written into audiobook folders unless you explicitly export into them.

## Uninstalling

```sh
sudo dnf remove nuxel-bookplayer          # or: sudo apt remove nuxel-bookplayer
```

User data is intentionally kept. To delete it as well:

```sh
rm -r ~/.config/nuxel-bookplayer ~/.local/share/nuxel-bookplayer ~/.cache/nuxel-bookplayer
```

## Audio backends

The application uses GStreamer's audio sink, which follows the system default
(PipeWire via PulseAudio compatibility, or PulseAudio, or ALSA). The output
device selector lists the sinks reported by `pactl`; selecting a device does not
modify any system configuration.

Missing decoders produce an actionable message naming the distribution packages
to install; DRM-protected files are refused.
