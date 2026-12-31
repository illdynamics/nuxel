#!/usr/bin/env python3
"""SMOOTHAGEDDON: bounded, concurrent Gallery audio waveform cache."""
from __future__ import annotations

import concurrent.futures
import math
import os
from pathlib import Path
import struct
import sys
import tempfile
import threading
import time
import wave

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "services/nuxel-bridge/src"))
import pwa_store  # noqa: E402
from pwa_store import PwaStore  # noqa: E402

fails = []


def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  " + str(extra)))
    if not cond:
        fails.append(name)


def write_wav(path: Path, seconds: float = 0.25, rate: int = 8000, tone: float = 440.0) -> None:
    count = int(seconds * rate)
    frames = bytearray()
    for i in range(count):
        sample = int(0.55 * 32767 * math.sin(2.0 * math.pi * tone * i / rate))
        frames += struct.pack("<h", sample)
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes(frames)


class CountingStore(PwaStore):
    calls = 0
    lock = threading.Lock()

    def _storage_waveform_uncached(self, target, buckets):
        with type(self).lock:
            type(self).calls += 1
        time.sleep(0.05)
        return super()._storage_waveform_uncached(target, buckets)


with tempfile.TemporaryDirectory(prefix="nuxel-waveform-") as td:
    td = Path(td)
    media = td / "files" / "VoiceRecordings"
    media.mkdir(parents=True)
    wav = media / "memo.wav"
    write_wav(wav)

    old_entries = os.environ.get("NUXEL_WAVEFORM_CACHE_ENTRIES")
    os.environ["NUXEL_WAVEFORM_CACHE_ENTRIES"] = "2"
    pwa_store.clear_waveform_cache()
    store = PwaStore(root=str(td / "appdata"))
    store.files_root = td / "files"

    first = store.storage_waveform("/VoiceRecordings/memo.wav", 48)
    second = store.storage_waveform("/VoiceRecordings/memo.wav", 48)
    check("real PCM WAV decodes to bounded peak/RMS arrays",
          first.get("success") is True and first.get("buckets") == 48
          and len(first.get("peak", [])) == 48 and len(first.get("rms", [])) == 48
          and max(first.get("peak", [0])) > 0.5)
    check("second unchanged waveform request is served from in-process cache",
          first.get("cached") is False and second.get("cached") is True
          and second.get("peak") == first.get("peak") and second.get("rms") == first.get("rms"))
    first["peak"][0] = 99.0
    third = store.storage_waveform("/VoiceRecordings/memo.wav", 48)
    check("caller mutation cannot poison cached waveform arrays",
          third.get("peak", [99.0])[0] != 99.0)

    # Concurrent first requests coalesce into one decode for the same stat key.
    pwa_store.clear_waveform_cache()
    CountingStore.calls = 0
    cstore = CountingStore(root=str(td / "appdata-concurrent"))
    cstore.files_root = td / "files"
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(
            lambda _: cstore.storage_waveform("/VoiceRecordings/memo.wav", 48),
            range(8)))
    check("concurrent waveform requests all succeed",
          all(r.get("success") is True and len(r.get("peak", [])) == 48 for r in rows))
    check("concurrent waveform requests coalesce to one PCM decode",
          CountingStore.calls == 1, CountingStore.calls)
    check("exactly one concurrent response is the cache miss and the rest hit",
          sum(1 for r in rows if r.get("cached") is False) == 1
          and sum(1 for r in rows if r.get("cached") is True) == 7)

    # File size/mtime/inode invalidation is exact, without replaying stale peaks.
    write_wav(wav, seconds=0.50, tone=880.0)
    changed = store.storage_waveform("/VoiceRecordings/memo.wav", 48)
    check("changed WAV size invalidates the waveform cache",
          changed.get("success") is True and changed.get("cached") is False
          and changed.get("duration", 0) > first.get("duration", 0))

    # In-place replacement preserving size and mtime changes ctime: it must
    # still invalidate rather than return the old decoded waveform model.
    warm = store.storage_waveform("/VoiceRecordings/memo.wav", 48)
    check("post-change waveform request is cached", warm.get("cached") is True)
    before = wav.stat()
    write_wav(wav, seconds=0.50, tone=660.0)
    os.utime(wav, ns=(before.st_atime_ns, before.st_mtime_ns))
    after = wav.stat()
    rewritten = store.storage_waveform("/VoiceRecordings/memo.wav", 48)
    check("same-size/mtime in-place rewrite invalidates waveform cache via inode metadata",
          after.st_size == before.st_size and after.st_mtime_ns == before.st_mtime_ns
          and rewritten.get("success") is True and rewritten.get("cached") is False)

    # Entry bound evicts the oldest key; the cache remains bounded.
    pwa_store.clear_waveform_cache()
    paths = []
    for idx in range(3):
        p = media / ("bounded-%d.wav" % idx)
        write_wav(p, seconds=0.10, tone=220.0 + idx * 110.0)
        paths.append("/VoiceRecordings/" + p.name)
        store.storage_waveform(paths[-1], 32)
    check("waveform cache entry bound is enforced",
          len(pwa_store._WAVEFORM_CACHE) <= 2, len(pwa_store._WAVEFORM_CACHE))
    CountingStore.calls = 0
    reread = store.storage_waveform(paths[0], 32)
    check("oldest waveform cache entry was evicted under bound",
          reread.get("cached") is False, reread.get("cached"))

    # Malformed input returns a truthful failure and is not cached.
    pwa_store.clear_waveform_cache()
    bad = media / "broken.wav"
    bad.write_bytes(b"RIFF\x10\x00\x00\x00WAVEnot-a-valid-chunk")
    error = store.storage_waveform("/VoiceRecordings/broken.wav", 32)
    check("malformed WAV is rejected honestly and not cached",
          error.get("success") is False and error.get("error_code") in
          ("INVALID_WAV", "SHORT_WAV", "READ_ERROR")
          and len(pwa_store._WAVEFORM_CACHE) == 0, error)

    if old_entries is None:
        os.environ.pop("NUXEL_WAVEFORM_CACHE_ENTRIES", None)
    else:
        os.environ["NUXEL_WAVEFORM_CACHE_ENTRIES"] = old_entries

# Production privacy contract: HTTP waveform bytes are media-derived and must
# require the same bound Gallery identity as /storage/file and /thumbnail.
api = (ROOT / "services/nuxel-bridge/src/api.py").read_text()
route = api[api.index("elif path == '/api/v1/storage/waveform':"):
            ]
route = route[:route.index("elif path ==", 20)]
check("waveform HTTP route requires Gallery authorization before decoding",
      route.index("_authorize_gallery_media()") < route.index("storage_waveform("))

photos = (ROOT / "pwa/nuxel-apps/photos/js/photos.js").read_text()
check("Gallery audio thumbnails use authenticated bridgeFetch for waveform data",
      "bridgeFetch('/storage/waveform?buckets=80&path='" in photos)
check("Gallery audio thumbnails do not bypass auth with a direct waveform fetch",
      "http://127.0.0.1:8080/api/v1/storage/waveform" not in photos)

print("\n%d failing check(s)" % len(fails))
sys.exit(1 if fails else 0)
