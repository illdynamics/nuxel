#!/usr/bin/env python3
"""Reproducible offline cold/warm benchmark for Gallery cache production paths.

Builds a deterministic 12 MP JPEG and a 20 s 48 kHz stereo PCM WAV in a
temporary directory, then measures the real PwaStore thumbnail and waveform
cache code.  No private media, handset, GPU or audio playback is involved.
"""
from __future__ import annotations

import argparse
from array import array
import json
import math
import os
from pathlib import Path
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
import wave

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "services/nuxel-bridge/src"))
import media_store  # noqa: E402
import pwa_store  # noqa: E402
from pwa_store import PwaStore  # noqa: E402


def measure_ms(fn, reps: int) -> dict:
    samples = []
    for _ in range(reps):
        t0 = time.perf_counter_ns()
        value = fn()
        samples.append((time.perf_counter_ns() - t0) / 1_000_000.0)
        if value is False:
            raise RuntimeError("benchmarked operation returned failure")
    return {
        "reps": reps,
        "median_ms": round(statistics.median(samples), 4),
        "min_ms": round(min(samples), 4),
        "max_ms": round(max(samples), 4),
    }


def make_image(path: Path, width: int, height: int) -> None:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg is required for the reproducible still fixture")
    subprocess.run(
        [ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin",
         "-f", "lavfi", "-i", "testsrc2=size=%dx%d:rate=1" % (width, height),
         "-frames:v", "1", "-q:v", "2", "-y", str(path)],
        check=True, timeout=60,
    )


def make_wav(path: Path, seconds: float, rate: int, channels: int) -> None:
    count = int(seconds * rate)
    samples = array("h")
    for i in range(count):
        t = i / float(rate)
        left = int(0.50 * 32767 * math.sin(2.0 * math.pi * 440.0 * t))
        right = int(0.35 * 32767 * math.sin(2.0 * math.pi * 880.0 * t))
        samples.append(left)
        samples.append(right)
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(channels)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes(samples.tobytes())


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--width", type=int, default=4032)
    ap.add_argument("--height", type=int, default=3024)
    ap.add_argument("--audio-seconds", type=float, default=20.0)
    ap.add_argument("--sample-rate", type=int, default=48000)
    ap.add_argument("--cold-runs", type=int, default=5)
    ap.add_argument("--warm-reps", type=int, default=50)
    ap.add_argument("--out")
    args = ap.parse_args(argv)

    with tempfile.TemporaryDirectory(prefix="nuxel-cache-bench-") as td_raw:
        td = Path(td_raw)
        files = td / "files"
        (files / "Gallery").mkdir(parents=True)
        (files / "VoiceRecordings").mkdir(parents=True)
        image = files / "Gallery" / "fixture-12mp.jpg"
        wav = files / "VoiceRecordings" / "fixture-20s.wav"
        make_image(image, args.width, args.height)
        make_wav(wav, args.audio_seconds, args.sample_rate, 2)

        cold_still = []
        first_store = None
        first_still = None
        for i in range(args.cold_runs):
            os.environ["NUXEL_THUMBNAIL_DIR"] = str(td / ("thumbs-%d" % i))
            store = PwaStore(root=str(td / ("appdata-%d" % i)))
            store.files_root = files
            t0 = time.perf_counter_ns()
            out, mime = store.still_thumbnail_file("/Gallery/fixture-12mp.jpg")
            elapsed = (time.perf_counter_ns() - t0) / 1_000_000.0
            if mime != "image/jpeg" or not out.is_file():
                raise RuntimeError("still thumbnail cold run failed")
            cold_still.append(elapsed)
            first_store = store
            first_still = out

        warm_still = measure_ms(
            lambda: bool(first_store.still_thumbnail_file("/Gallery/fixture-12mp.jpg")[0].is_file()),
            args.warm_reps,
        )

        cold_wave = []
        first_wave = None
        for i in range(args.cold_runs):
            pwa_store.clear_waveform_cache()
            t0 = time.perf_counter_ns()
            doc = first_store.storage_waveform("/VoiceRecordings/fixture-20s.wav", 240)
            elapsed = (time.perf_counter_ns() - t0) / 1_000_000.0
            if not doc.get("success") or doc.get("cached") is not False:
                raise RuntimeError("waveform cold run failed")
            cold_wave.append(elapsed)
            first_wave = doc

        warm_wave = measure_ms(
            lambda: bool(first_store.storage_waveform(
                "/VoiceRecordings/fixture-20s.wav", 240).get("cached") is True),
            args.warm_reps,
        )

        # Camera/Gallery metadata hot path: after the initial list, lookup is
        # read-only and avoids both a full media-file read and index rewrite.
        media_root = td / "media"
        mstore = media_store.MediaStore(str(media_root))
        os.makedirs(mstore.photo_dir, exist_ok=True)
        os.makedirs(mstore.video_dir, exist_ok=True)
        shutil.copyfile(image, Path(mstore.photo_dir) / "lookup-fixture.jpg")
        sparse_video = Path(mstore.video_dir) / "lookup-64m.mp4"
        with sparse_video.open("wb") as fh:
            fh.truncate(64 * 1024 * 1024)
        mstore.list()  # reconcile/index once, as the Gallery list endpoint does
        lookup_stats = measure_ms(
            lambda: bool(mstore.lookup("lookup-64m.mp4")), 100)
        reconcile_stats = measure_ms(lambda: bool(mstore.list()), 20)

        result = {
            "schema": "nuxel.smoothageddon.cache-benchmark/1",
            "fixture": {
                "image_width": args.width,
                "image_height": args.height,
                "image_bytes": image.stat().st_size,
                "thumbnail_bytes": first_still.stat().st_size,
                "audio_seconds": args.audio_seconds,
                "sample_rate": args.sample_rate,
                "channels": 2,
                "wav_bytes": wav.stat().st_size,
                "waveform_buckets": 240,
            },
            "still_thumbnail": {
                "cold_runs_ms": [round(x, 4) for x in cold_still],
                "cold_median_ms": round(statistics.median(cold_still), 4),
                "warm": warm_still,
                "median_speedup": round(
                    statistics.median(cold_still) / max(warm_still["median_ms"], 1e-9), 2
                ),
            },
            "audio_waveform": {
                "cold_runs_ms": [round(x, 4) for x in cold_wave],
                "cold_median_ms": round(statistics.median(cold_wave), 4),
                "warm": warm_wave,
                "median_speedup": round(
                    statistics.median(cold_wave) / max(warm_wave["median_ms"], 1e-9), 2
                ),
            },
            "media_metadata_lookup": {
                "sparse_video_bytes_not_read": sparse_video.stat().st_size,
                "lookup": lookup_stats,
                "legacy_reconcile_plus_index_write": reconcile_stats,
                "median_speedup": round(
                    reconcile_stats["median_ms"] / max(lookup_stats["median_ms"], 1e-9), 2
                ),
            },
            "notes": [
                "Measured on host Fedora 43 x86_64 with the real production PwaStore code.",
                "Fixture generated deterministically with ffmpeg testsrc2 and PCM samples.",
                "Not a handset, Mali GPU or Gallery scroll benchmark.",
            ],
        }
        encoded = json.dumps(result, indent=2, sort_keys=True) + "\n"
        if args.out:
            out_path = Path(args.out)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(encoded)
        sys.stdout.write(encoded)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
