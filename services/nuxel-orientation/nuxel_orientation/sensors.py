"""Sensor decoding for orientation (no writes, no daemons).

Decodes a VERIFIED sensor source into a display-native gravity vector. Two real
sources are supported behind a common interface:

* ``IIOAccelSource`` — raw IIO accelerometer channels read straight from sysfs.
* ``SensorProxySource`` — iio-sensor-proxy's ``net.hadess.SensorProxy`` D-Bus
  service (``HasAccelerometer`` / ``AccelerometerOrientation``).

The mount matrix is applied in :func:`apply_mount_matrix`. The exact matrix and
gravity convention are ``calibration_status=unverified`` until an owner tilts
the handset and confirms the mapping — this module never fabricates a reading.
"""

from __future__ import annotations

import glob
import os
import time

# 1 g in m/s^2 — the standard-gravity magnitude used to normalise a raw vector.
G_MS2 = 9.80665


def apply_mount_matrix(reading, matrix):
    """Map a sensor-axes vector ``(x, y, z)`` through a 3x3 row-major matrix.

    Returns the display-native vector ``(x', y', z')``. An absent/short matrix
    falls back to the identity, which is safe (still ``unverified``) but never
    a silent guess about the real hardware mounting.
    """
    if not isinstance(matrix, (list, tuple)) or len(matrix) != 9:
        matrix = (1, 0, 0, 0, 1, 0, 0, 0, 1)
    x, y, z = (float(v) for v in reading)
    m = [float(v) for v in matrix]
    nx = m[0] * x + m[1] * y + m[2] * z
    ny = m[3] * x + m[4] * y + m[5] * z
    nz = m[6] * x + m[7] * y + m[8] * z
    return (nx, ny, nz)


def gravity_magnitude(vec):
    from math import hypot
    return hypot(*vec)


class SourceUnavailable(Exception):
    """The sensor source exists as a concept but cannot produce a reading now."""


class SensorReading:
    """One display-native gravity sample plus its provenance."""

    __slots__ = ("x", "y", "z", "source", "available", "reason", "gyro")

    def __init__(self, x, y, z, source="unknown", available=True, reason=""):
        self.x = float(x)
        self.y = float(y)
        self.z = float(z)
        self.source = source
        self.available = bool(available)
        self.reason = reason
        self.gyro = None

    def vector(self):
        return (self.x, self.y, self.z)

    def as_dict(self):
        return {
            "x": self.x, "y": self.y, "z": self.z,
            "magnitude": gravity_magnitude((self.x, self.y, self.z)),
            "source": self.source,
            "available": self.available,
            "reason": self.reason,
            "gyro": list(self.gyro) if self.gyro else None,
        }


class IIOAccelSource:
    """Read the first matching IIO accelerometer device under a root."""

    def __init__(self, root="/", name_hints=None, channels=None,
                 scale_files=None, matrix=None):
        self.root = root.rstrip("/") or "/"
        self.name_hints = name_hints or ("accel",)
        self.channels = channels or (
            "in_accel_x_raw", "in_accel_y_raw", "in_accel_z_raw")
        self.scale_files = scale_files or ("in_accel_scale", "in_accel_x_scale")
        self.matrix = matrix

    def _device(self):
        for dev in sorted(glob.glob(self.root + "/sys/bus/iio/devices/iio:device*")):
            try:
                with open(os.path.join(dev, "name")) as f:
                    name = f.read().strip()
            except OSError:
                continue
            if any(hint and hint.lower() in name.lower() for hint in self.name_hints):
                return dev
        return None

    def _scale(self, dev):
        for fn in self.scale_files:
            try:
                with open(os.path.join(dev, fn)) as f:
                    val = float(f.read().strip())
                if val > 0:
                    return val
            except (OSError, ValueError):
                continue
        return None

    def read(self):
        dev = self._device()
        if dev is None:
            raise SourceUnavailable("no matching IIO accelerometer device")
        raw = []
        for ch in self.channels:
            path = os.path.join(dev, ch)
            try:
                with open(path) as f:
                    raw.append(int(f.read().strip()))
            except (OSError, ValueError):
                raise SourceUnavailable("IIO channel unreadable: %s" % ch)
        scale = self._scale(dev)
        # When no scale is exposed we cannot convert to m/s^2 honestly.
        if scale is None:
            raise SourceUnavailable("IIO accelerometer has no readable scale")
        x, y, z = (v * scale for v in raw)
        x, y, z = apply_mount_matrix((x, y, z), self.matrix)
        return SensorReading(x, y, z, source="iio-accel:" + os.path.basename(dev))


