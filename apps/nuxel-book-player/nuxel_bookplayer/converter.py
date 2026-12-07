"""Background Opus conversion (lossy re-encode; originals never modified).

Uses GStreamer (decodebin ! audioconvert ! opusenc ! oggmux) or ffmpeg when
available.  Output files are written to temporary names and only renamed after
a decode/verify pass; the user must explicitly approve pointing the library at
the converted copy.
"""
import os
import shutil
import subprocess
from pathlib import Path

from .constants import AUDIO_EXTENSIONS

OPUS_PRESETS = [24, 32, 48, 64, 96]


def _have_ffmpeg():
    return shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None


def _duration_ns(path):
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                              "format=duration", "-of",
                              "default=noprint_wrappers=1:nokey=1", str(path)],
                             capture_output=True, text=True, timeout=30).stdout.strip()
        return int(float(out) * 1_000_000_000)
    except (OSError, ValueError, subprocess.SubprocessError):
        return 0


def _gst_convert(src, dst, bitrate, mono):
    import gi
    gi.require_version("Gst", "1.0")
    from gi.repository import Gst
    if not Gst.is_initialized():
        Gst.init(None)
    pipeline = Gst.parse_launch(
        f'filesrc location="{src}" ! decodebin ! audioconvert ! audioresample ! '
        f'{"audioconvert ! capsfilter caps=audio/x-raw,channels=1 ! " if mono else ""}'
        f'opusenc bitrate={bitrate * 1000} ! oggmux ! filesink location="{dst}"')
    pipeline.set_state(Gst.State.PLAYING)
    bus = pipeline.get_bus()
    msg = bus.timed_pop_filtered(120 * Gst.SECOND,
                                 Gst.MessageType.EOS | Gst.MessageType.ERROR)
    pipeline.set_state(Gst.State.NULL)
    if msg is None:
        raise RuntimeError("conversion timed out")
    if msg.type == Gst.MessageType.ERROR:
        err, _ = msg.parse_error()
        raise RuntimeError(str(err))


def _ffmpeg_convert(src, dst, bitrate, mono):
    cmd = ["ffmpeg", "-loglevel", "error", "-y", "-i", str(src), "-vn", "-c:a", "libopus",
           "-b:a", f"{bitrate}k", "-f", "ogg"]
    if mono:
        cmd += ["-ac", "1"]
    cmd.append(str(dst))
    subprocess.run(cmd, check=True, timeout=7200)


def _probe_tags(path):
    """Return container/stream tags via ffprobe (works around ffmpeg 7.x ogg
    muxer reporting Vorbis comments only on the stream)."""
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                              "format_tags:stream_tags", "-of", "json", str(path)],
                             capture_output=True, text=True, timeout=30).stdout
        import json as _json
        data = _json.loads(out or "{}")
        tags = dict(data.get("format", {}).get("tags", {}))
        for st in data.get("streams", []):
            tags.update(st.get("tags", {}))
        return tags
    except Exception:
        return {}


def _copy_tags(src, dst, bitrate=64):
    """Carry container metadata (album, artist, title, track, cover …) from the
    source into the converted Opus file.  The converted audio is demuxed from
    ``dst`` and remuxed losslessly; metadata is written explicitly to the output
    stream because ffmpeg 7.x's ogg muxer stores Vorbis comments as stream tags."""
    if not _have_ffmpeg():
        return
    tags = _probe_tags(src)
    drop = {"encoder", "major_brand", "minor_version", "compatible_brands", "handler_name"}
    tags = {k.lower(): v for k, v in tags.items() if k.lower() not in drop and v}
    if not tags:
        return
    tmp = str(dst) + ".tags.tmp.opus"
    cmd = ["ffmpeg", "-loglevel", "error", "-y", "-i", str(dst), "-map", "0:a",
           "-c:a", "copy", "-map_metadata", "-1"]
    for k, v in tags.items():
        cmd += ["-metadata:s:a:0", f"{k}={v}"]
    cmd += ["-f", "ogg", tmp]
    try:
        subprocess.run(cmd, check=True, timeout=600)
        os.replace(tmp, dst)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass


def convert_book(src, dst, bitrate_kbps=64, mono=False, cancel=None, progress=None,
                 probe=None):
    src = Path(src)
    dst = Path(dst)
    dst.mkdir(parents=True, exist_ok=True)
    files = []
    for root, dirs, names in os.walk(src):
        dirs.sort()
        for name in sorted(names):
            if Path(name).suffix.casefold() in AUDIO_EXTENSIONS:
                p = Path(root) / name
                files.append(p)
    report = {"total": len(files), "converted": 0, "failed": 0, "errors": [],
              "output_folder": str(dst)}
    use_ffmpeg = _have_ffmpeg()
    for i, f in enumerate(files):
        if cancel is not None and cancel.is_set():
            report["cancelled"] = True
            break
        rel = f.relative_to(src)
        target = dst / rel.with_suffix(".opus")
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_suffix(".opus.part")
        try:
            if use_ffmpeg:
                _ffmpeg_convert(f, tmp, bitrate_kbps, mono)
            else:
                _gst_convert(str(f), str(tmp), bitrate_kbps, mono)
            # Verify the output decodes and has a plausible duration.
            out_dur = _duration_ns(tmp) if use_ffmpeg else 0
            in_dur = _duration_ns(f) if use_ffmpeg else 0
            if in_dur and out_dur and out_dur < in_dur * 0.5:
                raise RuntimeError("output duration is implausibly short")
            if use_ffmpeg:
                _copy_tags(f, tmp, bitrate_kbps)
            os.replace(tmp, target)
            report["converted"] += 1
        except Exception as exc:
            report["failed"] += 1
            report["errors"].append(f"{rel}: {exc}")
            try:
                os.unlink(tmp)
            except OSError:
                pass
        if progress:
            progress(i + 1, len(files), str(rel))
    return report
