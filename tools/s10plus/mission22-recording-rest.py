#!/usr/bin/env python3
"""Physical CameraPWA REST recording gate without playback or test sounds.

Run as root on beyond2lte. The bridge enforces the real camera and microphone
permissions; this tool only observes its finalized capture and records compact
JSONL evidence outside Git. It stops its own recording on every handled error.
"""
import argparse
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
from urllib import error, request

API = "http://127.0.0.1:8080/api/v1"
SECRET = Path("/etc/nuxel/keyring-launcher.secret")
MEDIA = Path("/var/lib/nuxel/media/videos/Nuxel Camera")
BOOT = Path("/proc/sys/kernel/random/boot_id")
MODEL = Path("/proc/device-tree/model")
APP = "org.nuxel.CameraPWA"


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def append(path, record):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a") as stream:
        stream.write(json.dumps(record, sort_keys=True) + "\n")
        stream.flush()
        os.fsync(stream.fileno())


def post(path, body, headers=None):
    payload = json.dumps(body).encode()
    req = request.Request(API + path, data=payload, method="POST",
                          headers={"Content-Type": "application/json", **(headers or {})})
    try:
        with request.urlopen(req, timeout=35) as response:
            return json.load(response)
    except error.HTTPError as exc:
        raise RuntimeError(f"REST {path} HTTP {exc.code}: {exc.read(300)!r}") from exc


def run(argv, timeout):
    result = subprocess.run(argv, capture_output=True, text=True, timeout=timeout, check=False)
    if result.returncode:
        raise RuntimeError(f"{argv[0]} rc={result.returncode}: {result.stderr[-300:]}")
    return result.stdout


def probe(path):
    data = json.loads(run(["ffprobe", "-v", "error", "-count_packets", "-show_streams",
                           "-show_format", "-of", "json", str(path)], 90))
    video = next((s for s in data["streams"] if s["codec_type"] == "video"), None)
    audio = next((s for s in data["streams"] if s["codec_type"] == "audio"), None)
    if not video or not audio:
        raise RuntimeError("finalized clip lacks video or microphone audio stream")
    pts_text = run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                    "-show_entries", "packet=pts_time", "-of", "csv=p=0", str(path)], 90)
    pts = [float(line) for line in pts_text.splitlines() if line and line != "N/A"]
    if len(pts) < 2 or any(b <= a for a, b in zip(pts, pts[1:])):
        raise RuntimeError("video PTS missing, duplicated or nonmonotonic")
    seconds = float(data["format"]["duration"])
    actual_fps = (len(pts) - 1) / (pts[-1] - pts[0])
    try:
        declared_fps = float(Fraction(video.get("avg_frame_rate", "0/1")))
    except (ValueError, ZeroDivisionError):
        declared_fps = 0.0
    return {"codec": video["codec_name"], "width": video["width"],
            "height": video["height"], "packets": len(pts),
            "actual_packet_fps": round(actual_fps, 3),
            "declared_fps": round(declared_fps, 3),
            "largest_pts_gap_s": round(max(b - a for a, b in zip(pts, pts[1:])), 3),
            "duration_s": round(seconds, 3), "audio_codec": audio["codec_name"],
            "audio_rate": int(audio["sample_rate"]), "audio_channels": audio["channels"],
            "audio_packets": int(audio.get("nb_read_packets", 0))}