# ---------------------------------------------------------------------------
# Sensor-hub control (S10+ BCM47752 + LSM6DSO)
# ---------------------------------------------------------------------------
#
# The accelerometer behind the Broadcom SSP hub is not a normal IIO device:
# ``/sys/class/sensors/accelerometer_sensor/raw_data`` stays ``0,0,0`` until
# userspace (a) brings the MCU out of shutdown and (b) sets the accelerometer
# enable bit in ``/sys/class/sensors/ssp_sensor/enable``.  Android's vendor
# ``lhd`` daemon normally performs the BBD/LHD patch handshake.  Nuxel cannot
# fabricate that handshake, but it *must* drive the two kernel interfaces that
# do exist so a working LHD runtime, when present, starts streaming without a
# manual shell command.  Every operation below is a real kernel interface; no
# synthetic reading is ever produced.

HUB_RAW_DATA = "/sys/class/sensors/accelerometer_sensor/raw_data"
HUB_ENABLE = "/sys/class/sensors/ssp_sensor/enable"
HUB_MCU_POWER = "/sys/class/sec/sensorhub/mcu_power"
HUB_BBD_CONTROL = "/dev/bbd_control"
HUB_LHD_PATHS = ("/vendor/bin/hw/lhd", "/vendor/bin/lhd")
HUB_LINKER_PATHS = ("/system/bin/linker64",)

def _read_text_file(path):
    try:
        with open(path, "r") as f:
            return f.read().strip()
    except OSError:
        return ""


def parse_raw_gravity(raw):
    """Parse ``x,y,z`` or ``x;y;z`` into a tuple, or return ``None``."""
    try:
        parts = [p.strip() for p in str(raw).replace(";", ",").split(",")]
        if len(parts) < 3:
            return None
        from math import isfinite
        values = (float(parts[0]), float(parts[1]), float(parts[2]))
        return values if all(isfinite(v) for v in values) else None
    except (TypeError, ValueError):
        return None


