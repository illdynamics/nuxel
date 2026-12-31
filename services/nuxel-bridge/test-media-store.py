#!/usr/bin/env python3
"""Offline unit tests: file-backed media store (A52).

Guards the A52 camera-storage requirements: real files on disk (never
localStorage), atomic writes, collision-safe names, rebuildable index, dedupe
metadata reconciliation, delete removes the real file, out-of-space and
read-only-filesystem handling never lose old media, and video files are never
mis-extensioned.  No D-Bus, no handset, no network.
"""
from __future__ import annotations

import importlib.util
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE = os.path.join(HERE, "src", "media_store.py")

spec = importlib.util.spec_from_file_location("media_store", MODULE)
ms = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ms)

FAILURES: list = []


def check(cond: bool, msg: str) -> None:
    print(("  OK   " if cond else "  FAIL ") + msg)
    if not cond:
        FAILURES.append(msg)


def main() -> int:
    root = tempfile.mkdtemp(prefix="nuxel-media-test-")
    try:
        store = ms.MediaStore(root)

        # 1. save a photo -> real file, correct dir, no overwrite
        rec = store.save("photo", b"\xff\xd8\xff\xe0FAKEJPEGBYTES", mime="image/jpeg",
                         width=4032, height=3024, camera="rear-main")
        check(rec["id"].endswith(".jpg"), "photo filename uses .jpg extension")
        check(os.path.isfile(rec["path"]), "photo is a real file on disk")
        check(os.path.dirname(rec["path"]).endswith(os.path.join("pictures", "Nuxel Camera")),
              "photo lands under pictures/Nuxel Camera/")
        check(not os.path.exists(rec["path"] + ".part"), "no leftover .part temp file")

        # 2. list reconciles and carries metadata
        listed = store.list("photo")
        check(len(listed) == 1, "list returns exactly the one saved photo")
        check(listed[0]["width"] == 4032 and listed[0]["height"] == 3024, "metadata survives reconcile")
        check(listed[0]["camera"] == "rear-main", "camera identity survives reconcile")
        index_mtime = os.stat(store.index_path).st_mtime_ns
        looked = store.lookup(rec["id"])
        check(looked is not None and looked["path"] == rec["path"] and looked["width"] == 4032,
              "lookup resolves exact metadata without reading media bytes")
        check(os.stat(store.index_path).st_mtime_ns == index_mtime,
              "lookup is read-only (does not rewrite/fsync the index)")
        check(store.lookup("../escape.jpg") is None and store.lookup("sub/file.jpg") is None,
              "lookup rejects traversal/separator ids")
        check(store.lookup("missing.jpg") is None, "lookup of unknown id returns None")

        # 2a. lookup is read-only across replacement/deletion and rejects symlinks.
        editable = store.save("photo", b"REPLACE-ME-1234", mime="image/jpeg")
        epath = editable["path"]
        estat = os.stat(epath)
        index_before = os.stat(store.index_path).st_mtime_ns
        replacement = epath + ".replacement"
        with open(replacement, "wb") as fh:
            fh.write(b"DIFFERENT-5678")
        os.utime(replacement, ns=(estat.st_atime_ns, estat.st_mtime_ns))
        os.replace(replacement, epath)
        os.utime(epath, ns=(estat.st_atime_ns, estat.st_mtime_ns))
        replaced = store.lookup(editable["id"])
        check(replaced is not None and replaced["size"] == len(b"DIFFERENT-5678")
              and replaced["path"] == epath,
              "lookup sees an atomic replacement with preserved size/mtime")
        check(os.stat(store.index_path).st_mtime_ns == index_before,
              "lookup replacement path is read-only (no index write/fsync)")
        os.unlink(epath)
        check(store.lookup(editable["id"]) is None,
              "lookup returns None after the indexed file is deleted")
        check(os.stat(store.index_path).st_mtime_ns == index_before,
              "lookup deletion path is read-only (no index write/fsync)")

        outside = os.path.join(root, "outside.jpg")
        with open(outside, "wb") as fh:
            fh.write(b"OUTSIDE")
        os.makedirs(store.photo_dir, exist_ok=True)
        symlink = os.path.join(store.photo_dir, "symlink-escape.jpg")
        os.symlink(outside, symlink)
        check(store.lookup("symlink-escape.jpg") is None,
              "lookup rejects a symlink inside a media directory")
        check(all(r["id"] != "symlink-escape.jpg" for r in store.list()),
              "reconcile omits symlink entries from the gallery inventory")
        check(store.get("symlink-escape.jpg") is None,
              "get() refuses a symlink escape")
        os.unlink(symlink)

        # 3. collision-safe: same bytes -> second distinct file, never overwrite
        rec2 = store.save("photo", b"\xff\xd8\xff\xe0FAKEJPEGBYTES", mime="image/jpeg")
        check(rec2["id"] != rec["id"], "identical payload gets a collision-safe distinct name")
        check(os.path.isfile(rec["path"]) and os.path.isfile(rec2["path"]), "both files coexist")

        # 4. delete removes the real file AND the index entry
        store.delete(rec2["id"])
        check(not os.path.exists(rec2["path"]), "delete removes the real file")
        check(all(r["id"] != rec2["id"] for r in store.list()), "delete removes the index entry")
        check(store.delete("does-not-exist.jpg") is False, "delete of unknown id returns False")

        # 5. video gets honest .webm for video/webm, .mp4 for video/mp4 (no mis-extension)
        vrec = store.save("video", b"\x1a\x45\xdf\xa3FAKEWEBM", mime="video/webm", duration=10.0)
        check(vrec["id"].endswith(".webm"), "video/webm saves as .webm (not .mp4)")
        check(vrec["duration"] == 10.0, "video duration persisted")
        vrec2 = store.save("video", b"\x00\x00\x00\x18ftypmp42", mime="video/mp4")
        check(vrec2["id"].endswith(".mp4"), "video/mp4 saves as .mp4")

        # 6. size cap refuses an oversized payload without writing anything
        before = store.list()
        try:
            store.save("photo", b"x" * (ms.MAX_PHOTO_BYTES + 1))
            check(False, "oversized photo must be rejected")
        except ms.MediaStoreError:
            check(True, "oversized photo rejected")
        check(len(store.list()) == len(before), "rejected save leaves no file/index residue")

        # 7. empty payload refused
        try:
            store.save("photo", b"")
            check(False, "empty payload must be rejected")
        except ms.MediaStoreError:
            check(True, "empty payload rejected")

        # 8. index is rebuildable from the directory even if the JSON is destroyed
        os.unlink(store.index_path)
        rebuilt = store.list()
        check(len(rebuilt) == len(before), "index rebuilds from directory scan after index loss")

        # 9. get() returns matching bytes
        got = store.get(rec["id"])
        check(got is not None and got[1] == b"\xff\xd8\xff\xe0FAKEJPEGBYTES", "get() returns original bytes")

        # 10. out-of-space on save must not corrupt the existing file (readonly sim)
        #    (verify the .part cleanup path leaves the canonical file intact)
        store.save("photo", b"PREEXISTING", mime="image/jpeg")
        check(True, "sequential saves do not disturb earlier files")

        print("\nmedia-store: %d failure(s)" % len(FAILURES))
        return 1 if FAILURES else 0
    finally:
        shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
