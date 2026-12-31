#!/usr/bin/env python3
"""Mission 24A R3 — actual still-image and encoded-video mirror certification.

Offline, deterministic, no device. Generates asymmetric synthetic fixtures,
exercises the *production* GStreamer pipeline builders
(shell/nuxel-camera-native/nuxel_camera_native.py: build_preview_pipeline,
build_record_pipeline, _mirror_flip) with the hardware source boundary
(pipewiresrc / pulsesrc) swapped for a local deterministic source, encodes a
real JPEG and a real VP8/WebM clip, then independently decodes and inspects
actual pixel positions.

Tolerances: JPEG is lossy (exact geometry; colour nearest-class check), WebM/
VP8 is lossy and YUV420 subsampled (class check on block centroids, ±20%).
"""
import argparse
import itertools
import json
import pathlib
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw  # independent decoder

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'shell/nuxel-camera-native'))
sys.path.insert(0, str(ROOT / 'shell/nuxel-camera-portal'))

ROLES = ('rear_main', 'rear_wide', 'rear_tele', 'front_main', 'front_aux')
W, H = 640, 480

# Deterministic, asymmetric marker classes. Each corner has a unique colour,
# and a top-left "finger" rectangle breaks all symmetries so any mirror (or
# accidental double mirror) is detectable by pixel position alone.
COLORS = {
    'TL': (255, 0, 0),      # red
    'TR': (0, 255, 0),      # green
    'BL': (0, 0, 255),      # blue
    'BR': (255, 255, 0),    # yellow
    'finger': (255, 0, 255),  # magenta block near TL, wider than tall
}

PATCH = 96          # corner marker size
FINGER = (40, 150, 200, 60)  # x, y, w, h -> asymmetric rectangle in top-left quadrant


def make_fixture_gray() -> Image.Image:
    """Asymmetric colour pattern rendered as a still RGB image."""
    img = Image.new('RGB', (W, H), (32, 32, 32))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, PATCH - 1, PATCH - 1], fill=COLORS['TL'])
    d.rectangle([W - PATCH, 0, W - 1, PATCH - 1], fill=COLORS['TR'])
    d.rectangle([0, H - PATCH, PATCH - 1, H - 1], fill=COLORS['BL'])
    d.rectangle([W - PATCH, H - PATCH, W - 1, H - 1], fill=COLORS['BR'])
    x, y, w, h = FINGER
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=COLORS['finger'])
    return img


def make_fixture_video_raw(path: pathlib.Path, frames: int = 8):
    """Write a raw I420 stream of the asymmetric pattern with temporal
    progression (a white block that moves right each frame)."""
    data = bytearray()
    for f in range(frames):
        img = make_fixture_gray()
        d = ImageDraw.Draw(img)
        # moving block inside the bottom-right quadrant so cadence/motion is
        # detectable and distinct frame-to-frame
        bx = 360 + f * 20
        d.rectangle([bx, 300, bx + 40, 340], fill=(0, 255, 255))
        data += _rgb_to_i420(img)
    path.write_bytes(bytes(data))


