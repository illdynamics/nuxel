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
import concurrent.futures
import os
import shutil
import stat
import struct
import sys
import tempfile
import threading
import time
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


def _add_exif_orientation(path, orientation=6):
    """Insert a minimal EXIF APP1 Orientation tag (6 = rotate 90 CW)."""
    raw = Path(path).read_bytes()
    tiff = b"II*\x00" + struct.pack("<I", 8)
    ifd = (struct.pack("<H", 1)
           + struct.pack("<HHI4s", 0x0112, 3, 1,
                         struct.pack("<HH", orientation, 0))
           + struct.pack("<I", 0))
    exif = b"Exif\x00\x00" + tiff + ifd
    app1 = b"\xff\xe1" + struct.pack(">H", len(exif) + 2) + exif
    Path(path).write_bytes(raw[:2] + app1 + raw[2:])


ffmpeg = shutil.which('ffmpeg')
if not ffmpeg:
    print('SKIP no host ffmpeg to synthesise a real still; static checks only')
else:
    with tempfile.TemporaryDirectory() as td:
        td = Path(td).resolve()  # Match thumbnail_root through symlinked temp directories.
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

        # A truncated/corrupt cache file (SOI but no EOI) must be discarded
        # and regenerated, never served as a valid tile.
        out.write_bytes(b'\xff\xd8truncated-cache')
        repaired, repaired_mime = store.still_thumbnail_file('/Gallery/shot.png')
        repaired_bytes = repaired.read_bytes()
        check('corrupt/truncated cached JPEG is regenerated',
              repaired == out and repaired_mime == 'image/jpeg'
              and repaired_bytes[:2] == b'\xff\xd8'
              and repaired_bytes[-2:] == b'\xff\xd9')

        # A changed source invalidates the still cache key.
        big.write_bytes(big.read_bytes() + b'\x00')
        out3, _ = store.still_thumbnail_file('/Gallery/shot.png')
        check('changed source invalidates the still cache key', out3 != out)

        # Atomic replacement with identical size and restored mtime must still
        # invalidate: inode/ctime are part of the cache identity.
        keep_stat = big.stat()
        replacement = media / '.replacement.png'
        shutil.copyfile(big, replacement)
        os.utime(replacement, ns=(keep_stat.st_atime_ns, keep_stat.st_mtime_ns))
        check('replacement fixture preserves size and mtime',
              replacement.stat().st_size == keep_stat.st_size
              and replacement.stat().st_mtime_ns == keep_stat.st_mtime_ns)
        old_key = store._thumbnail_key(big, tag='still')
        os.replace(replacement, big)
        os.utime(big, ns=(keep_stat.st_atime_ns, keep_stat.st_mtime_ns))
        new_key = store._thumbnail_key(big, tag='still')
        out4, _ = store.still_thumbnail_file('/Gallery/shot.png')
        check('atomic file replacement preserving size/mtime invalidates thumbnail cache',
              new_key != old_key and out4 != out3 and out4.is_file())

        # Deleting a cached source must never serve its stale cached tile.
        deleted = media / 'deleted.png'
        shutil.copyfile(big, deleted)
        cached_del, _ = store.still_thumbnail_file('/Gallery/deleted.png')
        deleted.unlink()
        try:
            store.still_thumbnail_file('/Gallery/deleted.png')
            check('deleted source never serves its stale thumbnail', False)
        except Exception:
            check('deleted source never serves its stale thumbnail', cached_del.is_file())

        # Unsupported media is refused before any decoder/cache operation.
        (media / 'notes.txt').write_text('not media')
        try:
            store.still_thumbnail_file('/Gallery/notes.txt')
            check('unsupported media type is refused', False)
        except Exception:
            check('unsupported media type is refused', True)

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

        # Cache files are private (0600) in 0700 directories: thumbnails are
        # media pixels, not world-readable scratch data.  API routing must still
        # require the Gallery app identity before any byte is returned.
        check('still cache file mode is 0600',
              stat.S_IMODE(out.stat().st_mode) == 0o600,
              oct(stat.S_IMODE(out.stat().st_mode)))
        check('still cache directory mode is 0700',
              stat.S_IMODE((td / 'thumbs').stat().st_mode) == 0o700,
              oct(stat.S_IMODE((td / 'thumbs').stat().st_mode)))

        # Concurrent requests for the same key must coalesce to one decode and
        # never share a fixed PID temp path.
        concurrent_image = media / 'concurrent.png'
        shutil.copyfile(big, concurrent_image)

        class CountingStore(PwaStore):
            calls = 0
            calls_lock = threading.Lock()

            def _generate_still_thumbnail(self, target, out):
                with self.calls_lock:
                    type(self).calls += 1
                time.sleep(0.05)
                return super()._generate_still_thumbnail(target, out)

        os.environ['NUXEL_THUMBNAIL_DIR'] = str(td / 'thumbs-concurrent')
        os.environ.pop('NUXEL_THUMBNAIL_MAX_BYTES', None)
        os.environ.pop('NUXEL_THUMBNAIL_MAX_ENTRIES', None)
        cstore = CountingStore(root=str(td / 'appdata-concurrent'))
        cstore.files_root = td / 'files'
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(
                lambda _: cstore.still_thumbnail_file('/Gallery/concurrent.png'),
                range(8)))
        check('concurrent still requests all return the same valid cache file',
              all(r[0] == results[0][0] and r[1] == 'image/jpeg' for r in results)
              and results[0][0].is_file() and _size(results[0][0]) is not None)
        check('concurrent still requests coalesce to one decoder invocation',
              CountingStore.calls == 1, CountingStore.calls)
        check('no temporary decode files remain after concurrent requests',
              not [p for p in (td / 'thumbs-concurrent').rglob('*')
                   if p.is_file() and 'tmp-' in p.name])

        # Cache bounds: entry-count cap and byte cap evict oldest disposable
        # entries but never evict the just-written file.
        bounds_root = td / 'thumbs-bounds'
        os.environ['NUXEL_THUMBNAIL_DIR'] = str(bounds_root)
        os.environ['NUXEL_THUMBNAIL_MAX_ENTRIES'] = '2'
        os.environ.pop('NUXEL_THUMBNAIL_MAX_BYTES', None)
        bstore = PwaStore(root=str(td / 'appdata-bounds'))
        bstore.files_root = td / 'files'
        bounded_paths = []
        for i in range(3):
            name = media / ('bounded-%d.png' % i)
            shutil.copyfile(big, name)
            bounded_paths.append(bstore.still_thumbnail_file('/Gallery/' + name.name)[0])
            time.sleep(0.01)
        cache_files = sorted(bounds_root.rglob('*.still.jpg'))
        check('thumbnail entry bound caps cached stills at 2',
              len(cache_files) <= 2, len(cache_files))
        check('newest still remains after entry-bound eviction',
              bounded_paths[-1] in cache_files)
        one_size = bounded_paths[-1].stat().st_size
        os.environ['NUXEL_THUMBNAIL_MAX_ENTRIES'] = '100'
        os.environ['NUXEL_THUMBNAIL_MAX_BYTES'] = str(one_size + 1)
        for i in range(3, 5):
            name = media / ('bounded-%d.png' % i)
            shutil.copyfile(big, name)
            bounded_paths.append(bstore.still_thumbnail_file('/Gallery/' + name.name)[0])
            time.sleep(0.01)
        after_bytes = sorted(bounds_root.rglob('*.still.jpg'))
        total = sum(p.stat().st_size for p in after_bytes)
        check('thumbnail byte bound keeps at most one equal-sized cache entry',
              len(after_bytes) <= 1 and total <= one_size + 1, (len(after_bytes), total))
        check('newest still remains after byte-bound eviction',
              bounded_paths[-1] in after_bytes)
        os.environ.pop('NUXEL_THUMBNAIL_MAX_BYTES', None)
        os.environ['NUXEL_THUMBNAIL_MAX_ENTRIES'] = '2048'

        # Malformed image: decoder failure is honest; the only fallback is the
        # verified original when allow_source is set, never a fake thumbnail.
        broken = media / 'broken.jpg'
        broken.write_bytes(b'not-a-jpeg' * 100)
        os.environ['NUXEL_THUMBNAIL_DIR'] = str(td / 'thumbs-broken')
        mstore = PwaStore(root=str(td / 'appdata-malformed'))
        mstore.files_root = td / 'files'
        fb_bad, fb_mime = mstore.still_thumbnail_file('/Gallery/broken.jpg', allow_source=True)
        check('malformed still falls back to the verified original only when allowed',
              fb_bad.resolve() == broken.resolve() and fb_mime == 'image/jpeg')
        try:
            mstore.still_thumbnail_file('/Gallery/broken.jpg')
            check('malformed still without fallback raises', False)
        except Exception:
            check('malformed still without fallback raises', True)
        check('malformed still leaves no cache/temp artifact',
              not [p for p in (td / 'thumbs-broken').rglob('*') if p.is_file()])

        # Interrupted generation (decoder writes a partial temp file then
        # returns failure) must publish nothing atomically; a retry succeeds.
        interrupted = media / 'interrupted.png'
        shutil.copyfile(big, interrupted)
        os.environ['NUXEL_THUMBNAIL_DIR'] = str(td / 'thumbs-interrupted')
        class InterruptOnceStore(PwaStore):
            fail_once = True

            def _generate_still_thumbnail(self, target, out):
                if self.fail_once:
                    self.fail_once = False
                    out.write_bytes(b'\xff\xd8partial')  # torn temp, no EOI
                    return False
                return super()._generate_still_thumbnail(target, out)

        isrc = InterruptOnceStore(root=str(td / 'appdata-interrupted-2'))
        isrc.files_root = td / 'files'
        try:
            isrc.still_thumbnail_file('/Gallery/interrupted.png')
            check('interrupted still generation fails closed', False)
        except Exception:
            files_after_failure = [p for p in (td / 'thumbs-interrupted').rglob('*') if p.is_file()]
            check('interrupted still generation publishes no partial cache entry',
                  not files_after_failure, files_after_failure)
        recovered, _ = isrc.still_thumbnail_file('/Gallery/interrupted.png')
        check('still generation recovers cleanly on the next request',
              recovered.is_file() and recovered.read_bytes()[-2:] == b'\xff\xd9')

        # EXIF Orientation=6 (rotate 90): ffmpeg autorotates before scaling, so
        # the bounded thumbnail is portrait 320x426, not the raw 320x240.
        oriented = media / 'oriented.jpg'
        subprocess = __import__('subprocess')
        rc_o = subprocess.run(
            [ffmpeg, '-hide_banner', '-loglevel', 'error', '-f', 'lavfi',
             '-i', 'testsrc=size=160x120', '-frames:v', '1', '-y', str(oriented)],
            capture_output=True).returncode
        _add_exif_orientation(oriented, 6)
        os.environ['NUXEL_THUMBNAIL_DIR'] = str(td / 'thumbs-oriented')
        ostore = PwaStore(root=str(td / 'appdata-oriented'))
        ostore.files_root = td / 'files'
        oriented_out, _ = ostore.still_thumbnail_file('/Gallery/oriented.jpg')
        odims = _size(oriented_out)
        check('oriented still thumbnail is autorotated before 320px scaling',
              rc_o == 0 and odims is not None and odims[0] == 320 and odims[1] > 320,
              odims)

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
route_store = api[api.index("elif path == '/api/v1/storage/thumbnail':"):]
route_store = route_store[:route_store.index("elif path ==", 20)]
check('storage thumbnail HTTP route requires Gallery authorization before serving',
      route_store.index('_authorize_gallery_media()') < route_store.index('_send_storage_thumbnail'))
