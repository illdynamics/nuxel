#!/usr/bin/env python3
"""Nuxel native camera provider — calibrated software ISP, five sensor roles.

This provider is the single physical producer for the qualified camera stack:
one leased sensor role per service generation (rear_main S5K2L4, rear_wide
S5K3P9, rear_tele S5K3M3, front_main S5K3J1, front_aux S5K4HA).  It reads genuine BA10/GRBG10 RAW frames from the native
``exynos9820-csis`` V4L2 node and feeds them through a bounded GStreamer
software-ISP graph: Bayer demosaic -> black-level/colour calibration ->
orientation/scale -> RGB/YUV conversion -> PipeWire and/or JPEG recording.

Design rules:
  * Native Linux only: no Android HAL, libhybris, fake frames, videotestsrc,
    post-hoc static images or permission bypasses.
  * Each role's calibration profile names its own capture node and Samsung
    part number; the provider identity-validates the profile before opening
    anything and leases the sensor through nuxel-camera-runtime.
  * FORMAT negotiation is explicit and bounded to the qualified 2016x1512
    BA10/GRBG10 contract.  Output scaling is a software-ISP operation, not a
    fabricated sensor mode.
  * Privacy is fail-closed: the provider refuses to open the capture node when
    ``/etc/nuxel/privacy/camera.json`` says blocked or missing, and mirrors
    the root-owned capture marker while streaming.
  * Buffers are bounded and recycled through V4L2 MMAP QBUF and the GStreamer
    leaky queue; no per-frame unbounded buffering.
"""

from __future__ import annotations

import argparse
import contextlib
import fcntl
import hashlib
import json
import mmap
import os
import select
import signal
import stat
import struct
import sys
import time
from pathlib import Path

# Linux LP64 single-plane V4L2 ioctls (verified in Mission 05/06 and by the
# provider/offline tests in this tree).
VIDIOC_S_FMT = 0xC0D05605
VIDIOC_G_FMT = 0xC0D05604
VIDIOC_REQBUFS = 0xC0145608
VIDIOC_QUERYBUF = 0xC0585609
VIDIOC_QBUF = 0xC058560F
VIDIOC_DQBUF = 0xC0585611
VIDIOC_STREAMON = 0x40045612
VIDIOC_STREAMOFF = 0x40045613

# Subdev (media-bus) negotiation.
VIDIOC_SUBDEV_S_FMT = 0xC0585605
VIDIOC_SUBDEV_G_FMT = 0xC0585604
V4L2_SUBDEV_FORMAT_ACTIVE = 1
MEDIA_BUS_FMT_SGRBG10_1X10 = 0x300A

# Video pixel format: SGRBG10 == 'BA10' (byte-swapped fourcc).
V4L2_PIX_FMT_SGRBG10 = 0x30314142

SENSOR_DEV = "/dev/v4l-subdev1"   # s5k2l4 0-0010 (legacy rear-main default)
CSIS_DEV = "/dev/v4l-subdev0"     # csis-17030000.camera-csis
# M23: adapter-scoped subdevs are renumbered dynamically.  A profile-facing
# name is safer than a shipped node number; fail closed when it is ambiguous.
CAPABILITY_MODEL_PATH = os.environ.get("NUXEL_CAMERA_CAPABILITY_MODEL") or (
    "/usr/share/nuxel/camera/capability-model.json"
    if os.path.exists("/usr/share/nuxel/camera/capability-model.json")
    else "/etc/nuxel/camera/capability-model.json"
)
WIDTH = 2016
HEIGHT = 1512
BUFFER_COUNT = 12
RAW_SIZE = WIDTH * HEIGHT * 2     # 6096384 bytes, BA10 16-bit container

# Qualification and privacy constants.  The provider is deliberately strict:
# a missing or malformed policy is treated as blocked rather than as a bypass.
PRIVACY_POLICY = "/etc/nuxel/privacy/camera.json"
CAPTURE_MARKER = "/run/nuxel/privacy/camera-capture.active"
VERIFIED_MARKER = "/run/nuxel-camera/provider-verified.json"
VERIFIED_TTL_SECONDS = 15

# Calibration defaults.  These are software-ISP controls, not sensor I2C writes.
# The defaults are neutral except for the 10-bit black pedestal that is common
# to this sensor/CSIS path.  A calibration JSON can override them from the
# root-owned state directory.
DEFAULT_CALIBRATION = {
    "black_level": 64,
    "white_level": 1023,
    "red_gain": 1.0,
    "green_gain": 1.0,
    "blue_gain": 1.0,
    "exposure": 12139,
    "gain": 128,
    "orientation": "clockwise",
    "scale_width": 2016,
    "scale_height": 1512,
    "output_format": "NV12",
    "jpeg_quality": 90,
    "auto_exposure": False,
    "auto_white_balance": False,
    "subdev": SENSOR_DEV,
}
DEFAULT_CALIBRATION_PATH = "/etc/nuxel/camera/m12-calibration.json"

# Mission 13: five-sensor role architecture.  Each qualified physical sensor
# has its own calibration profile under the root-owned state directory; the
# provider selects exactly one role per service generation and leases it
# through nuxel-camera-runtime, so conflicting endpoints (shared CIS clocks /
# sub-camera mux) are never forced online simultaneously.
CALIBRATION_DIR = "/etc/nuxel/camera/calibration"
RUNTIME_BIN = "/usr/lib/nuxel/nuxel-camera-runtime"
# (profile, Samsung sensor identity, qualified native cadence).  The camera
# provider's own role contract is separate from the SherloNQ authoritative
# sensor-mode inventory; these are the five already-qualified M12/M21 modes.
SENSOR_ROLES = {
    "rear_main":  ("s5k2l4-rear-main.json",        "S5K2L4", 30),
    "rear_wide":  ("s5k3p9-rear-ultrawide.json",   "S5K3P9", 60),
    "rear_tele":  ("s5k3m3-rear-telephoto.json",   "S5K3M3", 30),
    "front_main": ("s5k3j1-front-main.json",       "S5K3J1", 30),
    "front_aux":  ("s5k4ha-front-aux.json",        "S5K4HA", 24),
}
# Same schema v2 installed at /usr/share/nuxel/camera; no second model.
CAPABILITY_DEFAULTS = {
    "rear_main": "2L4-A05", "rear_wide": "3P9-A10", "rear_tele": "3M3-A05",
    "front_main": "3J1-A14", "front_aux": "4HA-A00",
}
DEFAULT_ROLE = (os.environ.get("NUXEL_CAMERA_ROLE") or "rear_main").strip()
# Consumer-aware hardware gating grace seconds.  0 keeps the qualified
# Mission 21: power the physical sensor down after five seconds with no
# linked consumer.  The published PipeWire node stays discoverable, so this
# is replayable by the next authorized consumer.  An explicit environment
# value (including 0) remains an operator override.
IDLE_STREAMOFF_SECONDS = int(os.environ.get("NUXEL_CAMERA_IDLE_STREAMOFF") or 5)

# V4L2 CID values (from linux/videodev2.h).
V4L2_CID_EXPOSURE = 0x00980911
V4L2_CID_ANALOGUE_GAIN = 0x009e0903
# CONFIG.MD: stable driver-private controls in s5k-cis.c (32-bit ID).
# Driver-private control (drivers/s10-camera-v4l2/s10-compat.h):
#   V4L2_CID_USER_BASE (= V4L2_CTRL_CLASS_USER|0x900 = 0x00980900) + 0x1a82
#   = 0x00982382 ("mode_select", verified live on rev26 4HA 6-0010).
S10_CID_MODE_SELECT = 0x00980900 + 0x1a82


class ProviderError(Exception):
    """Raised for a genuine hardware/stream failure; never used to fake."""


class _StopRequested(Exception):
    """Internal: a shutdown signal arrived; unwind cleanly."""


class _PrivacyRevoked(Exception):
    """Release the active generation and wait for permission to return."""


def _read_json(path, default=None):
    try:
        with open(path, "rb") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def privacy_blocked():
    """Fail closed unless the root-owned camera policy explicitly says open."""
    doc = _read_json(PRIVACY_POLICY, None)
    return not isinstance(doc, dict) or doc.get("blocked") is not False


def _capability_model():
    """Load the same schema v2 document as GTK/PWA on each invocation."""
    try:
        with open(CAPABILITY_MODEL_PATH, 'rb') as fh:
            model = json.load(fh)
        if not isinstance(model, dict) or model.get('schema') != 2:
            raise ValueError('capability schema is not v2')
        return model
    except (OSError, ValueError, TypeError):
        raise ProviderError('shared capability model unavailable or invalid: %s'
                            % CAPABILITY_MODEL_PATH)


def _modes(mid):
    # Use the same public capability loader as GTK/bridge (not a second schema).
    import nuxel_camera_caps
    try:
        return nuxel_camera_caps.load_model(CAPABILITY_MODEL_PATH).mode(mid)
    except Exception as exc:
        raise ProviderError('mode %r is absent from the shared allowlist: %s' % (mid, exc))


def _gates(model):
    return {'rear_main_60': os.environ.get('NUXEL_CAMERA_REAR_MAIN_60') == '1',
            'maximum_modes': os.environ.get('NUXEL_CAMERA_MAXIMUM_MODES') == '1'}


