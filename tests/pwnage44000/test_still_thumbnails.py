#!/usr/bin/env python3
"""SMOOTHAGEDDEDDON: bounded still-image thumbnails for the Gallery grid.

A Gallery cell is ~100 CSS px.  Requesting the full-resolution photo for every
cell decodes a 12 MP JPEG per cell (~48 MiB RGBA) and forces the compositor to
downscale it again (CPU image decode + GPU texture upload + repeated
compositing).  The bridge now serves a cached 320px JPEG for stills through
the same `/api/v1/storage/thumbnail` and `/api/v1/gallery/camera-thumbnail`
endpoints already used for video posters.

The existing video-thumbnail contract must not change: `storage_thumbnail()`
still reports a still as `thumbnail: False` (photos are not decoded by the
video helper).  This suite covers the separate still path.
"""
import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'services/nuxel-bridge/src'))
from pwa_store import PwaStore  # noqa: E402

fails = []


def check(name, cond, extra=''):
    print(('PASS ' if cond else 'FAIL ') + name + ('' if cond else '  ' + str(extra)))
    if not cond:
        fails.append(name)


def _size(path):
    """Read a JPEG's pixel size without Pillow (header parse)."""
    data = Path(path).read_bytes()
    i = 2
    while i + 9 < len(data):
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        if marker in (0xC0, 0xC1, 0xC2):
            h = (data[i + 5] << 8) | data[i + 6]
            w = (data[i + 7] << 8) | data[i + 8]
            return w, h
        if marker in (0xD8, 0xD9):
            i += 2
            continue
        seglen = (data[i + 2] << 8) | data[i + 3]
        i += 2 + seglen
    return None


ffmpeg = shutil.which('ffmpeg')
if not ffmpeg:
    print('SKIP no host ffmpeg to synthesise a real still; static checks only')
else:
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        media = td / 'files' / 'Gallery'
        media.mkdir(parents=True)
        # 1600x1200 PNG via ffmpeg testsrc; the real decoder must downscale it.
        big = media / 'shot.png'
        rc = os.system(
            '%s -hide_banner -loglevel error -f lavfi -i testsrc=size=1600x1200 '
            '-frames:v 1 -y %s' % (shutil.quote(ffmpeg) if hasattr(shutil, 'quote') else ffmpeg, big))
        check('synthetic full-res still created', rc == 0 and big.is_file() and big.stat().st_size > 0)
        os.environ['NUXEL_THUMBNAIL_DIR'] = str(td / 'thumbs')
        store = PwaStore(root=str(td / 'appdata'))
        store.files_root = td / 'files'

        # Contract preserved: the video helper does not decode stills.
        vid_view = store.storage_thumbnail('/Gallery/shot.png')
        check('still is NOT decoded by the video thumbnail helper',
              vid_view['success'] is True and vid_view['thumbnail'] is False)

        # New still path returns a bounded, cached 320px JPEG.
        out, mime = store.still_thumbnail_file('/Gallery/shot.png')
        check('still_thumbnail_file returns image/jpeg', mime == 'image/jpeg')
        check('still thumbnail is a bounded JPEG written under the cache root',
              out.is_file() and out.stat().st_size > 0 and out.name.endswith('.still.jpg'))
        dims = _size(out)
        check('still thumbnail is downscaled to 320px wide (not full-res)',
              dims is not None and dims[0] == 320 and dims[1] <= 1200, dims)
        mtime = out.stat().st_mtime_ns
        out2, mime2 = store.still_thumbnail_file('/Gallery/shot.png')
        check('second still request is served from cache (same file)',
              out2 == out and mime2 == 'image/jpeg' and out.stat().st_mtime_ns == mtime)

        # A changed source invalidates the still cache key.
        big.write_bytes(big.read_bytes() + b'\x00')
        out3, _ = store.still_thumbnail_file('/Gallery/shot.png')
        check('changed source invalidates the still cache key', out3 != out)

        # Still path refuses video; traversal and symlink escapes stay refused.
        clip = media / 'clip.mp4'
        clip.write_bytes(b'\x00\x00\x00\x18ftypmp42' + b'v' * 100)
        try:
            store.still_thumbnail_file('/Gallery/clip.mp4')
            check('still path refuses a video', False)
        except Exception:
            check('still path refuses a video', True)
        secret = td / 'secret.png'
        secret.write_bytes(big.read_bytes())
        (media / 'escape.png').symlink_to(secret)
        try:
            store.still_thumbnail_file('/Gallery/escape.png')
            check('still path rejects a symlink escape', False)
        except Exception:
            check('still path rejects a symlink escape', True)
        try:
            store.still_thumbnail_file('../../etc/passwd')
            check('still path rejects traversal', False)
        except Exception:
            check('still path rejects traversal', True)

        # No decoder installed: HTTP layer gets an honest source fallback only
        # when allow_source is set, and a hard failure otherwise.
        os.environ['PATH'] = '/nonexistent'
        os.environ['NUXEL_THUMBNAIL_DIR'] = str(td / 'thumbs-none')
        store2 = PwaStore(root=str(td / 'appdata2'))
        store2.files_root = td / 'files'
        check('no decoder available', not store2._decoder_available('ffmpeg')
              and not store2._decoder_available('gst-launch-1.0'))
        fb, fbmime = store2.still_thumbnail_file('/Gallery/shot.png', allow_source=True)
        check('allow_source falls back to the verified original still',
              fb.resolve() == big.resolve() and fbmime == 'image/png')
        try:
            store2.still_thumbnail_file('/Gallery/shot.png')
            check('without allow_source a missing decoder raises', False)
        except Exception:
            check('without allow_source a missing decoder raises', True)

# Static contract: the grid requests the bounded thumbnail, and the API routes
# stills to the still path before any full-file read.
photos = (ROOT / 'pwa/nuxel-apps/photos/js/photos.js').read_text()
tile = photos[photos.index('function thumbEl(item)'):photos.index('function mediaUrl(item)')]
check('Gallery grid requests bounded still thumbnails (not full-res)',
      'loadImage(photo, item, true)' in tile)
check('Gallery grid keeps a full-file fallback listener',
      'loadImage(photo, item, false)' in tile)
check('camera-store stills also use the bounded camera thumbnail endpoint',
      'camera-thumbnail' in tile)
api = (ROOT / 'services/nuxel-bridge/src/api.py').read_text()
seg = api[api.index('def _send_storage_thumbnail'):]
seg = seg[:seg.index('\n    def ', 10)]
check('storage thumbnail API routes stills to still_thumbnail_file',
      'still_thumbnail_file(path, allow_source=True)' in seg)

print('\n%d failing check(s)' % len(fails))
sys.exit(1 if fails else 0)
