#!/usr/bin/env python3
"""Validate and unpack a Book Player source archive into a fresh directory."""
import argparse
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import tarfile


def archive_version(archive):
    match = re.fullmatch(r"nuxel-bookplayer-([0-9]+\.[0-9]+\.[0-9]+)\.tar\.gz", os.path.basename(archive))
    if not match:
        raise ValueError("invalid Book Player source archive name")
    return match.group(1)


def unpack_source(archive, destination):
    root = "nuxel-bookplayer-" + archive_version(archive)
    destination = Path(destination)
    if destination.is_symlink() or not destination.is_dir() or any(destination.iterdir()):
        raise ValueError("source destination must be an empty real directory")
    with tarfile.open(archive, "r:gz") as tar:
        seen = set()
        entries = []
        for member in tar:
            path = PurePosixPath(member.name)
            if path.is_absolute() or ".." in path.parts or not path.parts or path.parts[0] != root:
                raise ValueError("unsafe source archive path: " + member.name)
            if not (member.isdir() or member.isfile()):
                raise ValueError("unsupported source archive member: " + member.name)
            if path in seen:
                raise ValueError("duplicate source archive path: " + member.name)
            seen.add(path)
            if len(path.parts) == 1:
                if not member.isdir():
                    raise ValueError("archive root must be a directory")
                continue
            entries.append((member, destination.joinpath(*path.parts[1:])))
        for member, target in entries:
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                with tar.extractfile(member) as source, target.open("xb") as output:
                    shutil.copyfileobj(source, output)
                target.chmod(0o755 if member.mode & 0o111 else 0o644)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("archive")
    parser.add_argument("destination")
    args = parser.parse_args()
    unpack_source(args.archive, args.destination)


if __name__ == "__main__":
    main()