def _gated(model, row):
    gate = row.get('gated_by')
    return bool(gate and _gates(model).get(gate))


def _front_aux_mode(mode_id, model=None):
    """Resolve one exact 4HA row; never swap an unavailable/denied row."""
    if model is None:
        model = _capability_model()
    row = _modes(mode_id)
    if row.get('sensor') != 's5k4ha' or row.get('role') != 'front_aux':
        raise ProviderError('mode %s does not belong to S5K4HA' % mode_id)
    if not (row.get('production_exposed') or (row.get('stream_state', '').endswith('(maximum_modes)')
                                                  and _gated(model, row))):
        raise ProviderError('mode %s is not authorized for this provider/gate' % mode_id)
    # A Front Wide application label is an optical claim, never a synthetic or
    # resolution-derived one.  The interface advertises the neutral auxiliary
    # label unless a separately produced qualified optical appraisal enables it.
    return row


def _role_formats(row):
    """M23 runtime profiles are allowed only when explicitly qualified."""
    try:
        with open(os.environ.get('NUXEL_CAMERA_M23_QUALIFICATION')
                  or '/etc/nuxel/camera/m23-front-wide-qualification.json', 'rb') as fh:
            q = json.load(fh)
        artifact = hashlib.sha256(open(CAPABILITY_MODEL_PATH, 'rb').read()).hexdigest()
        if (q.get('measurement_scope') != 'physical_handset'
                or q.get('artifact_sha256') != artifact
                or q.get('mode_id') != row['id']
                or q.get('physical_test_id') != os.environ.get('NUXEL_M23_PHYSICAL_TEST_ID')
                or not isinstance(q.get('physical_test_id'), str)
                or not q['physical_test_id'].strip()):
            raise ValueError('qualification artifact mismatch or mock/physical scope absent')
        formats = q.get('formats')
        if not isinstance(formats, dict):
            raise ValueError('formats missing')
        return formats
    except (OSError, ValueError, TypeError, AttributeError):
        return {}


def load_calibration(path=DEFAULT_CALIBRATION_PATH):
    """Return a validated calibration map merged over safe defaults.

    Values are bounded so a malformed or hostile calibration file can never
    produce invalid GStreamer controls.
    """
    out = dict(DEFAULT_CALIBRATION)
    doc = _read_json(path, None)
    if isinstance(doc, dict):
        for key in out:
            if key in doc:
                out[key] = doc[key]
    try:
        out["black_level"] = max(0, min(1023, int(out["black_level"])))
        out["white_level"] = max(out["black_level"] + 1, min(1023, int(out["white_level"])))
        for key in ("red_gain", "green_gain", "blue_gain"):
            out[key] = max(0.25, min(4.0, float(out[key])))
        out["exposure"] = max(16, min(25232, int(out["exposure"])))
        out["gain"] = max(32, min(512, int(out["gain"])))
        out["scale_width"] = max(160, min(WIDTH, int(out["scale_width"])))
        out["scale_height"] = max(120, min(HEIGHT, int(out["scale_height"])))
        out["jpeg_quality"] = max(1, min(100, int(out["jpeg_quality"])))
        if out["orientation"] not in ("clockwise", "counterclockwise", "180", "none"):
            out["orientation"] = DEFAULT_CALIBRATION["orientation"]
        if out["output_format"] not in ("NV12", "I420", "RGB", "BGR", "YUY2"):
            out["output_format"] = DEFAULT_CALIBRATION["output_format"]
    except (TypeError, ValueError, OverflowError):
        return dict(DEFAULT_CALIBRATION)
    return out


def load_role_calibration(role):
    """Load and identity-validate the calibration profile for one sensor role.

    Mirrors the Mission 12 qualsensor-rel contract: the profile must name the
    requested role, carry the expected Samsung sensor part number and point at
    an existing capture node.  A mismatch is a hard error, never a silent
    substitution of another physical sensor.
    """
    if role not in SENSOR_ROLES:
        raise ProviderError("unknown camera role %r (known: %s)"
                            % (role, ", ".join(sorted(SENSOR_ROLES))))
    profile_name, expected_sensor = SENSOR_ROLES[role][:2]
    path = os.path.join(CALIBRATION_DIR, profile_name)
    doc = _read_json(path, None)
    if not isinstance(doc, dict):
        raise ProviderError("missing or malformed role calibration %s" % path)
    if str(doc.get("role", "")).strip() != role:
        raise ProviderError("profile %s names role %r, expected %r"
                            % (path, doc.get("role"), role))
    if str(doc.get("sensor", "")).strip().upper() != expected_sensor:
        raise ProviderError("profile %s names sensor %r, expected %s"
                            % (path, doc.get("sensor"), expected_sensor))
    capture = str(doc.get("capture", "")).strip()
    if not capture or not os.path.exists(capture):
        raise ProviderError("profile %s capture node %r does not exist"
                            % (path, capture))
    try:
        width = int(doc["width"])
        height = int(doc["height"])
    except (KeyError, TypeError, ValueError):
        raise ProviderError("profile %s lacks a valid capture geometry" % path)
    cal = dict(DEFAULT_CALIBRATION)
    for key, value in doc.items():
        cal[key] = value
    try:
        cal["black_level"] = max(0, min(1023, int(cal.get("black_level", 64))))
        cal["white_level"] = max(cal["black_level"] + 1,
                                 min(1023, int(cal.get("white_level", 1023))))
        for key in ("red_gain", "green_gain", "blue_gain"):
            cal[key] = max(0.25, min(4.0, float(cal.get(key, 1.0))))
        cal["exposure"] = max(2, min(65535, int(cal.get("exposure", 1024))))
        cal["gain"] = max(1, min(4096, int(cal.get("gain", 128))))
        cal["scale_width"] = max(160, min(4096, int(cal.get("scale_width", width))))
        cal["scale_height"] = max(120, min(4096, int(cal.get("scale_height", height))))
        cal["jpeg_quality"] = max(1, min(100, int(cal.get("jpeg_quality", 90))))
    except (TypeError, ValueError, OverflowError):
        raise ProviderError("profile %s has invalid calibration values" % path)
    cal["_role"] = role
    return cal


def _set_role_marker(role):
    """Root-owned marker binds processed frames to the physically leased role."""
    path = os.environ.get('NUXEL_CAMERA_ROLE_MARKER') or '/run/nuxel-camera/active-role.json'
    try:
        if role:
            os.makedirs(os.path.dirname(path), mode=0o755, exist_ok=True)
            tmp = path + '.tmp.%d' % os.getpid()
            with open(tmp, 'w') as fh:
                json.dump({'role': role}, fh)
            os.chmod(tmp, 0o644)
            os.replace(tmp, path)
        else:
            os.unlink(path)
    except OSError:
        pass