class SensorHubControl:
    """Observe the S10+ sensor hub without owning hardware initialization.

    The native bridge/kernel own initialization and streaming. This class
    must never emit ESW:READY, manipulate enable bits, or start Android lhd.
    A nonzero raw vector alone is not proof of continuing hardware freshness.
    """

    def __init__(self, root="/", raw_path=None, enable_path=None,
                 power_path=None, bbd_control_path=None, lhd_paths=None,
                 linker_paths=None, startup_timeout_ms=1500,
                 retry_interval_ms=30000, enable_bit=1, auto_start=True):
        self.root = (root or "/").rstrip("/")
        self.raw_path = raw_path or HUB_RAW_DATA
        self.enable_path = enable_path or HUB_ENABLE
        self.power_path = power_path or HUB_MCU_POWER
        self.bbd_control_path = bbd_control_path or HUB_BBD_CONTROL
        self.lhd_paths = tuple(lhd_paths or HUB_LHD_PATHS)
        self.linker_paths = tuple(linker_paths or HUB_LINKER_PATHS)
        self.startup_timeout_ms = max(0, int(startup_timeout_ms))
        self.retry_interval_ms = max(0, int(retry_interval_ms))
        self.enable_bit = int(enable_bit)
        self.auto_start = bool(auto_start)
        self._last_attempt = 0.0
        self._last_status = None
        # Reading /sys/class/sensors/ssp_sensor/nuxel_hub_diag triggers a
        # kernel pr_info line (nuxel_ssp_bcm_diag) on every read.  The
        # orientation daemon calls status() on every auto sample (5 Hz), so an
        # uncached diag read floods dmesg and wastes kernel time.  Cache ONLY
        # the diagnostic line for a short TTL; ``raw_data``/``enable`` are
        # always read fresh so a sample is never hidden or invented.
        self._diag_cache_text = None
        self._diag_cache_at = 0.0
        self.diag_cache_seconds = 5.0

    def _hub_diag(self, refresh=False):
        now = time.monotonic()
        if (not refresh and self._diag_cache_text is not None
                and now - self._diag_cache_at < self.diag_cache_seconds):
            return self._diag_cache_text
        text = _read_text_file(
            self._p("/sys/class/sensors/ssp_sensor/nuxel_hub_diag"))
        self._diag_cache_text = text
        self._diag_cache_at = now
        return text

    def _p(self, path):
        if not path:
            return path
        if self.root and self.root != "/":
            return os.path.join(self.root, path.lstrip("/"))
        return path

    def _present(self, paths):
        for path in paths:
            if os.path.exists(self._p(path)):
                return self._p(path)
        return None

    def status(self):
        raw = _read_text_file(self._p(self.raw_path))
        gravity = parse_raw_gravity(raw)
        magnitude = gravity_magnitude(gravity) if gravity else 0.0
        raw_live = bool(gravity and magnitude >= 1.0)
        enable_raw = _read_text_file(self._p(self.enable_path))
        try:
            enable_bits = int(enable_raw, 10)
        except (TypeError, ValueError):
            enable_bits = None
        power_raw = _read_text_file(self._p(self.power_path))
        lhd = self._present(self.lhd_paths)
        linker = self._present(self.linker_paths)
        hub_diag = self._hub_diag()
        # The kernel's one-line diagnostic is the only way to distinguish a
        # sleeping hub from a driver that could not be probed.  Parse only the
        # literal counters; never infer a reset/power state from flags we did
        # not read.
        diag = _hub_diag_state(hub_diag)
        blocked = _hub_diag_block_reason(diag, self.enable_bit)
        if blocked:
            raw_live = False
        reason = blocked or ""
        if not raw_live and not blocked:
            if os.path.exists(self._p(self._native_bridge_abi_path())):
                # PWNAGE-SSP kernel present: the native bridge owns the
                # transport; lhd is irrelevant.  Never blame a missing vendor
                # daemon for a hub that the kernel itself is driving.
                reason = ("BCM47752 MCU is not streaming after the kernel "
                          "bring-up (see nuxel_hub_diag / nuxel-ssp-bridge log)")
            elif not lhd:
                reason = ("vendor Android lhd daemon is not installed; the "
                          "BCM47752 MCU cannot receive its BBD/LHD patch")
            elif not linker:
                reason = ("vendor lhd is present but /system/bin/linker64 is "
                          "missing; the Android/Bionic runtime is incomplete")
            elif enable_bits is not None and not (enable_bits & self.enable_bit):
                reason = "accelerometer enable bit is clear on the sensor hub"
            else:
                reason = ("sensor-hub MCU is not streaming (kernel SSP chip-ID "
                          "or BBD transport did not come up)")
        return {
            "raw_data": raw or "unavailable",
            "raw_live": raw_live,
            "gravity": list(gravity) if gravity else None,
            "magnitude": magnitude,
            "accelerometer_enabled": bool(
                enable_bits is not None and (enable_bits & self.enable_bit)),
            "enable_bits": enable_bits,
            "mcu_powered": power_raw == "1",
            "lhd_present": bool(lhd),
            "native_bridge_abi": os.path.exists(
                self._p(self._native_bridge_abi_path())),
            "hub_diag": hub_diag,
            "snapshot_blocked_reason": blocked,
            "mcu_resetting": diag.get("resetting") == "1",
            "mcu_shutdown": diag.get("shutdown") == "1",
            "lhd_path": lhd,
            "android_linker_present": bool(linker),
            "streaming": raw_live,
            "reason": reason,
        }

    def ensure_streaming(self, force=False):
        """Verify a real sample; never synthesise hub readiness (sensor only).

        The single authoritative owner of BCM47752 initialization is the
        kernel itself via the PWNAGE-SSP ``nuxel_bringup`` sysfs, driven by
        ``nuxel-ssp-bridge.service``.  The orientation daemon is a *consumer*
        of real sensor data, not an initialization owner, and must not race
        the bridge or the kernel by writing control strings or enable bits.

        PREMATURE READINESS REMOVED: the historic path that wrote ``ESW:READY``
        into /dev/bbd_control (and OR-ed the accelerometer enable bit) is gone.
        ``ESW:READY`` is a daemon notification that queues the kernel MCU-ready
        worker, which can power/reset the hub; emitting it without a verified
        firmware/app readiness condition is precisely the hazard the SSP
        protocol report forbids.  When the native bridge ABI is present the
        kernel/bridge own bring-up and this method only observes the result.
        """
        # The config flag auto_start=False is a pure diagnostic/read-only
        # probe: never wait for a stream that this caller is not allowed to
        # request.  The real initialization owner is nuxel-ssp-bridge.service;
        # orientationd only observes its kernel-visible result.
        now = time.monotonic()
        # A previous successful read is not a permanent streaming lease.
        # Always observe the current node, including within the retry window.
        if not self.auto_start:
            current = self.status()
            self._last_status = current
            return current
        current = self.status()
        if not force and current.get("streaming"):
            self._last_status = current
            return current
        if not force and self._last_attempt and (
                (now - self._last_attempt) * 1000.0 < self.retry_interval_ms):
            self._last_status = current
            return current
        self._last_attempt = now

        # Native bridge ABI: the kernel owns initialization.  Observe only.
        native = self._native_bridge_abi_path()
        if native and os.path.exists(self._p(native)):
            # Give a just-started bridge/kernel a bounded moment to stream,
            # then report the truthful current state (honestly unavailable
            # while raw_data remains zero).  No control writes are made here.
            deadline = time.monotonic() + self.startup_timeout_ms / 1000.0
            status = self.status()
            while not status.get("streaming") and time.monotonic() < deadline:
                time.sleep(0.05)
                status = self.status()
            if not status.get("streaming"):
                status["reason"] = (
                    "BCM47752 MCU is not streaming after kernel bring-up "
                    "(see nuxel_hub_diag / nuxel-ssp-bridge log)")
            self._last_status = status
            return status

        # Legacy path (no native bridge ABI): the vendor lhd runtime would be
        # the only thing able to patch the MCU; without it there is nothing
        # this daemon can safely do.  Report unavailable, never write control.
        before = self.status()
        if before.get("streaming"):
            self._last_status = before
            return before
        if not before.get("lhd_present") or not before.get("android_linker_present"):
            before["reason"] = (
                before.get("reason")
                or "native bridge ABI absent and vendor lhd runtime missing; "
                   "sensor-hub initialization is not owned by this service")
        self._last_status = before
        return before

    def _native_bridge_abi_path(self):
        return "/sys/class/sensors/ssp_sensor/nuxel_bringup"


