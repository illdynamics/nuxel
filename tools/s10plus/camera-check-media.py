#!/usr/bin/env python3
"""Check a short, local photo and A/V test pair. This cannot attest source or lip sync."""
import argparse
import array
import hashlib
import json
import math
from pathlib import Path
import statistics
import subprocess
import sys

PIXELS = 64 * 48


def require(ok, message):
    if not ok:
        raise ValueError(message)


def run(*args):
    return subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          timeout=180, check=True).stdout


def decode(path, *args):
    return run('ffmpeg', '-v', 'error', '-nostdin', '-xerror', '-protocol_whitelist', 'file',
               '-i', str(path), *args, 'pipe:1')


def frames(path):
    pixels = decode(path, '-map', '0:v:0', '-vf', 'scale=64:48,format=gray',
                    '-fps_mode', 'passthrough', '-f', 'rawvideo')
    require(pixels and not len(pixels) % PIXELS, 'invalid image decode')
    return [pixels[i:i+PIXELS] for i in range(0, len(pixels), PIXELS)]


def probe(path):
    require(path.is_file() and 0 < path.stat().st_size <= 512 * 1024**2, 'missing or oversized file')
    doc = json.loads(run('ffprobe', '-v', 'error', '-protocol_whitelist', 'file',
                         '-show_entries', 'stream=index,codec_type,codec_name,width,height,sample_rate:'
                         'frame=stream_index,best_effort_timestamp_time,duration_time,pkt_duration_time',
                         '-read_intervals', '%+121', '-of', 'json', str(path)))
    with path.open('rb') as src:
        sha = hashlib.file_digest(src, 'sha256').hexdigest()
    return doc, sha


def timeline(doc, kind):
    matches = [s for s in doc['streams'] if s['codec_type'] == kind]
    require(len(matches) == 1, f'expected exactly one {kind} stream')
    track = matches[0]
    decoded = [f for f in doc['frames'] if f['stream_index'] == track['index']]
    pts = [float(f['best_effort_timestamp_time']) for f in decoded]
    require(len(pts) >= 2 and all(math.isfinite(t) for t in pts), f'missing {kind} timestamps')
    gaps = [b-a for a, b in zip(pts, pts[1:])]
    require(min(gaps) > 0 and max(gaps) <= 0.5, f'{kind} timestamps stalled or non-monotonic')
    duration = float(decoded[-1].get('duration_time') or decoded[-1].get('pkt_duration_time') or 0)
    end = pts[-1] + (duration or statistics.median(gaps))
    require(0 < end - pts[0] <= 120, 'use a short clip of at most 120 seconds')
    return dict(codec=track['codec_name'], start=pts[0], end=end, count=len(pts),
                duration=end-pts[0], largest_gap=max(gaps))


def check(photo, video, minimum=30):
    still, photo_sha = probe(photo)
    require(len(still['streams']) == 1 and still['streams'][0]['codec_name'] in
            ('mjpeg', 'png', 'webp'), 'expected JPEG, PNG or WebP')
    images = frames(photo)
    require(len(images) == 1 and statistics.pstdev(images[0]) > 4, 'empty or flat photo')
    doc, video_sha = probe(video)
    v, a = timeline(doc, 'video'), timeline(doc, 'audio')
    require(min(a['duration'], v['duration']) >= minimum, 'clip too short')
    for key in ('start', 'end'):
        require(abs(a[key]-v[key]) <= .15, f'audio/video {key} offset over 150 ms')
    images = frames(video)
    require(len(images) == v['count'], 'video decode count mismatch')
    require(v['count'] / v['duration'] >= 10, 'too few decoded frames')
    # A moving chart must change substantially, above sensor noise.
    changes = [sum(abs(x-y) for x, y in zip(images[0], image)) / PIXELS
               for image in images[1::max(1, len(images)//60)]]
    require(max(changes) >= 5, 'frozen clip or insufficient chart motion')
    pcm = array.array('h', decode(video, '-map', '0:a:0', '-ac', '1', '-ar', '8000', '-f', 's16le'))
    if sys.byteorder == 'big':
        pcm.byteswap()
    require(abs(len(pcm)/8000 - a['duration']) <= .15, 'audio decode duration mismatch')
    rms = statistics.pstdev(pcm)
    require(rms > 32, 'silent or near-silent audio')
    clipping = sum(abs(x) >= 32760 for x in pcm) / len(pcm)
    require(clipping < .01, 'excessive audio clipping')
    return {'file_checks': 'pass', 'photo_sha256': photo_sha, 'video_sha256': video_sha,
            'photo': still['streams'][0], 'video': v, 'audio': a, 'max_luma_delta': max(changes),
            'audio_ac_dbfs': 20*math.log10(rms/32768), 'clipped_fraction': clipping,
            'manual_checks_required': ['source and lens', 'orientation and color', 'motion',
                                       'spoken phrase and clap sync', 'gallery playback']}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('photo', type=Path)
    parser.add_argument('video', type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(check(args.photo.resolve(), args.video.resolve()), indent=2))
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        sys.exit(f'media check failed: {exc}')