def _ensure_capture_marker(active):
    """Mirror the root-owned privacy capture marker while hardware streams."""
    if active:
        try:
            os.makedirs(os.path.dirname(CAPTURE_MARKER), mode=0o755, exist_ok=True)
            fd = os.open(CAPTURE_MARKER, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            os.close(fd)
        except FileExistsError:
            pass
    else:
        try:
            os.unlink(CAPTURE_MARKER)
        except FileNotFoundError:
            pass


def _sha256_raw(raw):
    return hashlib.sha256(raw).hexdigest()


def _fresh_verified_payload(seq, ts_us, raw, calibration):
    return {
        "verified": True,
        "seq": int(seq),
        "timestamp_us": int(ts_us),
        "monotonic_ns": time.monotonic_ns(),
        "framesize": len(raw),
        "sha256": _sha256_raw(raw),
        "width": int((calibration or {}).get("scale_width",
                                             (calibration or {}).get("width", WIDTH))),
        "height": int((calibration or {}).get("scale_height",
                                              (calibration or {}).get("height", HEIGHT))),
        "bayer": "grbg10le",
        "calibration": ({k: v for k, v in (calibration or {}).items()
                         if k not in ("_role", "dimensions")}),
        "node": "org.nuxel.Camera.main",
        "role": (calibration or {}).get("_role"),
        "mode_id": (calibration or {}).get("_mode_id"),
        "sensor": (calibration or {}).get("sensor"),
        "native_sensor_fps": (calibration or {}).get("sensor_fps"),
        "mode_sha256": _mode_digest((calibration or {}).get("_mode_id")),
    }


def _mode_digest(mode_id):
    if not mode_id:
        return None
    try:
        return hashlib.sha256(json.dumps(_modes(mode_id), sort_keys=True,
                                         separators=(',', ':')).encode()).hexdigest()
    except ProviderError:
        return None


def write_verified_marker(seq, ts_us, raw, calibration=None):
    """Write the genuine processed-frame marker atomically (root-owned)."""
    marker_dir = os.path.dirname(VERIFIED_MARKER)
    os.makedirs(marker_dir, mode=0o755, exist_ok=True)
    doc = _fresh_verified_payload(seq, ts_us, raw, calibration or DEFAULT_CALIBRATION)
    if calibration:
        doc["raw_width"] = int(calibration.get("width", WIDTH))
        doc["raw_height"] = int(calibration.get("height", HEIGHT))
        doc["raw_size"] = len(raw)
    tmp = VERIFIED_MARKER + ".tmp.%d" % os.getpid()
    with open(tmp, "w") as fh:
        json.dump(doc, fh, sort_keys=True)
    os.chmod(tmp, 0o644)
    os.replace(tmp, VERIFIED_MARKER)


def clear_verified_marker():
    try:
        os.unlink(VERIFIED_MARKER)
    except OSError:
        pass


def marker_is_fresh(now=None):
    doc = _read_json(VERIFIED_MARKER, None)
    if not isinstance(doc, dict) or doc.get("verified") is not True:
        return False
    raw_size = int(doc.get("raw_size") or WIDTH * HEIGHT * 2)
    if not (int(doc.get("raw_width") or WIDTH) * int(doc.get("raw_height") or HEIGHT) * 2
            == raw_size == doc.get("framesize")):
        return False
    now = time.monotonic_ns() if now is None else now
    stamp = doc.get("monotonic_ns")
    return isinstance(stamp, int) and 0 <= now - stamp <= VERIFIED_TTL_SECONDS * 1_000_000_000


def _subdev_set_fmt(fd, pad, width, height, code):
    fmt = bytearray(88)
    struct.pack_into("<II", fmt, 0, V4L2_SUBDEV_FORMAT_ACTIVE, pad)
    struct.pack_into("<IIII", fmt, 8, width, height, code, 1)
    try:
        fcntl.ioctl(fd, VIDIOC_SUBDEV_S_FMT, fmt)
    except OSError as exc:
        raise ProviderError('subdev S_FMT rejected %dx%d: %s' % (width, height, exc))
    w, h, c = struct.unpack_from("<III", fmt, 8)
    if w != width or h != height or c != code:
        raise ProviderError(
            "subdev pad %d did not accept %dx%d code=0x%x (got %dx%d 0x%x)"
            % (pad, width, height, code, w, h, c))


def negotiate(sensor_dev=SENSOR_DEV, csis_dev=CSIS_DEV):
    """Set the sensor/CSIS media-bus contract to GRBG10/2016x1512."""
    sfd = os.open(sensor_dev, os.O_RDWR | os.O_NONBLOCK | os.O_NOFOLLOW)
    cfd = os.open(csis_dev, os.O_RDWR | os.O_NONBLOCK | os.O_NOFOLLOW)
    try:
        _subdev_set_fmt(sfd, 0, WIDTH, HEIGHT, MEDIA_BUS_FMT_SGRBG10_1X10)
        _subdev_set_fmt(cfd, 0, WIDTH, HEIGHT, MEDIA_BUS_FMT_SGRBG10_1X10)
    finally:
        os.close(sfd)
        os.close(cfd)


def _negotiate_video(vfd, width=WIDTH, height=HEIGHT):
    vf = bytearray(208)
    struct.pack_into("<I", vf, 0, 1)  # V4L2_BUF_TYPE_VIDEO_CAPTURE
    struct.pack_into("<IIIII", vf, 8, width, height, V4L2_PIX_FMT_SGRBG10, 1, 0)
    fcntl.ioctl(vfd, VIDIOC_S_FMT, vf)
    w, h, fcc = struct.unpack_from("<III", vf, 8)
    if w != width or h != height or fcc != V4L2_PIX_FMT_SGRBG10:
        raise ProviderError(
            "video S_FMT mismatch: %ux%u fourcc=0x%x" % (w, h, fcc))


def _v4l2_buffer(index, memory=1):
    buf = bytearray(88)
    struct.pack_into("<II", buf, 0, index, 1)  # type=VIDEO_CAPTURE
    struct.pack_into("<I", buf, 60, memory)
    return buf


def set_sensor_control(fd, cid, value):
    """Set a bounded standard V4L2 control and verify readback."""
    # LP64 struct v4l2_control is { __u32 id; __s32 value; } (8 bytes).
    ctl = bytearray(struct.pack("<Ii", cid, int(value)))
    fcntl.ioctl(fd, 0xC008561C, ctl)
    readback = bytearray(struct.pack("<Ii", cid, 0))
    fcntl.ioctl(fd, 0xC008561B, readback)
    got = struct.unpack_from("<i", readback, 4)[0]
    if got != int(value):
        raise ProviderError("control 0x%x readback mismatch (%d != %d)" % (cid, got, value))


class Raw10Source:
    """Owns the qualified /dev/video0 capture lifecycle and reuses buffers."""

    def __init__(self, device="/dev/video0", buffers=BUFFER_COUNT,
                 sensor_dev=SENSOR_DEV, csis_dev=CSIS_DEV):
        self.device = device
        self.buffers = buffers
        self.sensor_dev = sensor_dev
        self.csis_dev = csis_dev
        self._fd = None
        self._maps = []
        self._streaming = False
        self._count = 0
        self.last_frame_sha256 = None
        self._geometry = (WIDTH, HEIGHT)
        self.mode_id = None
        self.role = None

    def _set_exact_mode(self, dev, mode):
        """Set the shared 10-value S_FMT contract and pin its exact mode slot."""
        live = self._mode_contract(mode)
        f = bytearray(88)
        struct.pack_into('<II', f, 0, V4L2_SUBDEV_FORMAT_ACTIVE, 0)
        struct.pack_into('<IIII', f, 8, live['width'], live['height'],
                         MEDIA_BUS_FMT_SGRBG10_1X10, 1)
        fd = os.open(dev, os.O_RDWR | os.O_NONBLOCK | os.O_NOFOLLOW)
        try:
            fcntl.ioctl(fd, VIDIOC_SUBDEV_S_FMT, f)
            w, h, code = struct.unpack_from('<III', f, 8)
            if (w, h, code) != (live['width'], live['height'], MEDIA_BUS_FMT_SGRBG10_1X10):
                raise ProviderError('sensor refused exact mode %s' % live['id'])
            # MODE_SELECT is 1-based.  Never allow the historical nearest-match
            # fallback to select a 24/30 twin with the same geometry.
            set_sensor_control(fd, S10_CID_MODE_SELECT, int(live['slot']) + 1)
        finally:
            os.close(fd)
        return live

    def _mode_contract(self, mode):
        """Fail closed on wrong sensor, role, geometry or duplicate slot."""
        if not isinstance(mode, dict) or not mode.get('id'):
            raise ProviderError('mode contract lacks stable ID')
        live = _modes(mode['id'])
        if (live.get('role'), live.get('sensor')) not in {
                ('front_aux', 's5k4ha'), ('front_main', 's5k3j1'),
                ('rear_main', 's5k2l4'), ('rear_wide', 's5k3p9'),
                ('rear_tele', 's5k3m3')}:
            raise ProviderError('wrong sensor/role for %s' % live['id'])
        if any(live.get(k) != mode.get(k) for k in
               ('role', 'sensor', 'width', 'height', 'slot', 'native_sensor_fps')):
            raise ProviderError('stale or inconsistent mode contract %s' % live['id'])
        if not all(isinstance(live.get(k), (int, float)) and live[k] > 0 for k in
                   ('width', 'height', 'native_sensor_fps')):
            raise ProviderError('mode geometry/timing contract missing')
        if not isinstance(live.get('slot'), int) or live['slot'] < 0:
            raise ProviderError('mode slot contract missing')
        return live

    def open(self, mode=None):
        if privacy_blocked():
            raise ProviderError("camera privacy is blocked (fail-closed)")
        width, height = self._geometry
        if mode is not None:
            live = self._set_exact_mode(self.sensor_dev, mode)
            width, height = int(live['width']), int(live['height'])
            self._geometry = (width, height)
            cfd = os.open(self.csis_dev, os.O_RDWR | os.O_NONBLOCK | os.O_NOFOLLOW)
            try:
                _subdev_set_fmt(cfd, 0, width, height, MEDIA_BUS_FMT_SGRBG10_1X10)
            finally:
                os.close(cfd)
        else:
            negotiate(self.sensor_dev, self.csis_dev)
        self.role = mode.get('role') if mode else self.role
        self._fd = os.open(self.device, os.O_RDWR | os.O_NONBLOCK | os.O_NOFOLLOW)
        if not stat.S_ISCHR(os.fstat(self._fd).st_mode):
            self.close()
            raise ProviderError("capture device is not a character device")
        try:
            _negotiate_video(self._fd, width, height)
        except Exception:
            self.close()
            raise
        req = bytearray(struct.pack("<5I", self.buffers, 1, 1, 0, 0))
        try:
            fcntl.ioctl(self._fd, VIDIOC_REQBUFS, req)
        except OSError as exc:
            self.close()
            raise ProviderError("V4L2 REQBUFS failed: %s" % exc)
        count, = struct.unpack_from("<I", req)
        if count < 2:
            self.close()
            raise ProviderError("not enough DMA buffers: %d" % count)
        self._count = count
        self._maps = []
        self._mode_id = getattr(mode, 'get', lambda *a: None)('id') if mode else None
        for i in range(count):
            buf = _v4l2_buffer(i)
            try:
                fcntl.ioctl(self._fd, VIDIOC_QUERYBUF, buf)
            except OSError as exc:
                self.close()
                raise ProviderError("V4L2 QUERYBUF failed: %s" % exc)
            offset, length = struct.unpack_from("<QI", buf, 64)
            raw_size = self._geometry[0] * self._geometry[1] * 2
            if not (raw_size <= length <= raw_size + 65536):
                self.close()
                raise ProviderError("unexpected buffer length %d (raw=%d)" % (length, raw_size))
            m = mmap.mmap(self._fd, length, flags=mmap.MAP_SHARED,
                          prot=mmap.PROT_READ | mmap.PROT_WRITE, offset=offset)
            self._maps.append(m)
            fcntl.ioctl(self._fd, VIDIOC_QBUF, _v4l2_buffer(i))
        self._poller = select.poll()
        self._poller.register(self._fd, select.POLLIN)
        _set_role_marker(self.role)
        _ensure_capture_marker(True)
        return self

    def start(self):
        if privacy_blocked():
            raise ProviderError("camera privacy became blocked")
        mode = struct.pack("<I", 1)
        try:
            fcntl.ioctl(self._fd, VIDIOC_STREAMON, mode)
        except OSError as exc:
            _ensure_capture_marker(False)
            _set_role_marker(None)
            raise ProviderError('V4L2 STREAMON failed: %s' % exc)
        self._streaming = True
        return self

    def configure(self, calibration):
        """Apply bounded V4L2 exposure/gain controls to the sensor subdevice.

        The controls live on the sensor v4l2-subdev (PAD_SRC_ACTIVE rather than
        the capture node).  They are applied after the stream is started by
        the caller, so the sensor is powered and the control handler active.
        """
        sfd = os.open(self.sensor_dev, os.O_RDWR | os.O_NONBLOCK | os.O_NOFOLLOW)
        try:
            set_sensor_control(sfd, V4L2_CID_EXPOSURE, calibration["exposure"])
            set_sensor_control(sfd, V4L2_CID_ANALOGUE_GAIN, calibration["gain"])
        finally:
            os.close(sfd)

    def query_controls(self):
        """Return standard writable controls exposed by the sensor subdevice."""
        out = {}
        sfd = os.open(self.sensor_dev, os.O_RDWR | os.O_NONBLOCK | os.O_NOFOLLOW)
        try:
            for cid in (V4L2_CID_EXPOSURE, V4L2_CID_ANALOGUE_GAIN):
                q = bytearray(68)
                struct.pack_into("<II", q, 0, cid, 0)
                try:
                    fcntl.ioctl(sfd, 0xC0445624, q)
                    mn, mx, step, default = struct.unpack_from("<iiii", q, 40)
                    out[hex(cid)] = {"min": mn, "max": mx, "step": step, "default": default}
                except OSError:
                    pass
        finally:
            os.close(sfd)
        return out

    def _check_frame(self, buf, size, flags):
        raw_size = self._geometry[0] * self._geometry[1] * 2
        if size != raw_size or (flags & 0x40):
            raise ProviderError("bad/stale frame: size=%u expected=%u flags=0x%x"
                                % (size, raw_size, flags))
        stamp = struct.unpack_from('<QQ', buf, 24)
        if stamp[0] == 0 and stamp[1] == 0:
            raise ProviderError('frame has no monotonic hardware timestamp')

    def read_frame_view(self, timeout_ms=3000):
        """Return a zero-copy view plus metadata, re-queuing the V4L2 slot.

        The view is valid only until the slot is written again; callers that
        need longer ownership must copy once.  This keeps the capture ring
        bounded while allowing the GStreamer appsrc path to avoid a redundant
        Python bytes copy in diagnostics.
        """
        if not self._streaming:
            raise ProviderError("not streaming")
        ev = self._poller.poll(timeout_ms)
        if not ev or ev[0][1] != select.POLLIN:
            raise ProviderError("CSIS timeout or error waiting for frame")
        buf = _v4l2_buffer(0)
        fcntl.ioctl(self._fd, VIDIOC_DQBUF, buf)
        index, _t, size, flags = struct.unpack_from("<4I", buf)
        sec, usec = struct.unpack_from("<qq", buf, 24)
        seq, = struct.unpack_from("<I", buf, 56)
        self._check_frame(buf, size, flags)
        raw_size = self._geometry[0] * self._geometry[1] * 2
        view = self._maps[index][:raw_size]
        self.last_frame_sha256 = _sha256_raw(view)
        ts_us = sec * 1000000 + usec
        fcntl.ioctl(self._fd, VIDIOC_QBUF, _v4l2_buffer(index))
        return view, seq, ts_us

    def read_frame(self, timeout_ms=3000):
        """Return (raw_bytes, sequence, timestamp_us) for one DQBUF'd frame."""
        if not self._streaming:
            raise ProviderError("not streaming")
        ev = self._poller.poll(timeout_ms)
        if not ev or ev[0][1] != select.POLLIN:
            raise ProviderError("CSIS timeout or error waiting for frame")
        buf = _v4l2_buffer(0)
        fcntl.ioctl(self._fd, VIDIOC_DQBUF, buf)
        index, _t, size, flags = struct.unpack_from("<4I", buf)
        sec, usec = struct.unpack_from("<qq", buf, 24)
        seq, = struct.unpack_from("<I", buf, 56)
        self._check_frame(buf, size, flags)
        raw_size = self._geometry[0] * self._geometry[1] * 2
        raw = bytes(self._maps[index][:raw_size])
        self.last_frame_sha256 = _sha256_raw(raw)
        ts_us = sec * 1000000 + usec
        # Re-queue immediately so the fixed MMAP ring is reused and bounded.
        fcntl.ioctl(self._fd, VIDIOC_QBUF, _v4l2_buffer(index))
        return raw, seq, ts_us

    def stop(self):
        if self._fd is not None and self._streaming:
            mode = struct.pack("<I", 1)
            try:
                fcntl.ioctl(self._fd, VIDIOC_STREAMOFF, mode)
            except OSError:
                pass
            self._streaming = False
        _ensure_capture_marker(False)
        _set_role_marker(None)

    def close(self):
        self.stop()
        for m in self._maps:
            try:
                m.close()
            except OSError:
                pass
        self._maps = []
        if self._fd is not None:
            try:
                os.close(self._fd)
            except OSError:
                pass
            self._fd = None


def _gst_caps(width, height, fps=30, fmt="NV12"):
    return "video/x-raw,format=%s,width=%d,height=%d,framerate=%d/1" % (fmt, width, height, fps)


def _bayer_caps():
    return "video/x-bayer,format=grbg10le,width=%d,height=%d,framerate=30/1" % (WIDTH, HEIGHT)


def _orientation_filter(method):
    return "" if method == "none" else " ! videoflip method=%s" % method


def _calibration_filter(c):
    """Reserved for future GStreamer colour-matrix element; no-op in 1.26.11."""
    return ""



def demosaic_element(calibration=None, output_format="NV12"):
    """Use native calibrated ISP when installed, otherwise stock bayer2rgb.

    ``nuxelnv12`` emits NV12 directly and avoids a separate software
    videoconvert pass.  ``nuxelbayer2rgb`` remains available for RGB/RGBA
    outputs and stock bayer2rgb is the safe fallback when no plugin is
    installed.
    """
    calibration = calibration or DEFAULT_CALIBRATION
    props = ("black-level=%d white-level=%d red-gain=%.3f green-gain=%.3f "
             "blue-gain=%.3f" % (int(calibration["black_level"]),
                                 int(calibration["white_level"]),
                                 float(calibration["red_gain"]),
                                 float(calibration["green_gain"]),
                                 float(calibration["blue_gain"])))
    try:
        import gi
        gi.require_version("Gst", "1.0")
        from gi.repository import Gst
        if output_format == "NV12" and Gst.ElementFactory.find("nuxelnv12") is not None:
            return "nuxelnv12 %s name=demosaic" % props
        if Gst.ElementFactory.find("nuxelbayer2rgb") is not None:
            return "nuxelbayer2rgb %s name=demosaic" % props
    except Exception:
        pass
    return "bayer2rgb name=demosaic"


def _pipewire_sink_supports_bufferpool(Gst):
    """Return whether pipewiresink exposes the optional use-bufferpool flag.

    PipeWire's GStreamer plugin has carried this property on the target
    Fedora 43 stack, while older distributions (for example Ubuntu 24.04's
    GStreamer 1.24 / PipeWire 1.0 plugin used by CI) do not expose it.  The
    buffer-pool setting remains unchanged on the handset when available and is
    omitted only on stacks that cannot parse it.
    """
    probe = Gst.ElementFactory.make("pipewiresink", "nuxel-pipewire-probe")
    return bool(probe is not None and probe.find_property("use-bufferpool") is not None)


def _pipewire_sink_element(node_name, supports_bufferpool=True):
    """Render the pipewiresink launch fragment for the negotiated pipeline."""
    options = "pipewiresink name=pwsink mode=provide "
    if supports_bufferpool:
        options += "use-bufferpool=false "
    options += (
        "sync=false processing-deadline=0 "
        "stream-properties=\"props,node.name=%s,media.class=Video/Source,"
        "media.role=Camera,device.api=v4l2,api.v4l2.path=/dev/video0,"
        "api.v4l2.cap.driver=exynos9820-csis,api.v4l2.cap.card=Nuxel-RearMain,"
        "node.description=Nuxel-Camera\"" % node_name
    )
    return options


def build_pipeline(node_name="org.nuxel.Camera.main", width=WIDTH, height=HEIGHT,
                   output_format="NV12", orientation="clockwise", calibration=None,
                   include_pipewire=True):
    """Build appsrc -> calibrated native Bayer ISP -> NV12 -> PipeWire/fakesink.

    The qualified preview graph is deliberately small: appsrc, native C
    demosaic (or stock bayer2rgb fallback), videoconvert, optional explicit
    scale, output caps, then PipeWire.  Keeping orientation out of the hot
    preview graph is intentional; preview metadata carries orientation and
    GUI clients can rotate cheaply, while still/video media encodes apply the
    orientation explicitly.
    """
    calibration = calibration or DEFAULT_CALIBRATION
    import gi
    gi.require_version("Gst", "1.0")
    gi.require_version("GstApp", "1.0")
    from gi.repository import Gst
    Gst.init(None)
    fmt = output_format if output_format in ("NV12", "I420", "RGB", "BGR", "YUY2") else "NV12"
    out_w, out_h = int(width), int(height)
    dem = demosaic_element(calibration, fmt)
    pieces = [
        "appsrc name=src is-live=true format=time block=false max-buffers=1 "
        "leaky-type=2 max-bytes=0 caps=%s" % _bayer_caps(),
        dem,
    ]
    # nuxelnv12 already emits NV12; chroma conversion is only needed for RBG
    # outputs or when we fall back to the stock RGBA Bayer element.
    if not dem.startswith("nuxelnv12"):
        pieces.append("videoconvert name=color")
    if (out_w, out_h) != (WIDTH, HEIGHT):
        pieces.append("videoscale name=scale add-borders=false")
    pieces.append("video/x-raw,format=%s,width=%d,height=%d,framerate=30/1" %
                  (fmt, out_w, out_h))
    pieces.append("identity name=processed")
    if include_pipewire:
        pieces.append(_pipewire_sink_element(
            node_name, _pipewire_sink_supports_bufferpool(Gst)))
    else:
        pieces.append("fakesink name=dummy sync=false")
    pieces = [x for x in pieces if x]
    pipeline = Gst.parse_launch(" ! ".join(pieces))
    appsrc = pipeline.get_by_name("src")
    if appsrc is None:
        raise ProviderError("appsrc missing from pipeline")
    return pipeline, appsrc



NATIVE_ISP_BINARIES = (
    "/usr/libexec/nuxel/nuxel-isp",
    "/usr/libexec/nuxel/nuxel-isp-bin",
)


def _native_isp_binary():
    """Return the installed native ISP engine path, or None."""
    for p in NATIVE_ISP_BINARIES:
        if p and os.path.isfile(p) and os.access(p, os.X_OK):
            return p
    return None


def _native_engine_preferred():
    """The native engine is the qualified fast path; only disabled by policy."""
    return True


def _resolve_sensor_subdev(cal):
    """Return the live /dev/v4l-subdevN for a calibration profile's sensor."""
    sensor = str(cal.get("sensor", "")).strip().lower()
    if sensor:
        try:
            for node in sorted(os.listdir("/sys/class/video4linux")):
                if not node.startswith("v4l-subdev"):
                    continue
                try:
                    label = open("/sys/class/video4linux/%s/name" % node).read()
                except OSError:
                    continue
                if label.startswith(sensor + " "):
                    return "/dev/" + node
        except OSError:
            pass
    return str(cal.get("subdev", SENSOR_DEV))


_gpu_dmabuf_ok = True   # flipped off if the zero-copy RAW dmabuf path fails at init
_gpu_ok = None          # None = auto (probe), True/False = resolved


def _gpu_available():
    """Capability probe for the Mali-G76 Panfrost shader-ISP backend.

    The engine itself refuses to start (exit 1) if EGL/Panfrost init fails;
    the provider then falls back deterministically to the qualified CPU
    pipeline.  Auto mode is the production default: an explicit
    NUXEL_CAMERA_GPU=0 forces the CPU path, =1 forces the accelerated path.
    """
    global _gpu_ok
    if _gpu_ok is not None:
        return _gpu_ok
    env = os.environ.get("NUXEL_CAMERA_GPU", "").strip().lower()
    if env in ("0", "false", "no"):
        _gpu_ok = False
        return _gpu_ok
    if env in ("1", "true", "yes"):
        _gpu_ok = True
        return _gpu_ok
    try:
        _gpu_ok = os.path.exists("/dev/mali0") and os.path.exists("/dev/udmabuf")
    except OSError:
        _gpu_ok = False
    return _gpu_ok

def _engine_argv(isp_bin, node_name, width, height, calibration, frames, role):
    """Build one engine generation's argv under the runtime switch lease.

    Positional contract (nuxel-isp.c main): out_w out_h black white r g b
    node max_frames marker src_w src_h device.  Flags (--ae/--subdev/
    --src-fps/--out-fps/--idle-streamoff) are separated by the engine itself,
    so they never shift the positional indices.

    When nuxel-camera-runtime is installed the generation runs inside
    ``runtime --switch ROLE --command ...``: the runtime leases the sensor
    (fencing the kernel handoff, unbinding conflicting peers, verifying the
    approved manifest and refusing live previous owners) and passes the lease
    fd to the engine.  Without the runtime binary the engine opens its node
    directly (qualified Mission 12 rear-main path).
    """
    cal = calibration or load_role_calibration(role or DEFAULT_ROLE)
    argv = [
        isp_bin,
        str(int(width)), str(int(height)),
        str(int(cal["black_level"])), str(int(cal["white_level"])),
        "%.6f" % float(cal["red_gain"]), "%.6f" % float(cal["green_gain"]),
        "%.6f" % float(cal["blue_gain"]),
        node_name,
        str(int(frames or 0)),
        VERIFIED_MARKER,
        # Source capture geometry + node from the role profile (Mission 13:
        # five sensors, not just the hardcoded rear-main defaults).
        str(int(cal.get("width", WIDTH))), str(int(cal.get("height", HEIGHT))),
        str(cal.get("capture", "/dev/video0")),
    ]
    # Bounded native AE/AWB (Mission 12 Phase 2): opt-in via calibration so
    # the measured sensor ranges drive the real V4L2 exposure/gain controls.
    # The sensor subdevice number depends on which sensors are currently
    # bound, so resolve it by name when the profile names the sensor; only
    # fall back to the recorded path when no name matches.
    if cal.get("auto_exposure") or cal.get("auto_white_balance"):
        argv += ["--ae"]
        argv += ["--subdev", _resolve_sensor_subdev(cal)]
        # Mission 12: the engine re-resolves the live subdev by sensor name
        # after the runtime lease binds it, so a stale hint path can never
        # silently disable AE on a renumbered node.
        sensor = str(cal.get("sensor", "")).strip().lower()
        if sensor:
            argv += ["--sensor", sensor]
    # Mission 12 orientation normalization: one authoritative per-sensor
    # transform applied at the provider boundary so every consumer (GTK, PWA,
    # Snapshot portal) receives an upright stream without duplicate rotation.
    rot = str(cal.get("rot", "")).strip().lower()
    if not rot:
        orient = str(cal.get("orientation", "")).strip().lower()
        rot = {"clockwise": "cw", "counterclockwise": "ccw", "upside-down": "180"}.get(orient, "none")
    if rot in ("cw", "ccw", "180"):
        argv += ["--rot", rot]
    if cal.get("mirror"):
        argv += ["--mirror"]
    # Deliberate frame-rate conversion (Mission 12 Phase D): a source faster
    # than the 30 fps preview cadence (S5K3P9: 60 fps) is decimated by the
    # engine and accounted as intentional conversions.  A slower qualified
    # source (S5K4HA front auxiliary: 24 fps native) publishes at its true
    # cadence via --out-fps instead of being padded to 30.
    # Native cadence comes from the authoritative sensor-mode inventory
    # (the calibration ``fps`` key is only a fallback for an older profile).
    # The stale post-boot M16 profile note/override must never silently turn
    # the qualified S5K3P9 60 FPS mode into a permanent 30 FPS decimation.
    src_fps = int(round(float(calibration.get("sensor_fps")
                             or SENSOR_ROLES.get(role, (None, None, 0))[2])))
    if not src_fps:
        try:
            src_fps = int(cal.get("fps", 0) or 0)
        except (TypeError, ValueError):
            src_fps = 0
    env_fps = os.environ.get("NUXEL_CAMERA_FULL_FPS", "").strip().lower()
    gpu_mode = _gpu_available()
    # Accelerated pipeline is qualified for full-rate 60 fps; full FPS is the
    # default when the GPU path is active unless explicitly disabled.
    if env_fps in ("0", "false", "no"):
        full_fps = False
    elif env_fps in ("1", "true", "yes"):
        full_fps = True
    else:
        full_fps = gpu_mode
    if src_fps > 30 and not (gpu_mode and full_fps):
        argv += ["--src-fps", str(src_fps)]
    elif 0 < src_fps < 30:
        argv += ["--out-fps", str(src_fps)]
    # Unified front-camera preview contract (M23B R6 gate 4): COSMIC Camera's
    # gst pipeline negotiates one 1080x1920 NV12 @ 24 fps cadence for both
    # front roles.  The S5K3J1 front_main native 30 fps mode is deliberately
    # decimated to that contract so a role switch never breaks consumer
    # negotiation (front_aux already publishes at its true 24 fps cadence).
    if role == "front_main" and src_fps >= 30:
        argv += ["--out-fps", "24"]
    if src_fps > 30 and gpu_mode and full_fps:
        argv += ["--out-fps", str(src_fps)]
    if IDLE_STREAMOFF_SECONDS > 0:
        argv += ["--idle-streamoff", str(int(IDLE_STREAMOFF_SECONDS))]
    if gpu_mode:
        if cal.get('_role') == 'front_aux' or role == 'front_aux':
            # The engine logs the stable mode id for marker binding but never
            # rewrites a sensor register; the lease/provider ioctl owns it.
            argv += ['--mode-id', str(cal.get('_mode_id') or '4HA-A00')]
        # Prefer the zero-copy RAW path (VIDIOC_EXPBUF -> EGL GR88 import) so
        # the GPU reads sensor DMA-BUFs directly with no CPU staging copy.
        # If it cannot initialise, fall back deterministically to the
        # copied-RAW GPU upload path in the same generation loop.
        dmabuf_pref = os.environ.get("NUXEL_CAMERA_GPU_DMABUF", "1").strip() not in ("0", "false", "no")
        if dmabuf_pref and _gpu_dmabuf_ok:
            argv += ["--dmabuf"]
        else:
            argv += ["--gpu"]
    if role and os.path.isfile(RUNTIME_BIN) and os.access(RUNTIME_BIN, os.X_OK):
        return [RUNTIME_BIN, "--switch", role, "--command"] + argv
    return argv


def _wait_for_engine(proc):
    import subprocess
    while not privacy_blocked():
        try:
            return proc.wait(timeout=0.2)
        except subprocess.TimeoutExpired:
            continue
    # Unwind through the normal child termination and marker cleanup.
    raise _PrivacyRevoked()


def _run_native_engine(isp_bin, node_name, width, height, output_format,
                       orientation, calibration, frames, role=None):
    """Run one native engine generation and report honest results.

    The engine owns the capture node, demosaics with the integer-LUT path,
    publishes org.nuxel.Camera.main and refreshes the verified marker per
    frame.  This process supervises it and translates exit statistics into a
    (stats, stopped, rc, err) tuple so the caller can distinguish a clean
    shutdown request from a genuine engine crash or starvation exit.
    """
    import subprocess
    cal = calibration or load_role_calibration(role or DEFAULT_ROLE)
    role = role or cal.get("_role") or cal.get("role") or DEFAULT_ROLE
    argv = _engine_argv(isp_bin, node_name, width, height, cal, frames, role)
    clear_verified_marker()
    _ensure_capture_marker(True)
    _set_role_marker(role)
    proc = None
    stopped = False
    try:
        # The engine's live logs (AE convergence, idle gating, frame stats)
        # stream straight into the provider journal; the final "isp:" stats
        # line is duplicated on stdout by the engine for post-exit parsing.
        if privacy_blocked():
            raise _PrivacyRevoked()
        proc = subprocess.Popen(argv, stdout=subprocess.PIPE,
                                stderr=None)
        try:
            _wait_for_engine(proc)
        except _StopRequested:
            # SIGTERM/SIGINT arrived while the engine was streaming: shut the
            # child down cleanly and exit 0 (systemd must not mark the unit
            # failed just because the last camera client released it).
            stopped = True
            if proc.poll() is None:
                proc.terminate()
            try:
                proc.wait(timeout=5)
            except Exception:
                proc.kill()
                proc.wait()
        try:
            err = (proc.stdout.read() or b"").decode("utf-8", "replace") if proc.stdout else ""
        except _StopRequested:
            # A shutdown signal landed while draining the engine's stdout:
            # treat it as a clean stop instead of letting the exception escape.
            stopped = True
            err = ""
    finally:
        if proc is not None and proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except Exception:
                proc.kill()
                proc.wait()
        _ensure_capture_marker(False)
        _set_role_marker(None)
        clear_verified_marker()
    # Parse the engine's honest stats line: "isp: frames=N gaps=G wall=S fps=F"
    stats = {"frames": 0, "gaps": 0, "converted": 0, "src_frames": 0, "src_fps": 0,
             "fps": 0.0, "wall": 0.0, "output_format": "NV12",
             "orientation": orientation, "scale": [width, height],
             "role": role, "sensor": cal.get("sensor"),
             "calibration": cal, "seq_gaps": 0}
    marker_doc = _read_json(VERIFIED_MARKER, None)
    if isinstance(marker_doc, dict):
        stats["last_seq"] = marker_doc.get("seq")
    for line in err.splitlines():
        if line.startswith("isp:"):
            import re
            m = re.search(
                r"frames=(\d+) gaps=(\d+) converted=(\d+) src_frames=(\d+) "
                r"src_fps=(\d+) step=(\d+) wall=([0-9.]+) fps=([0-9.]+)", line)
            if m:
                stats["frames"] = int(m.group(1))
                stats["seq_gaps"] = int(m.group(2))
                stats["gaps"] = int(m.group(2))
                stats["converted"] = int(m.group(3))
                stats["src_frames"] = int(m.group(4))
                stats["src_fps"] = int(m.group(5))
                stats["step"] = int(m.group(6))
                stats["wall"] = float(m.group(7))
                stats["fps"] = float(m.group(8))
            else:
                m = re.search(r"frames=(\d+) gaps=(\d+) wall=([0-9.]+) fps=([0-9.]+)", line)
                if m:
                    stats["frames"] = int(m.group(1))
                    stats["seq_gaps"] = int(m.group(2))
                    stats["wall"] = float(m.group(3))
                    stats["fps"] = float(m.group(4))
    stats['mode_id'] = cal.get('_mode_id')
    stats['native_fps'] = cal.get('sensor_fps')
    stats['processed_fps'] = (stats.get('fps') or 0.0)
    try:
        stats['last_raw_sha256'] = None
    except (AttributeError, OSError, ValueError):
        stats['last_raw_sha256'] = None
    return stats, stopped, proc.returncode, err


def _supervise_native_engine(isp_bin, node_name, width, height, output_format,
                             orientation, calibration, frames, role):
    """Run engine generations under the runtime lease with bounded crash recovery.

    Each generation acquires the switch lease through nuxel-camera-runtime;
    when the engine exits on its own (crash, starvation after the 30 s
    timeout budget, or a completed one-shot frame count) the lease is released
    and a fresh generation re-acquires it.  A persistently failing sensor
    escalates to ProviderError so systemd can mark the unit failed instead of
    hot-looping forever.
    """
    max_consecutive = 8
    consecutive = 0
    restarts = 0
    while True:
        try:
            stats, stopped, rc, err = _run_native_engine(
                isp_bin, node_name, width, height, output_format, orientation,
                calibration, frames, role)
        except _PrivacyRevoked:
            if frames:
                raise ProviderError("camera privacy interrupted capture")
            print("camera privacy blocked, native engine released", file=sys.stderr, flush=True)
            try:
                while privacy_blocked():
                    time.sleep(0.25)
            except _StopRequested:
                return {"frames": 0, "stopped_by_signal": True, "restarts": restarts}
            print("camera privacy restored, reopening provider", file=sys.stderr, flush=True)
            continue
        if stopped:
            stats["restarts"] = restarts
            return stats
        # A one-shot bounded request that completed its frame budget is done.
        if rc == 0 and int(frames or 0) > 0:
            stats["restarts"] = restarts
            return stats
        consecutive += 1
        tail = " | ".join(err.strip().splitlines()[-3:]) if err else ""
        # Zero-copy RAW dmabuf path failed to initialise: fall back to the
        # copied-RAW GPU upload path for the next generation (deterministic,
        # no silent CPU demosaic downgrade).
        if _gpu_available() and (_gpu_dmabuf_ok or _gpu_ok) and "dmabuf" in err:
            globals()["_gpu_dmabuf_ok"] = False
            sys.stderr.write("nuxel-camera-provider: zero-copy RAW dmabuf init failed; "
                             "falling back to copied-RAW GPU upload path\n")
            sys.stderr.flush()
        elif _gpu_available() and "backend init failed" in err:
            # GPU/EGL could not initialise on this boot: deterministic CPU
            # fallback (the qualified pipeline), never a silent downgrade
            # from a working accelerated session.
            globals()["_gpu_ok"] = False
            sys.stderr.write("nuxel-camera-provider: GPU backend init failed; "
                             "falling back to the qualified CPU pipeline\n")
            sys.stderr.flush()
        sys.stderr.write(
            "nuxel-camera-provider: engine generation ended rc=%s (%s); "
            "restarting in 2s [%d/%d]\n" % (rc, tail, consecutive, max_consecutive))
        sys.stderr.flush()
        if consecutive >= max_consecutive:
            raise ProviderError(
                "native ISP engine failed %d consecutive generations; last rc=%s: %s"
                % (consecutive, rc, tail))
        try:
            time.sleep(2)
        except _StopRequested:
            # A shutdown request arrived during the restart backoff: unwind
            # cleanly instead of letting the signal exception escape as a
            # traceback + failed unit.
            stats["stopped_by_signal"] = True
            stats["restarts"] = restarts
            return stats
        restarts += 1


def _install_shutdown_handlers():
    def _raise_stop(signum, frame):
        raise _StopRequested
    for sig in (signal.SIGTERM, signal.SIGINT):
        try:
            signal.signal(sig, _raise_stop)
        except (ValueError, OSError):
            pass


CAMERA_STAGING_DIR = os.environ.get("NUXEL_CAMERA_STAGING_DIR") or "/var/lib/nuxel/media/.staging"


def ensure_camera_staging_dir(path=None):
    """Provision the shared same-filesystem staging dir for long recordings.

    Mission 15: the native GTK camera runs as the unprivileged session user
    and cannot write into the root-owned media store.  The root provider
    creates the staging directory ``root:nuxel 0770`` so the app can
    finalize an MP4 there and the bridge can atomically move it into the
    canonical store by name (CameraCaptureFile) without a giant D-Bus payload.
    (No sticky bit: the bridge, a member of group nuxel, must be able to
    rename/unlink the staged file when it atomically moves it into place.)
    """
    d = path or CAMERA_STAGING_DIR
    try:
        os.makedirs(d, mode=0o770, exist_ok=True)
        try:
            import grp
            gid = grp.getgrnam("nuxel").gr_gid
        except (KeyError, ImportError):
            gid = -1
        try:
            st = os.stat(d)
            if st.st_uid != 0 or (gid >= 0 and st.st_gid != gid):
                os.chown(d, 0, gid if gid >= 0 else st.st_gid)
            os.chmod(d, 0o770)
        except OSError:
            pass
        return d
    except OSError:
        return None


def _validate_role_startup(role, calibration):
    """Fail-closed startup validation for one provider generation.

    No ioctl, module load, sysfs write or frame is touched here.  This only
    proves that the installed role, calibration, capture path, privacy policy
    and approved runtime manifest are mutually consistent before the engine is
    spawned.  The root runtime keeps the authoritative loaded-stack check; this
    provider-side check catches stale packaging and gives systemd a bounded,
    diagnosable failure instead of an engine restart loop.
    """
    if role not in SENSOR_ROLES:
        raise ProviderError("unknown camera role %r" % role)
    profile_name, expected_sensor = SENSOR_ROLES[role][:2]
    cal = calibration or {}
    if str(cal.get("role", "")).strip() != role:
        raise ProviderError("role %s calibration identity mismatch" % role)
    if str(cal.get("sensor", "")).strip().upper() != expected_sensor:
        raise ProviderError("role %s sensor identity mismatch" % role)
    capture = str(cal.get("capture", "")).strip()
    if not capture or not os.path.exists(capture):
        raise ProviderError("role %s capture node %r is unavailable" % (role, capture))
    if privacy_blocked():
        raise ProviderError("camera privacy policy blocks capture (%s)" % PRIVACY_POLICY)
    manifest_path = os.environ.get("NUXEL_CAMERA_RUNTIME_APPROVAL") or "/etc/nuxel/camera/runtime-approved.json"
    manifest = _read_json(manifest_path, None)
    if not isinstance(manifest, dict) or not manifest:
        raise ProviderError("runtime-approved.json is missing or malformed")
    key_map = {"s5k2l4": "2l4", "s5k3p9": "3p9", "s5k3m3": "3m3",
               "s5k3j1": "3j1", "s5k4ha": "4ha"}
    key = profile_name.split("-", 1)[0]
    if key in key_map and not manifest.get(key_map[key]):
        raise ProviderError("runtime-approved.json does not approve %s" % key_map[key])


def run_provider(device="/dev/video0", node_name="org.nuxel.Camera.main",
                 frames=0, out=None, output_format="NV12",
                 scale_width=WIDTH, scale_height=HEIGHT,
                 orientation=None, calibration_path=DEFAULT_CALIBRATION_PATH,
                 role=None):
    _install_shutdown_handlers()
    ensure_camera_staging_dir()
    # Fail closed on the root-owned privacy policy before any hardware is
    # touched (Mission 13: this gate now also covers the native engine path).
    if privacy_blocked():
        raise ProviderError("camera privacy policy blocks capture (%s)" % PRIVACY_POLICY)
    role = (role or DEFAULT_ROLE).strip()
    if role not in SENSOR_ROLES:
        raise ProviderError("unknown camera role %r" % role)
    calibration = load_role_calibration(role)
    mode_id = os.environ.get("NUXEL_CAMERA_MODE_ID") or CAPABILITY_DEFAULTS[role]
    mode = _modes(mode_id)
    if role == "front_aux":
        mode = _front_aux_mode(mode_id)
    elif mode.get("role") != role:
        raise ProviderError("mode %s belongs to %s, not %s"
                            % (mode_id, mode.get("role"), role))
    if not mode.get("production_exposed"):
        raise ProviderError("mode %s is gated/not production-selectable" % mode_id)
    calibration["_mode_id"] = mode_id
    calibration["dimensions"] = [int(mode["width"]), int(mode["height"])]
    calibration["stream"] = _role_formats(mode)
    calibration["sensor_fps"] = float(mode["native_sensor_fps"])
    orientation = orientation or calibration["orientation"]
    # Entry readiness is deliberately side-effect free: run_provider() is
    # called by systemd on every start, and the engine itself will open the
    # capture node only after a consumer links.  Validate the local files and
    # approved manifest before importing GStreamer or touching any device so a
    # stale or mismatched artifact fails closed immediately (and cheaply).
    _validate_role_startup(role, calibration)
    # Prefer the calibration's output scale so the sustained preview matches
    # the qualified target (rear: 1920x1080, front roles: portrait 1080x1920),
    # unless the caller passed an explicit narrower resolution.
    if scale_width == WIDTH and scale_height == HEIGHT:
        scale_width = int(calibration.get("scale_width", WIDTH))
        scale_height = int(calibration.get("scale_height", HEIGHT))
    isp_bin = _native_isp_binary()
    if isp_bin and _native_engine_preferred():
        return _supervise_native_engine(isp_bin, node_name, scale_width,
                                        scale_height, output_format, orientation,
                                        calibration, frames, role)
    if role != "rear_main":
        raise ProviderError(
            "role %s requires the native ISP engine (nuxel-isp not installed)" % role)
    import gi
    gi.require_version("Gst", "1.0")
    gi.require_version("GstApp", "1.0")
    from gi.repository import Gst
    pipeline, appsrc = build_pipeline(
        node_name, scale_width, scale_height, output_format, orientation, calibration)
    processed = pipeline.get_by_name("processed")
    pending = {}
    lock = __import__("threading").Lock()
    stats = {"frames": 0, "first_wall_ns": None, "last_wall_ns": None,
             "first_pts_ns": None, "last_pts_ns": None, "max_gap_ns": 0}

    def on_processed(pad, info):
        buf = info.get_buffer()
        now = time.monotonic_ns()
        if stats["first_wall_ns"] is None:
            stats["first_wall_ns"] = now
        if stats["last_wall_ns"] is not None:
            stats["max_gap_ns"] = max(stats["max_gap_ns"], now - stats["last_wall_ns"])
        stats["last_wall_ns"] = now
        stats["frames"] += 1
        if buf is not None:
            if stats["first_pts_ns"] is None:
                stats["first_pts_ns"] = buf.pts
            stats["last_pts_ns"] = buf.pts
        with lock:
            frame = pending.pop(buf.pts, None) if buf is not None else None
        if frame is not None:
            write_verified_marker(frame[0], frame[1], frame[2], calibration)
        return Gst.PadProbeReturn.OK

    processed.get_static_pad("src").add_probe(Gst.PadProbeType.BUFFER, on_processed)
    clear_verified_marker()

    # Resolve the sensor subdev by live name: v4l-subdev numbers renumber
    # across module reloads/rebinds, so the calibration's historical path can
    # point at another sensor after a reboot.  Never trust a stale node.
    source = Raw10Source(device, sensor_dev=_resolve_sensor_subdev(calibration),
                         csis_dev=calibration.get("csis_dev", CSIS_DEV))
    raw_seen = 0
    prev_seq = None
    seq_gaps = 0
    session_generation = source.session_generation = hashlib.sha256(
        ('%d:%d:%s' % (os.getpid(), time.monotonic_ns(), mode_id)).encode()).hexdigest()[:16]
    try:
        source.mode_id = mode_id
        source.open(mode=mode)
        # The sensor control API is applied against the sensor subdevice, not
        # the capture node (the capture node has no control handler and would
        # return ENOTTY).  Failure is intentionally non-fatal: preview still
        # uses the calibrated software bypass and records the condition.
        if pipeline.set_state(Gst.State.PLAYING) == Gst.StateChangeReturn.FAILURE:
            raise ProviderError("provider pipeline could not start")
        source.start()
        if os.path.exists(calibration_path):
            try:
                source.configure(calibration)
            except OSError:
                pass
        captured = 0
        first_ts = None
        while frames == 0 or captured < frames:
            raw_view, seq, ts_us = source.read_frame_view()
            if prev_seq is not None and seq != prev_seq + 1:
                seq_gaps += max(0, seq - prev_seq - 1)
            prev_seq = seq
            raw_seen += 1
            msg = pipeline.get_bus().pop_filtered(Gst.MessageType.ERROR)
            if msg:
                raise ProviderError(str(msg.parse_error()[0]))
            if first_ts is None:
                first_ts = ts_us
            pts = (ts_us - first_ts) * 1000
            with lock:
                pending[pts] = (seq, ts_us, raw_view)
                while len(pending) > 4:
                    del pending[next(iter(pending))]
            if out is not None and captured == 0 and not out.exists():
                out.mkdir(mode=0o700)
                with open(out / "frame0.raw", "wb") as fh:
                    fh.write(bytes(raw_view))
            try:
                buf = Gst.Buffer.new_wrapped(raw_view)
            except TypeError:
                buf = Gst.Buffer.new_wrapped(bytes(raw_view))
            buf.pts = buf.dts = pts
            buf.duration = Gst.SECOND // 30
            if appsrc.emit("push-buffer", buf) != __import__("gi").repository.Gst.FlowReturn.OK:
                raise ProviderError("provider rejected captured frame")
            captured += 1
    except _StopRequested:
        pass
    finally:
        source.stop()
        pipeline.set_state(Gst.State.NULL)
        source.close()
        clear_verified_marker()
    return {"raw_frames": raw_seen, "seq_gaps": seq_gaps, "session_generation": session_generation,
            **stats, "calibration": calibration, "output_format": output_format,
            "scale": [scale_width, scale_height], "orientation": orientation}


def capture_photo(device="/dev/video0", output_path=None, rotate=None,
                  calibration_path=DEFAULT_CALIBRATION_PATH, quality=None, role=None,
                  mode_id=None):
    """Capture one physical RAW10 frame and encode a real JPEG still.

    The JPEG is produced by the GStreamer JPEG encoder after the same software
    Bayer demosaic, calibration, scaling, orientation and RGB/YUV path used by
    preview.  No raw bytes are returned as a fake image.
    """
    import gi
    gi.require_version("Gst", "1.0")
    gi.require_version("GstApp", "1.0")
    from gi.repository import Gst
    Gst.init(None)
    # Mission 12: the saved still must carry exactly the provider-boundary
    # orientation of the live preview.  Prefer the role profile (same file the
    # native engine consumes); fall back to the legacy single-calibration path.
    calibration = load_role_calibration(role) if role else load_calibration(calibration_path)
    role = role or calibration.get("role") or DEFAULT_ROLE
    mode_id = mode_id or os.environ.get("NUXEL_CAMERA_MODE_ID") or CAPABILITY_DEFAULTS.get(role)
    mode = _front_aux_mode(mode_id) if role == "front_aux" else (
        _modes(mode_id) if mode_id else None)
    if mode and mode.get("role") != role:
        raise ProviderError("photo mode %s belongs to %s" % (mode_id, mode.get("role")))
    if mode and not mode.get("production_exposed"):
        raise ProviderError("photo mode %s is not installed/qualified for production" % mode_id)
    if mode:
        pre_w, pre_h = int(mode["width"]), int(mode["height"])
    else:
        pre_w = int(calibration.get("width", WIDTH))
        pre_h = int(calibration.get("height", HEIGHT))
    # Full-resolution photo means the selected native source, not preview upscale.
    w, h = (pre_h, pre_w) if str(calibration.get("orientation", "")).lower() in (
        "clockwise", "counterclockwise") else (pre_w, pre_h)
    if not rotate:
        rotmap = {"clockwise": "cw", "counterclockwise": "ccw", "180": "180",
                  "none": "none", "upside-down": "180"}
        rotate = rotmap.get(str(calibration.get("orientation", "")).lower(), "none")
    flip = {"cw": "clockwise", "ccw": "counterclockwise",
            "180": "rotate-180", "none": "none", "upside-down": "rotate-180"}.get(rotate, "none")
    mirror = bool(calibration.get("mirror"))
    import tempfile
    out = output_path or os.path.join(tempfile.mkdtemp(prefix="nuxel-photo-"), "photo.jpg")
    # Demosaic at the role's real source geometry, orient (and optionally
    # mirror) to upright, then scale to the profile's qualified target so the
    # JPEG matches the preview stream exactly.
    if w <= 0 or h <= 0:
        raise ProviderError("photo geometry must be positive")
    mirror_stage = "! videoflip name=mirr method=horizontal-flip " if mirror else ""
    photo_desc = (
        "appsrc name=src is-live=true format=time block=false max-buffers=2 "
        f"caps={_bayer_caps()} ! " + demosaic_element(calibration, "RGB") +
        " ! videoconvert name=color "
        f"! videoflip name=orient method={flip} "
        + mirror_stage +
        "! videoscale name=scale "
        f"! video/x-raw,format=RGB,width={int(w)},height={int(h)} "
        f"! jpegenc name=jpeg quality={int(quality or calibration['jpeg_quality'])} "
        f"! filesink name=sink location={out}")
    pipeline = Gst.parse_launch(photo_desc)
    appsrc = pipeline.get_by_name("src")
    # Resolve the sensor subdev by live name: v4l-subdev numbers renumber
    # across module reloads/rebinds, so the calibration's historical path can
    # point at another sensor after a reboot.  Never trust a stale node.
    source = Raw10Source(device, sensor_dev=_resolve_sensor_subdev(calibration),
                         csis_dev=calibration.get("csis_dev", CSIS_DEV))
    source.role = role
    source.mode_id = mode_id
    source.open(mode=mode)
    pipeline.set_state(Gst.State.PLAYING)
    source.start()
    if os.path.exists(calibration_path):
        try:
            source.configure(calibration)
        except OSError:
            pass
    try:
        # Drop one ramp frame, then encode a fresh stable frame.
        source.read_frame(5000)
        raw, seq, ts_us = source.read_frame(5000)
        buf = Gst.Buffer.new_wrapped(raw)
        buf.pts = buf.dts = ts_us * 1000
        buf.duration = max(1, int(Gst.SECOND / max(float(mode["native_sensor_fps"]), 1.0)))
        appsrc.emit("push-buffer", buf)
        appsrc.emit("end-of-stream")
        bus = pipeline.get_bus()
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            msg = bus.timed_pop_filtered(100_000_000, Gst.MessageType.EOS | Gst.MessageType.ERROR)
            if msg is None:
                continue
            if msg.type == Gst.MessageType.ERROR:
                raise ProviderError("photo pipeline error: %s" % msg.parse_error()[0])
            break
        else:
            raise ProviderError("photo pipeline timed out")
    finally:
        source.stop()
        pipeline.set_state(Gst.State.NULL)
        source.close()
        clear_verified_marker()
    if not os.path.exists(out) or os.path.getsize(out) < 1024:
        raise ProviderError("photo was not written")
    return out


def _native_demosaic_available():
    try:
        import gi
        gi.require_version("Gst", "1.0")
        from gi.repository import Gst
        Gst.init(None)
        return bool(Gst.ElementFactory.find("nuxelnv12") or
                    Gst.ElementFactory.find("nuxelbayer2rgb"))
    except Exception:
        return False


def selftest_payload():
    return {
        "device": "/dev/video0",
        "sensor": "S5K2L4", "driver": "exynos9820-csis",
        "node_name": "org.nuxel.Camera.main",
        "width": WIDTH, "height": HEIGHT, "fourcc": "BA10",
        "bayer": "grbg10le", "software_isp": True,
        "calibration_path": DEFAULT_CALIBRATION_PATH,
        "default_calibration": DEFAULT_CALIBRATION,
        "privacy_blocked": privacy_blocked(),
        "native_demosaic": _native_demosaic_available(),
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--device", default="/dev/video0")
    ap.add_argument("--node-name", default="org.nuxel.Camera.main")
    ap.add_argument("--frames", type=int, default=0)
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--format", dest="output_format", default="NV12",
                    choices=("NV12", "I420", "RGB", "BGR", "YUY2"))
    ap.add_argument("--width", type=int, default=WIDTH)
    ap.add_argument("--height", type=int, default=HEIGHT)
    ap.add_argument("--orientation", choices=("clockwise", "counterclockwise", "180", "none"))
    ap.add_argument("--calibration", default=DEFAULT_CALIBRATION_PATH)
    ap.add_argument("--role", default=os.environ.get("NUXEL_CAMERA_ROLE") or "rear_main",
                    choices=tuple(SENSOR_ROLES),
                    help="qualified physical sensor role to lease and stream")
    ap.add_argument("--photo", help="write one real JPEG still to this path")
    ap.add_argument("--out", help="optional private diagnostic directory")
    ap.add_argument("--selftest-json", action="store_true")
    args = ap.parse_args(argv)
    if args.selftest or args.selftest_json:
        print(json.dumps(selftest_payload(), sort_keys=True))
        return 0
    try:
        if args.photo:
            print(capture_photo(args.device, args.photo, args.orientation, args.calibration, role=args.role))
            return 0
        result = run_provider(args.device, args.node_name, args.frames,
                              Path(args.out) if args.out else None,
                              args.output_format, args.width, args.height,
                              args.orientation, args.calibration, role=args.role)
        print(json.dumps(result, sort_keys=True))
    except _StopRequested:
        # Mission 12: a SIGTERM/SIGINT against the streaming daemon is a clean
        # stop request, not a crash.  Report it honestly and exit zero so the
        # service manager never marks an intentional shutdown as failed.
        print(json.dumps({"stopped_by_signal": True}, sort_keys=True))
        return 0
    except (ProviderError, OSError) as exc:
        sys.exit("camera provider failed: %s" % exc)
    return 0


if __name__ == "__main__":
    sys.exit(main())