def _hub_diag_state(diag_text):
    """Parse only the literal key=value fields emitted by nuxel_hub_diag.

    The kernel diagnostic is one whitespace-separated line.  A missing or
    malformed line must not be mistaken for a live or dead hub.
    """
    out = {}
    for token in str(diag_text or "").split():
        if "=" in token:
            key, value = token.split("=", 1)
            if key in ("mcu_probe", "shutdown", "resetting", "sensor_state",
                       "enable", "shub_irq"):
                out[key] = value
    return out


def _hub_diag_block_reason(diag, enable_bit):
    """Reject snapshots contradicted by explicit kernel hub state.

    A clear diagnostic is not proof of freshness: a per-sample timestamp
    or event sequence is still needed. Missing legacy diagnostics are
    left unknown rather than invented.
    """
    if diag.get("mcu_probe") == "0":
        return "sensor-hub MCU is not probed"
    if diag.get("resetting") == "1":
        return "sensor-hub MCU is resetting"
    if diag.get("shutdown") == "1":
        return "sensor-hub MCU is shut down"
    try:
        enabled = int(diag.get("enable", ""), 0)
    except (TypeError, ValueError):
        return ""
    if not (enabled & enable_bit):
        return "accelerometer enable bit is clear on the sensor hub"
    return ""


def hub_control_from_config(config=None, root="/"):
    cfg = ((config or {}).get("sensor", {}) or {}).get("sensor_hub", {}) or {}
    return SensorHubControl(
        root=cfg.get("root", root),
        raw_path=cfg.get("raw_data"),
        enable_path=cfg.get("enable"),
        power_path=cfg.get("mcu_power"),
        bbd_control_path=cfg.get("bbd_control"),
        lhd_paths=cfg.get("lhd_paths"),
        linker_paths=cfg.get("linker_paths"),
        startup_timeout_ms=cfg.get("startup_timeout_ms", 1500),
        retry_interval_ms=cfg.get("retry_interval_ms", 30000),
        enable_bit=cfg.get("enable_bit", 1),
        auto_start=cfg.get("auto_start", True),
    )