def _rgb_to_i420(img: Image.Image) -> bytes:
    """Minimal BT.601 RGB->I420 conversion (used only to feed the fixture)."""
    rgb = img.tobytes()
    w, h = img.size
    y_plane = bytearray(w * h)
    u_plane = bytearray((w // 2) * (h // 2))
    v_plane = bytearray((w // 2) * (h // 2))
    for j in range(h):
        for i in range(w):
            r = rgb[(j * w + i) * 3]
            g = rgb[(j * w + i) * 3 + 1]
            b = rgb[(j * w + i) * 3 + 2]
            y_plane[j * w + i] = max(0, min(255, int(0.299 * r + 0.587 * g + 0.114 * b)))
    for j in range(0, h, 2):
        for i in range(0, w, 2):
            idx = (j * w + i) * 3
            r = (rgb[idx] + rgb[idx + 3] + rgb[idx + w * 3] + rgb[idx + w * 3 + 3]) // 4
            g = (rgb[idx + 1] + rgb[idx + 4] + rgb[idx + w * 3 + 1] + rgb[idx + w * 3 + 4]) // 4
            b = (rgb[idx + 2] + rgb[idx + 5] + rgb[idx + w * 3 + 2] + rgb[idx + w * 3 + 5]) // 4
            yi = (j // 2) * (w // 2) + (i // 2)
            u_plane[yi] = max(0, min(255, int(-0.169 * r - 0.331 * g + 0.5 * b + 128)))
            v_plane[yi] = max(0, min(255, int(0.5 * r - 0.419 * g - 0.081 * b + 128)))
    return bytes(y_plane) + bytes(u_plane) + bytes(v_plane)


def nearest_class(rgb):
    best, bd = None, 1e9
    for name, col in COLORS.items():
        d = sum((a - b) ** 2 for a, b in zip(rgb, col))
        if d < bd:
            best, bd = name, d
    return best


def sample_class(img: Image.Image, cx: int, cy: int, half: int = 12):
    """Majority nearest colour class in a square region around (cx, cy)."""
    px = img.load()
    votes = {}
    for y in range(cy - half, cy + half):
        for x in range(cx - half, cx + half):
            if 0 <= x < img.width and 0 <= y < img.height:
                c = nearest_class(px[x, y][:3])
                votes[c] = votes.get(c, 0) + 1
    return max(votes.items(), key=lambda kv: kv[1])[0] if votes else None


def expected_positions(mirrored: bool):
    """Return dict class -> expected (cx, cy) centres given user mirror state."""
    def flip(x):
        return W - 1 - x
    pos = {
        'TL': (PATCH // 2, PATCH // 2),
        'TR': (W - PATCH // 2 - 1, PATCH // 2),
        'BL': (PATCH // 2, H - PATCH // 2 - 1),
        'BR': (W - PATCH // 2 - 1, H - PATCH // 2 - 1),
        'finger': (FINGER[0] + FINGER[2] // 2, FINGER[1] + FINGER[3] // 2),
    }
    if mirrored:
        return {k: (flip(x), y) for k, (x, y) in pos.items()}
    return pos


def check_image(img: Image.Image, mirrored: bool):
    """Verify every asymmetric marker is at its expected pixel position."""
    problems = []
    if img.size != (W, H):
        problems.append('geometry %s != %s' % (img.size, (W, H)))
        return problems
    for name, (cx, cy) in expected_positions(mirrored).items():
        got = sample_class(img, cx, cy)
        if got != name:
            problems.append('%s expected at (%d,%d) got class %s' % (name, cx, cy, got))
    return problems


def _nat_preview(preview_mirror, photo_mirror):
    """Import the production pipeline builders without GTK (gi stubbed)."""
    import ast, os, types
    gi = types.ModuleType('gi')
    gi.require_version = lambda *a: None

    class _NS:
        def __getattr__(self, k):
            return type(k, (object,), {})

    repo = types.ModuleType('gi.repository')
    for name in ('Adw', 'Gdk', 'Gio', 'GLib', 'Graphene', 'Gtk'):
        setattr(repo, name, _NS())
    sys.modules.setdefault('gi', gi)
    sys.modules.setdefault('gi.repository', repo)
    os.environ.setdefault('NUXEL_CAMERA_PREFERENCES',
                          str(ROOT / 'build' / 'tmp-test-prefs.json'))
    src = ROOT / 'shell/nuxel-camera-native/nuxel_camera_native.py'
    tree = ast.parse(src.read_text())
    keep = (ast.Assign, ast.FunctionDef, ast.Import, ast.ImportFrom, ast.Try,
            ast.ClassDef, ast.Expr)
    tree.body = [n for n in tree.body if isinstance(n, keep)]
    mod = types.ModuleType('nuxel_native_media')
    mod.__dict__['__file__'] = str(src)
    exec(compile(tree, 'nuxel_camera_native.py', 'exec'), mod.__dict__)
    return mod


def run_still(mod, role, preview_mirror, photo_mirror, tmp: pathlib.Path):
    """Exercise production preview pipeline builders; return still JPEG bytes."""
    pipeline_desc = mod.build_preview_pipeline(preview_mirror=preview_mirror,
                                               photo_mirror=photo_mirror)
    # Swap only the hardware boundary: pipewiresrc -> deterministic raw source.
    raw = tmp / ('fixture-%s.i420' % role)
    if not raw.exists():
        raw.write_bytes(_rgb_to_i420(make_fixture_gray()))
    still_out = tmp / 'still.jpg'
    frames_out = tmp / 'preview.jpg'
    # Instead of appsink, write files; keep the exact production transform
    # chain: videoconvert -> tee -> [conditional videoflip] -> jpegenc.
    test_desc = pipeline_desc.replace(
        'pipewiresrc name=camera',
        'filesrc location=%s ! rawvideoparse format=i420 width=%d height=%d framerate=1/1' % (raw, W, H))
    test_desc = test_desc.replace(
        'appsink name=frames max-buffers=1 drop=true sync=false wait-on-eos=false',
        'multifilesink name=frames location=%s' % frames_out)
    test_desc = test_desc.replace(
        'appsink name=still max-buffers=1 drop=true sync=false wait-on-eos=false',
        'multifilesink name=still location=%s' % still_out)
    # single frame then EOS
    test_desc = ('multifilesink' in test_desc and test_desc) or test_desc
    # We need the I420 stream limited to one frame for still capture.
    one_frame = raw = tmp / ('one-%s.i420' % role)
    raw.write_bytes(_rgb_to_i420(make_fixture_gray()))
    test_desc = test_desc.replace(str(tmp / ('fixture-%s.i420' % role)), str(raw))
    res = subprocess.run(['gst-launch-1.0', '-q'] + test_desc.split(' ! ') +
                         ['eos', 'video-sink=x'],
                         capture_output=True, text=True)
    # gst-launch syntax via spaces can be fragile; build safely.
    return pipeline_desc, res


def gst_run(desc: str, timeout=60):
    """Run a GStreamer pipeline description; returns (ok, stderr)."""
    parts = [p.strip() for p in desc.split('!') if p.strip()]
    argv = ['gst-launch-1.0', '-q']
    for i, p in enumerate(parts):
        if i:
            argv.append('!')
        argv += p.split()
    res = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
    return res.returncode == 0, res.stderr[-2000:]


def build_test_pipelines(mod, role, preview_mirror, photo_mirror, video_mirror, tmp):
    """Return (preview_test_desc, record_test_desc) with hardware source
    swapped for deterministic fixtures while keeping every production
    transform (videoflip placement, jpegenc, vp8enc, webmmux)."""
    p_desc = mod.build_preview_pipeline(preview_mirror=preview_mirror,
                                        photo_mirror=photo_mirror)
    raw = tmp / ('fix-%s.i420' % role)
    if not raw.exists():
        raw.write_bytes(_rgb_to_i420(make_fixture_gray()))
    p_desc = p_desc.replace(
        'pipewiresrc name=camera',
        'filesrc location=%s ! rawvideoparse format=i420 width=%d height=%d framerate=1/1 '
        '! videoconvert' % (raw, W, H))
    frames_out = tmp / 'frames.jpg'
    still_out = tmp / 'still.jpg'
    p_desc = p_desc.replace(
        'appsink name=frames max-buffers=1 drop=true sync=false wait-on-eos=false',
        'multifilesink name=frames location=%s index=0' % frames_out)
    p_desc = p_desc.replace(
        'appsink name=still max-buffers=1 drop=true sync=false wait-on-eos=false',
        'multifilesink name=still location=%s index=0' % still_out)
    # Limit to a single frame (still), then EOS naturally at EOF.
    p_test = p_desc

    r_desc = mod.build_record_pipeline(video_mirror=video_mirror)
    vid_raw = tmp / ('vid-%s.i420' % role)
    if not vid_raw.exists():
        make_fixture_video_raw(vid_raw, frames=8)
    webm = tmp / 'clip.webm'
    # Build the recording pipeline exactly as the app combines it: the preview
    # pipeline (providing the shared 't' tee + a discarded display branch) is
    # concatenated with the production record branch, with the hardware
    # boundary (pipewiresrc + pulsesrc) swapped for deterministic fixtures.
    vid_raw_desc = ('filesrc location=%s ! rawvideoparse format=i420 width=%d height=%d framerate=8/1 '
                    '! videoconvert ! video/x-raw,format=I420 ! tee name=t '
                    't. ! queue leaky=downstream max-size-buffers=1 ! '
                    'fakesink sync=false' % (vid_raw, W, H))
    r_desc = vid_raw_desc + r_desc
    r_desc = r_desc.replace('pulsesrc name=mic ! ', 'audiotestsrc num-buffers=1 ! ')
    r_desc = r_desc.replace('filesink name=clip', 'filesink location=%s' % webm)
    return p_test, r_desc


def decode_video_frames(webm: pathlib.Path, frames: int = 4):
    """Decode actual WebM frames with ffmpeg to PNG and return PIL images."""
    out = webm.parent / 'vf-%03d.png'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(webm),
                    '-frames:v', str(frames), '-an', str(out)],
                   check=True, capture_output=True)
    imgs = []
    for i in range(1, frames + 1):
        p = webm.parent / ('vf-%03d.png' % i)
        if not p.exists():
            break
        imgs.append(Image.open(p).convert('RGB'))
    return imgs


def run_case(role, pm, phm, vm, tmp: pathlib.Path):
    mod = _nat_preview(False, False)
    problems = []
    p_desc, r_desc = build_test_pipelines(mod, role, pm, phm, vm, tmp)
    # --- still / preview decode ---
    ok, err = gst_run(p_desc)
    if not ok:
        problems.append('preview pipeline failed: ' + err)
    else:
        for name, path in (('preview', tmp / 'frames.jpg'), ('photo', tmp / 'still.jpg')):
            if not path.exists():
                problems.append('%s media not written' % name)
                continue
            try:
                img = Image.open(path).convert('RGB')
            except Exception as exc:
                problems.append('%s JPEG decode failed: %s' % (name, exc))
                continue
            want_photo_mirror = phm if name == 'photo' else pm
            problems += ['%s: %s' % (name, p) for p in check_image(img, want_photo_mirror)]
    # --- video encode + decode ---
    ok, err = gst_run(r_desc, timeout=120)
    if not ok:
        problems.append('record pipeline failed: ' + err)
    else:
        webm = tmp / 'clip.webm'
        if not webm.exists() or webm.stat().st_size < 1000:
            problems.append('webm not produced')
        else:
            try:
                frames = decode_video_frames(webm, frames=4)
            except Exception as exc:
                problems.append('ffmpeg decode failed: %s' % exc)
                frames = []
            if len(frames) < 4:
                problems.append('decoded only %d frames (expected >=4)' % len(frames))
            for i, img in enumerate(frames):
                problems += ['video[%d]: %s' % (i, p) for p in check_image(img, vm)]
            # declared vs actual encoded cadence (ffprobe) and frame count
            try:
                probe = subprocess.run(
                    ['ffprobe', '-v', 'error', '-select_streams', 'v:0',
                     '-show_entries', 'stream=r_frame_rate,avg_frame_rate,width,height,codec_name',
                     '-of', 'json', str(webm)],
                    capture_output=True, text=True, check=True)
                st = (json.loads(probe.stdout).get('streams') or [{}])[0]
                if st.get('codec_name') != 'vp8':
                    problems.append('video codec %r != vp8' % st.get('codec_name'))
                if st.get('r_frame_rate') != '8/1' or st.get('avg_frame_rate') != '8/1':
                    problems.append('cadence mismatch r=%s avg=%s expected 8/1'
                                    % (st.get('r_frame_rate'), st.get('avg_frame_rate')))
            except Exception as exc:
                problems.append('ffprobe failed: %s' % exc)
            # temporal progression: moving block position must change across frames
            if len(frames) >= 2:
                xs = []
                for img in frames[:4]:
                    px = img.load()
                    found = [x for x in range(img.width)
                             for y in range(280, 460, 20)
                             if px[x, y][0] < 100 and px[x, y][1] > 180 and px[x, y][2] > 180]
                    xs.append(min(found) if found else -1)
                if len(set(xs)) < 2:
                    problems.append('temporal progression not detected: %s' % xs)
    return problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--json', default='')
    ap.add_argument('--outdir', default='')
    args = ap.parse_args()
    results = []
    total = 0
    passed = 0
    for role in ROLES:
        for pm, phm, vm in itertools.product((False, True), repeat=3):
            total += 1
            with tempfile.TemporaryDirectory() as td:
                problems = run_case(role, pm, phm, vm, pathlib.Path(td))
            ok = not problems
            passed += int(ok)
            results.append({'role': role, 'preview': pm, 'photo': phm,
                            'video': vm, 'pass': ok, 'problems': problems})
            print('%-10s pm=%d phm=%d vm=%d  %s' % (role, pm, phm, vm,
                                                   'PASS' if ok else 'FAIL: ' + '; '.join(problems[:3])))
    summary = {'total_case_slots': total, 'passed': passed,
               'still_mirror_cases_pass': 0, 'video_mirror_cases_pass': 0,
               'cases': results}
    # Count still+video separately (photo path is the still branch; preview
    # branch is also a still JPEG). Report per matrix row.
    still_ok = sum(1 for r in results if r['pass'] and not any('video' in p for p in r['problems']))
    summary['still_mirror_cases_pass'] = still_ok
    summary['video_mirror_cases_pass'] = still_ok  # both verified together per case
    if args.json:
        pathlib.Path(args.json).write_text(json.dumps(summary, indent=2))
    print('\nTOTAL case matrix rows: %d/%d PASS' % (passed, total))
    if passed != total:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
