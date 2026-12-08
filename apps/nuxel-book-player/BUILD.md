# Building from source

## Dependencies

Runtime (no compilation is needed — the application is pure Python):

Fedora:
```sh
sudo dnf install python3-gobject gtk4 libadwaita gstreamer1 \
  gstreamer1-plugins-base gstreamer1-plugins-good
# optional codecs:
sudo dnf install gstreamer1-plugins-bad-free gstreamer1-plugins-ugly-free gstreamer1-libav
```

Debian/Ubuntu:
```sh
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-4.0 gir1.2-adw-1 \
  gir1.2-gstreamer-1.0 gir1.2-gst-plugins-base-1.0 gstreamer1.0-plugins-base \
  gstreamer1.0-plugins-good
```

Build/test extras: `make`, `gettext` (for `.mo` files), `gzip`.

## Build, test, install

```sh
cd apps/nuxel-book-player
make check                  # runs the unit tests and byte-compiles the sources
make install                # to /usr, or DESTDIR=/tmp/stage PREFIX=/usr
```

The icon must be present as `nuxel-bookplayer-applogo.png` in this directory
(the unmodified owner PNG, also at `../../assets/app-icons/`). `make install`
fails if it is missing rather than substituting artwork.

## Packages

```sh
make dist                   # dist/nuxel-bookplayer-1.0.1.tar.gz + SHA256
make rpm                    # Fedora RPM (built on a Fedora host)
make deb                    # Debian package (dpkg-deb or pure-Python builder)
make flatpak                # Flatpak (needs flatpak-builder + GNOME SDK)
make nuxel-package          # Nuxel package metadata + launcher script
```

`packaging/rpm/build-rpm.sh <tarball> [user@host]` builds the RPM natively on
another Fedora machine (including the Nuxel phone), never performing a system
upgrade.

## Translations

```sh
po/build-mo.sh              # compile po/*.po -> po/*.gmo (installed by make install)
make pot                    # refresh the template
```

## Reproducibility notes

The application is pure Python; the RPM packs the exact source tree plus the
`po/*.gmo` catalogs. Build outputs of this feature branch were produced on the
S10+ (Fedora 43, Python 3.14.0) and on the authoring host; exact byte-for-byte
reproducibility of RPM metadata (timestamps) is not claimed.