def ensure_sensor_hub(config=None, force=False, root="/"):
    """Production entry point used by the daemon before an Auto probe."""
    return hub_control_from_config(config, root=root).ensure_streaming(force=force)


class SysfsAccelSource:
    """Read the Samsung sensor-hub accelerometer factory node.

    The S10+ sensor hub (BCM47752 + LSM6DSO) exposes a real, live gravity
    vector at ``/sys/class/sensors/accelerometer_sensor/raw_data`` when the hub
    MCU is running and the accelerometer is enabled.  The node is NOT a fake
    diagnostic source: a zero vector means the hub is down/unstarted and this
    class reports that honestly.

    Raw units are LSM6DSO LSBs (not m/s^2).  The orientation policy only needs
    direction plus a physically plausible magnitude, so a non-zero sample is
    normalised to one standard gravity.  This keeps the policy thresholds
    meaningful without pretending to know the factory calibration scale.
    """

    PATH = "/sys/class/sensors/accelerometer_sensor/raw_data"

    def __init__(self, path=None, matrix=None, hub_control=None):
        self.path = path or self.PATH
        self.matrix = matrix
        self.hub_control = hub_control

    def read(self):
        if self.hub_control is not None:
            blocked = self.hub_control.status().get("snapshot_blocked_reason")
            if blocked:
                raise SourceUnavailable(blocked)
        try:
            with open(self.path) as f:
                raw = f.read().strip()
        except OSError as exc:
            raise SourceUnavailable("sensor-hub raw_data unreadable: %s" % exc)
        parts = [p.strip() for p in raw.replace(";", ",").split(",")]
        if len(parts) < 3:
            raise SourceUnavailable("sensor-hub raw_data is malformed: %r" % raw)
        try:
            x, y, z = (float(parts[0]), float(parts[1]), float(parts[2]))
        except ValueError:
            raise SourceUnavailable("sensor-hub raw_data is not numeric: %r" % raw)
        from math import isfinite
        mag = gravity_magnitude((x, y, z))
        if not isfinite(mag):
            raise SourceUnavailable("sensor-hub accelerometer contains non-finite values")
        if mag < 1.0:
            raise SourceUnavailable("sensor-hub accelerometer is zero (MCU not streaming)")
        # Normalise the LSB vector to 1 g so the policy's weak/flat thresholds
        # are meaningful.  Direction (the part rotation uses) is unchanged.
        scale = G_MS2 / mag
        x, y, z = x * scale, y * scale, z * scale
        x, y, z = apply_mount_matrix((x, y, z), self.matrix)
        return SensorReading(x, y, z, source="iio-sysfs-accel")


HUB_ACCEL_RAW = "/sys/class/sensors/accelerometer_sensor/raw_data"
HUB_GYRO_RAW = "/sys/class/sensors/gyro_sensor/raw_data"


def _read_raw_vector(path):
    """Read ``x,y,z`` (or ``x;y;z``) from a Samsung sensor class node."""
    try:
        with open(path) as f:
            raw = f.read().strip()
    except OSError as exc:
        raise SourceUnavailable("%s unreadable: %s" % (path, exc))
    parts = [p.strip() for p in raw.replace(";", ",").split(",")]
    if len(parts) < 3:
        raise SourceUnavailable("%s is malformed: %r" % (path, raw))
    try:
        from math import isfinite
        values = tuple(float(p) for p in parts[:3])
        if not all(isfinite(v) for v in values):
            raise SourceUnavailable("%s contains non-finite values" % path)
        return values
    except ValueError:
        raise SourceUnavailable("%s is not numeric: %r" % (path, raw))


