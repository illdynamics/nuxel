#!/usr/bin/env python3
"""Build a Debian package without dpkg-deb (stdlib tarfile + ar).

Usage: build_deb.py <source-tarball> <output.deb> [--stage DIR]
The package is Architecture: all (pure Python) and depends on the Debian
PyGObject/GTK4/libadwaita/GStreamer stack.
"""
import argparse
import io
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time

CONTROL = """Package: nuxel-bookplayer
Version: {version}
Section: sound
Priority: optional
Architecture: all
Depends: python3, python3-gi, python3-gi-cairo, gir1.2-gtk-4.0, gir1.2-adw-1, gir1.2-gstreamer-1.0, gir1.2-gst-plugins-base-1.0, gstreamer1.0-plugins-base, gstreamer1.0-plugins-good
Recommends: gstreamer1.0-plugins-bad, gstreamer1.0-plugins-ugly, gstreamer1.0-libav, pulseaudio-utils
Maintainer: Nuxel <nuxel@nuxel.dev>
Homepage: https://github.com/illdynamics/nuxel
Description: Native, privacy-friendly audiobook player
 Nuxel Book Player is a native GTK4 audiobook player with a folder-based
 library, reliable per-book resume, smart rewind, pitch-preserving speed,
 audio enhancement, sleep timer, bookmarks, statistics and MPRIS2 integration.
 It works fully offline with no account, telemetry or cloud dependency.
"""

POSTINST = """#!/bin/sh
set -e
rm -rf /usr/share/nuxel-bookplayer/nuxel_bookplayer/__pycache__ 2>/dev/null || true
gtk-update-icon-cache -q -t /usr/share/icons/hicolor 2>/dev/null || true
update-desktop-database -q /usr/share/applications 2>/dev/null || true
"""

POSTRM = """#!/bin/sh
set -e
gtk-update-icon-cache -q -t /usr/share/icons/hicolor 2>/dev/null || true
update-desktop-database -q /usr/share/applications 2>/dev/null || true
"""


def _tar_bytes(files):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz", format=tarfile.GNU_FORMAT) as tar:
        for name, data, mode in files:
            info = tarfile.TarInfo(name)
            info.size = len(data)
            info.mode = mode
            info.mtime = int(time.time())
            info.uid = info.gid = 0
            info.uname = info.gname = "root"
            tar.addfile(info, io.BytesIO(data))
    return buf.getvalue()


def _ar_entry(name, data):
    name = (name + "/").ljust(16)
    header = (name + str(0).ljust(12) + str(0).ljust(6) + str(0).ljust(6)
              + "100644".ljust(8) + str(len(data)).ljust(10) + "`\n")
    out = header.encode("ascii")
    out += data
    if len(data) % 2:
        out += b"\n"
    return out


def _derived_version(tarball):
    base = os.path.basename(tarball)
    m = __import__("re").match(r"nuxel-bookplayer-([0-9.]+)\.tar\.gz$", base)
    if not m:
        raise SystemExit("unable to derive version from tarball name: %s" % tarball)
    return m.group(1)


def build(tarball, output, stage=None):
    version = _derived_version(tarball)
    work = tempfile.mkdtemp(prefix="nuxel-deb-")
    try:
        src = os.path.join(work, "src")
        os.makedirs(src)
        with tarfile.open(tarball) as tar:
            for member in tar.getmembers():
                parts = member.name.split("/", 1)
                if len(parts) < 2:
                    continue
                member.name = parts[1]
                tar.extract(member, src)
        with open(os.path.join(src, "nuxel_bookplayer", "__init__.py"), encoding="utf-8") as fh:
            match = re.search(r'^APP_VERSION = "([0-9]+\.[0-9]+\.[0-9]+)"
        env = dict(os.environ)
        subprocess.run(["make", "-C", src, "install", "DESTDIR=" + root,
                        "PREFIX=/usr", "PYTHON=/usr/bin/python3"], check=True, env=env)
        files = []
        for base, dirs, names in os.walk(root):
            for d in dirs:
                full = os.path.join(base, d)
                rel = "./" + os.path.relpath(full, root)
                files.append((rel + "/", b"", 0o755))
            for n in names:
                full = os.path.join(base, n)
                rel = "./" + os.path.relpath(full, root)
                mode = os.stat(full).st_mode & 0o777 or 0o644
                with open(full, "rb") as fh:
                    files.append((rel, fh.read(), mode))
        control = _tar_bytes([
            ("./control", CONTROL.format(version=version).encode(), 0o644),
            ("./postinst", POSTINST.encode(), 0o755),
            ("./postrm", POSTRM.encode(), 0o755),
            ("./md5sums", _md5sums(files).encode(), 0o644),
        ])
        data = _tar_bytes(files)
        with open(output, "wb") as fh:
            fh.write(b"!<arch>\n")
            fh.write(_ar_entry("debian-binary", b"2.0\n"))
            fh.write(_ar_entry("control.tar.gz", control))
            fh.write(_ar_entry("data.tar.gz", data))
        return output
    finally:
        shutil.rmtree(work, ignore_errors=True)


def _md5sums(files):
    import hashlib
    lines = []
    for name, data, _mode in files:
        if name.endswith("/"):
            continue
        lines.append(f"{hashlib.md5(data).hexdigest()}  {name[2:]}")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tarball")
    ap.add_argument("output")
    args = ap.parse_args()
    print(build(args.tarball, args.output))


if __name__ == "__main__":
    main()
, fh.read(), re.M)
        if not match:
            raise ValueError("invalid Book Player source version")
        version = match.group(1)
        root = os.path.join(work, "root")
        env = dict(os.environ)
        subprocess.run(["make", "-C", src, "install", "DESTDIR=" + root,
                        "PREFIX=/usr", "PYTHON=/usr/bin/python3"], check=True, env=env)
        files = []
        for base, dirs, names in os.walk(root):
            for d in dirs:
                full = os.path.join(base, d)
                rel = "./" + os.path.relpath(full, root)
                files.append((rel + "/", b"", 0o755))
            for n in names:
                full = os.path.join(base, n)
                rel = "./" + os.path.relpath(full, root)
                mode = os.stat(full).st_mode & 0o777 or 0o644
                with open(full, "rb") as fh:
                    files.append((rel, fh.read(), mode))
        control = _tar_bytes([
            ("./control", CONTROL.format(version=version).encode(), 0o644),
            ("./postinst", POSTINST.encode(), 0o755),
            ("./postrm", POSTRM.encode(), 0o755),
            ("./md5sums", _md5sums(files).encode(), 0o644),
        ])
        data = _tar_bytes(files)
        with open(output, "wb") as fh:
            fh.write(b"!<arch>\n")
            fh.write(_ar_entry("debian-binary", b"2.0\n"))
            fh.write(_ar_entry("control.tar.gz", control))
            fh.write(_ar_entry("data.tar.gz", data))
        return output
    finally:
        shutil.rmtree(work, ignore_errors=True)


def _md5sums(files):
    import hashlib
    lines = []
    for name, data, _mode in files:
        if name.endswith("/"):
            continue
        lines.append(f"{hashlib.md5(data).hexdigest()}  {name[2:]}")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tarball")
    ap.add_argument("output")
    args = ap.parse_args()
    print(build(args.tarball, args.output))


if __name__ == "__main__":
    main()