route_cam = api[api.index("elif path == '/api/v1/gallery/camera-thumbnail':"):]
route_cam = route_cam[:route_cam.index("elif path ==", 20)]
check('camera thumbnail HTTP route requires launcher-bound Gallery authorization',
      route_cam.index('_authorize_gallery_media(require_launcher=True)')
      < route_cam.index('_send_gallery_camera_thumbnail'))
cam_handler = api[api.index('def _send_gallery_camera_thumbnail'):]
cam_handler = cam_handler[:cam_handler.index('\n    def ', 10)]
check('camera thumbnail cache is written and served 0600',
      'os.chmod(tmp, 0o600)' in cam_handler
      and 'os.chmod(out, 0o600)' in cam_handler)
check('camera thumbnail resolves metadata without buffering the full capture',
      '.lookup(capture_id)' in cam_handler and '.get(capture_id)' not in cam_handler
      and 'thumbnail_cache_key(' in cam_handler)
cam_media = api[api.index('def _send_gallery_camera_media'):]
cam_media = cam_media[:cam_media.index('\n    # One Camera Web', 10)]
check('camera media playback streams from disk without buffering the full file',
      '.lookup(capture_id)' in cam_media and '.get(capture_id)' not in cam_media
      and '_stream_media_file(' in cam_media)
check('frontend full-file fallback preserves EXIF orientation',
      "photo.style.imageOrientation = 'from-image'" in tile)

print('\n%d failing check(s)' % len(fails))
sys.exit(1 if fails else 0)