class SysfsGyroSource:
    """Live angular velocity from the hub's gyroscope (rad/s).

    Raw unit is the SSP int32 stream value.  The LSM6DSO full-scale used by the
    hub's factory calibration is 2000 dps (0.07 dps/LSB per the kernel's
    ``DEF_GYRO_SENS``); this source converts to rad/s.  It is used only as a
    rate-of-change assist: absolute orientation always comes from gravity.
    """

    PATH = HUB_GYRO_RAW
    DPS_PER_LSB = 0.07
    DEG_TO_RAD = 0.017453292519943295

    def __init__(self, path=None):
        self.path = path or self.PATH

    def read(self):
        x, y, z = _read_raw_vector(self.path)
        k = self.DPS_PER_LSB * self.DEG_TO_RAD
        return (x * k, y * k, z * k)

    def read_raw(self):
        return _read_raw_vector(self.path)


class AccelGyroSource(SysfsAccelSource):
    """Accelerometer gravity + gyroscope rate from the same hub stream."""

    def __init__(self, path=None, gyro_path=None, matrix=None, hub_control=None):
        SysfsAccelSource.__init__(self, path=path, matrix=matrix,
                                hub_control=hub_control)
        self.gyro = SysfsGyroSource(gyro_path)

    def read(self):
        reading = SysfsAccelSource.read(self)
        try:
            reading.gyro = self.gyro.read()
        except SourceUnavailable:
            reading.gyro = None
        return reading


class SensorProxySource:
    """Decode iio-sensor-proxy's D-Bus ``AccelerometerOrientation``.

    The proxy reports a coarse orientation string rather than a gravity vector,
    so this source maps it to the matching discrete pose and a synthetic
    reference gravity vector. It is ONLY used when iio-sensor-proxy actually
    claims an accelerometer (``HasAccelerometer``).
    """

    # net.hadess.SensorProxy AccelerometerOrientation -> pose (degrees).
    ORIENT_MAP = {
        "normal": 0,
        "bottom-up": 180,
        "left-up": 90,
        "right-up": 270,
        "undefined": None,
    }

    def __init__(self, reference=None, bus=None):
        self.reference = reference
        self._bus = bus

    def _bus_obj(self):
        if self._bus is not None:
            return self._bus
        import dbus  # only imported when this source is actually used
        return dbus.SystemBus()

    def read(self):
        try:
            bus = self._bus_obj()
            obj = bus.get_object("net.hadess.SensorProxy",
                                 "/net/hadess/SensorProxy")
            props = __import__("dbus").Interface(
                obj, "org.freedesktop.DBus.Properties")
            has = bool(props.Get("net.hadess.SensorProxy", "HasAccelerometer"))
            orient = str(props.Get("net.hadess.SensorProxy",
                                   "AccelerometerOrientation"))
        except Exception as exc:  # dbus absent, service absent, claim refused
            raise SourceUnavailable("iio-sensor-proxy unavailable: %s" % exc)
        if not has:
            raise SourceUnavailable("iio-sensor-proxy reports no accelerometer")
        deg = self.ORIENT_MAP.get(orient)
        if deg is None:
            raise SourceUnavailable("iio-sensor-proxy orientation is undefined")
        refs = {
            0: (0.0, -1.0, 0.0), 90: (1.0, 0.0, 0.0),
            180: (0.0, 1.0, 0.0), 270: (-1.0, 0.0, 0.0),
        }
        if isinstance(self.reference, dict):
            for k in ("0", "90", "180", "270"):
                v = self.reference.get(k)
                if isinstance(v, (list, tuple)) and len(v) == 3:
                    refs[int(k)] = tuple(float(x) for x in v)
        gx, gy, gz = refs[deg]
        return SensorReading(gx * G_MS2, gy * G_MS2, gz * G_MS2,
                             source="iio-sensor-proxy")


class ManualSource:
    """Explicit owner-supplied vector (diagnostics/tests only)."""

    def __init__(self, x=0.0, y=-G_MS2, z=0.0):
        self.x, self.y, self.z = x, y, z

    def read(self):
        return SensorReading(self.x, self.y, self.z, source="manual")