def decoded_uniqueness(path, duration, expected_packets):
    # Decode every frame of short/60 s clips. Sample both ends of a 600 s
    # clip while packet PTS is checked across its full duration.
    commands = []
    if duration <= 70:
        commands.append(["ffmpeg", "-v", "error", "-i", str(path), "-map", "0:v:0",
                         "-vsync", "0", "-f", "framemd5", "-"])
    else:
        commands.append(["ffmpeg", "-v", "error", "-i", str(path), "-map", "0:v:0",
                         "-vsync", "0", "-frames:v", "64", "-f", "framemd5", "-"])
        commands.append(["ffmpeg", "-v", "error", "-sseof", "-3", "-i", str(path),
                         "-map", "0:v:0", "-vsync", "0", "-frames:v", "64", "-f", "framemd5", "-"])
    hashes = []
    for cmd in commands:
        output = run(cmd, 240)
        hashes.extend(line.rsplit(",", 1)[-1].strip() for line in output.splitlines()
                      if line and not line.startswith("#"))
    if not hashes or len(set(hashes)) != len(hashes):
        raise RuntimeError("decoded-frame sample contains duplicate or missing frames")
    if duration <= 70 and len(hashes) != expected_packets:
        raise RuntimeError(f"decoded {len(hashes)} frames from {expected_packets} video packets")
    return len(hashes)


def microphone_level(path):
    result = subprocess.run(["ffmpeg", "-v", "info", "-i", str(path), "-map", "0:a:0",
                             "-af", "volumedetect", "-f", "null", "-"],
                            capture_output=True, text=True, timeout=120, check=False)
    if result.returncode:
        raise RuntimeError("microphone stream failed to decode: " + result.stderr[-300:])
    match = re.search(r"max_volume:\s*(-?[\d.]+) dB", result.stderr)
    if not match or float(match.group(1)) <= -100:
        raise RuntimeError("microphone audio has no measurable physical signal")
    return float(match.group(1))


def thermal_readings():
    values = {}
    for path in Path("/sys/class/thermal").glob("thermal_zone*/temp"):
        try:
            value = float(path.read_text().strip())
            name = (path.parent / "type").read_text().strip()
        except (OSError, ValueError):
            continue
        celsius = value / 1000 if value > 1000 else value
        trip = path.parent / "trip_point_2_temp"
        try:
            second_trip = float(trip.read_text().strip()) / 1000
            guard = min(80.0, second_trip - 3.0)
        except (OSError, ValueError):
            guard = 75.0
        values[name] = (celsius, guard)
    return values


def thermal_guard(peaks):
    readings = thermal_readings()
    if not readings:
        raise RuntimeError("thermal readings unavailable")
    for name, (value, guard) in readings.items():
        peaks[name] = max(peaks.get(name, value), value)
        if value >= guard:
            raise RuntimeError(f"thermal {name} {value:.1f} C reached guard {guard:.1f} C")


def wait_cool(boot):
    # Give every lifecycle cycle the same safe starting thermal state. This
    # waits for the real sensor readings; it never changes kernel trip points.
    deadline = time.monotonic() + 600
    while True:
        if BOOT.read_text().strip() != boot:
            raise RuntimeError("boot ID changed between recording cycles")
        readings = thermal_readings()
        if any(name not in readings for name in ("BIG", "MID", "LITTLE")):
            raise RuntimeError("CPU thermal readings unavailable")
        hottest = max(readings[name][0] for name in ("BIG", "MID", "LITTLE"))
        if hottest < 45:
            return
        if time.monotonic() >= deadline:
            raise RuntimeError(f"CPU did not cool below 45 C; hottest {hottest:.1f} C")
        time.sleep(5)


def one(token, seconds, cycle, evidence):
    boot = BOOT.read_text().strip()
    free = shutil.disk_usage(MEDIA).free
    # VP8 target is 4 Mbps plus 128 kbps Opus; retain a large safety margin.
    required = int(seconds * 4_128_000 / 8 * 1.25) + 128 * 1024 * 1024
    if free < required:
        raise RuntimeError(f"insufficient media space: {free} free, {required} required")
    peaks = {}
    thermal_guard(peaks)
    headers = {"Authorization": "Bearer " + token}
    started = post("/camera/record/start", {}, headers)
    rec_id = started.get("recording_id", "")
    if not started.get("success") or not re.fullmatch(r"[0-9a-f]{32}", rec_id):
        raise RuntimeError("recording start failed: " + repr(started))
    stopped = None
    part_sizes = []
    try:
        deadline = time.monotonic() + seconds + 4
        while time.monotonic() < deadline:
            time.sleep(1)
            parts = list(MEDIA.glob("*" + rec_id[:10] + ".webm.part"))
            part_sizes.append(parts[0].stat().st_size if len(parts) == 1 else 0)
            if shutil.disk_usage(MEDIA).free < 128 * 1024 * 1024:
                raise RuntimeError("media free space fell below 128 MiB")
            thermal_guard(peaks)
            if BOOT.read_text().strip() != boot:
                raise RuntimeError("boot ID changed during recording")
    finally:
        stopped = post("/camera/record/stop", {"recording_id": rec_id}, headers)
    capture = stopped.get("capture") or {}
    final = Path(capture.get("path", ""))
    if (not stopped.get("success") or stopped.get("state") != "completed" or
            final.parent != MEDIA or final.suffix != ".webm" or not final.is_file()):
        raise RuntimeError("recording did not publish a WebM clip: " + repr(stopped))
    if len(part_sizes) < 3 or max(part_sizes[2:]) <= part_sizes[0]:
        raise RuntimeError("recording staging file did not grow")
    info = probe(final)
    if (info["codec"] != "vp8" or {info["width"], info["height"]} != {1080, 1920} or
            info["audio_codec"] != "opus" or info["audio_rate"] != 48000 or
            info["audio_channels"] != 2 or info["audio_packets"] < 2 or
            info["duration_s"] < seconds or info["actual_packet_fps"] < 27 or
            not 27 <= info["declared_fps"] <= 31):
        raise RuntimeError("finalized stream contract failed: " + repr(info))
    info["unique_decoded_sample"] = decoded_uniqueness(final, seconds, info["packets"])
    info["mic_max_db"] = microphone_level(final)
    info.update({"mode": "CameraPWA REST", "gate": "recording", "cycle": cycle,
                 "requested_seconds": seconds, "pass": True, "boot_id": boot,
                 "isp_sha256": sha("/usr/libexec/nuxel/nuxel-isp"),
                 "bridge_api_sha256": sha("/usr/lib/nuxel/nuxel-bridge/api.py"),
                 "helper_sha256": sha("/usr/libexec/nuxel/nuxel-camera-preview-stream.py"),
                 "clip": final.name, "clip_sha256": sha(final), "bytes": final.stat().st_size,
                 "thermal_peak_c": {name: round(value, 1) for name, value in peaks.items()},
                 "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
    append(evidence, info)
    print(json.dumps({k: info[k] for k in ("cycle", "requested_seconds", "duration_s",
          "packets", "actual_packet_fps", "unique_decoded_sample", "mic_max_db", "pass")}), flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cycles", type=int, default=1)
    ap.add_argument("--seconds", type=int, required=True)
    ap.add_argument("--evidence", type=Path, required=True)
    args = ap.parse_args()
    if os.geteuid() != 0 or b"BEYOND2LTE" not in MODEL.read_bytes().upper():
        ap.error("root on beyond2lte required")
    if not 1 <= args.cycles <= 10 or not 1 <= args.seconds <= 600:
        ap.error("bounded gate requires 1-10 cycles and 1-600 seconds")
    token = post("/auth/app-token", {"app_id": APP},
                 {"X-Nuxel-Launcher-Secret": SECRET.read_text().strip()}).get("token", "")
    if not token:
        raise RuntimeError("CameraPWA app token unavailable")
    boot = BOOT.read_text().strip()
    for cycle in range(1, args.cycles + 1):
        try:
            wait_cool(boot)
            one(token, args.seconds, cycle, args.evidence)
        except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
            append(args.evidence, {"mode": "CameraPWA REST", "gate": "recording",
                                   "cycle": cycle, "requested_seconds": args.seconds,
                                   "pass": False, "boot_id": BOOT.read_text().strip(),
                                   "reason": str(exc)[:500],
                                   "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
            raise
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
        print("FAIL:", exc, file=sys.stderr)
        sys.exit(1)