def resolve_source(name, config=None):
    """Build a sensor source by name using the orientation document's config."""
    cfg = config or {}
    sensor_cfg = cfg.get("sensor", {})
    iio_cfg = sensor_cfg.get("iio", {})
    matrix = sensor_cfg.get("mount_matrix", {}).get("matrix")
    grav_ref = sensor_cfg.get("gravity_reference", {})

    if name == "iio-accel":
        return IIOAccelSource(
            name_hints=iio_cfg.get("name_hints"),
            channels=iio_cfg.get("channels"),
            scale_files=iio_cfg.get("scale_files"),
            matrix=matrix,
        )
    if name in ("iio-sysfs-accel", "sensor-hub"):
        hub_cfg = sensor_cfg.get("sensor_hub", {}) or {}
        return SysfsAccelSource(path=hub_cfg.get("raw_data"), matrix=matrix,
                                hub_control=hub_control_from_config(cfg))
    if name == "iio-sysfs-accel-gyro":
        hub_cfg = sensor_cfg.get("sensor_hub", {}) or {}
        return AccelGyroSource(path=hub_cfg.get("raw_data"),
                               gyro_path=hub_cfg.get("gyro_raw_data"),
                               matrix=matrix,
                               hub_control=hub_control_from_config(cfg))
    if name == "iio-sensor-proxy":
        return SensorProxySource(reference=grav_ref)
    if name == "manual":
        return ManualSource()
    raise SourceUnavailable("unknown sensor source: %r" % (name,))


def probe_sources(config=None):
    """Return a per-source availability report WITHOUT fabricating a reading.

    Each entry is ``{source, available, reason}``. ``available=True`` only when
    the source can actually be constructed and (for IIO) a device is present.
    """
    cfg = config or {}
    order = cfg.get("sensor", {}).get("sources", ["iio-accel", "iio-sensor-proxy", "manual"])
    out = []
    for name in order:
        # auto_capable: can drive real auto-rotation (a live gravity source).
        # `manual` is a diagnostic source only, never auto_capable.
        entry = {"source": name, "available": False, "auto_capable": False, "reason": ""}
        try:
            src = resolve_source(name, cfg)
        except SourceUnavailable as exc:
            entry["reason"] = str(exc)
            out.append(entry)
            continue
        if name == "iio-accel":
            if src._device() is None:
                entry["reason"] = "no IIO accelerometer device present"
            elif src._scale(src._device()) is None:
                entry["reason"] = "IIO device present but no readable scale"
            else:
                # A node/scale alone is not a live sensor.  Read one sample and
                # require a physically plausible, non-zero gravity magnitude.
                # Zero/stale samples must never enable auto rotation.
                try:
                    reading = src.read()
                    mag = gravity_magnitude(reading.vector())
                    if reading.available and mag >= 2.0:
                        entry["available"] = True
                        entry["auto_capable"] = True
                        entry["sample"] = reading.as_dict()
                    else:
                        entry["reason"] = (
                            "IIO accelerometer sample is zero/implausible "
                            "(|g|=%.3f m/s^2)" % mag)
                except SourceUnavailable as exc:
                    entry["reason"] = str(exc)
                except Exception as exc:
                    entry["reason"] = "IIO accelerometer read failed: %s" % exc
        elif name in ("iio-sysfs-accel", "sensor-hub", "iio-sysfs-accel-gyro"):
            try:
                hub = hub_control_from_config(cfg).status()
                entry["hub"] = hub
                reading = src.read()
                mag = gravity_magnitude(reading.vector())
                # Normalised samples are 1 g by construction; accept a generous
                # band so a real hub sample is never mistaken for a test value.
                if 7.0 <= mag <= 12.0:
                    entry["available"] = True
                    entry["auto_capable"] = True
                    entry["sample"] = reading.as_dict()
                    entry["source"] = ("iio-sysfs-accel-gyro"
                                       if name == "iio-sysfs-accel-gyro"
                                       else "iio-sysfs-accel")
                else:
                    entry["reason"] = hub.get("reason") or (
                        "sensor-hub sample implausible (|g|=%.3f)" % mag)
            except SourceUnavailable as exc:
                entry["reason"] = str(exc)
            except Exception as exc:
                entry["reason"] = "sensor-hub read failed: %s" % exc
        elif name == "manual":
            entry["available"] = True
            entry["auto_capable"] = False
        elif name == "iio-sensor-proxy":
            try:
                src.read()
                entry["available"] = True
                entry["auto_capable"] = True
            except SourceUnavailable as exc:
                entry["reason"] = str(exc)
        out.append(entry)
    return out
