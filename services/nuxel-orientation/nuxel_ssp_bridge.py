#!/usr/bin/env python3
"""Nuxel native BBD/SSP sensor-hub bridge (no Android/Bionic runtime).

The S10+ sensor hub (BCM47752KUB1G, DT compatible ``ssp,BCM4773``) is driven by
the kernel's BBD transport.  With the native BBD peer attached
(``/dev/bbd_sensor`` held open) the kernel's SSP state machine
(``drivers/sensorhub/brcm/ssp_bbd.c``) hands every AP->MCU ``ssp_msg`` to this
process as one prepared frame::

    [u16 total][9-byte packed struct ssp_msg][payload (optional)]

and expects the MCU->AP direction to come back as the SSP state-machine reply
frames (the kernel's own TL decoder feeds RPC 33 SensorResponse payloads into
``callback_bbd_on_packet()``).

What this bridge does (and why the transport envelope matters)
--------------------------------------------------------------
The sensor application firmware speaks the Broadcom TL/RPC protocol over the
SSI link.  An ``ssp_msg`` is **not** sent bare: it travels as the payload of a
TL packet carrying one RPC record, ``IRpcSensorRequest_Data`` (RPC id 32)::

    TL  : ESC 0x00 | seq size flags [flag-details] | <RPC records> | crc | ESC 0x01
    RPC : id(32) | len | [u16 total][9-byte ssp_msg][payload]

and the firmware answers with a TL packet whose payload is an
``IRpcSensorResponse_Data`` RPC (id 33)::

    RPC 33 payload : u16 size | <size bytes of SSP state-machine reply>

The kernel's own ``bbd_rpc_lh.c`` decoder parses that reply TL and forwards the
RPC 33 body to the SSP state machine (``bbd_sensor_write`` ->
``callback_bbd_on_packet``), so this process MUST NOT consume or inject the
MCU->AP direction: it would double-deliver or steal the reply.

This process therefore only performs the AP->MCU half of the native peer
contract: it reads each kernel SSP instruction frame from ``/dev/bbd_sensor``
and writes the TL/RPC-32 envelope to ``/dev/ttyBCM`` (the kernel SSI/circ
writer frames it over SPI).  The TL sequence number and CRC are maintained
here.  Frames are emitted as ordinary (non-reliable) TL packets so no host-side
reliable ACK state is required; the application firmware replies
unreliably as well (see the R6 S2 GetVersion evidence).

It never synthesises sensor samples.  Everything published in
``/sys/class/sensors/*`` comes from the hub; this process only relays the
kernel's own SSP instructions, requests kernel bring-up/stream via
``/sys/class/sensors/ssp_sensor/nuxel_bringup`` and ``nuxel_stream``, then
watches the result.

If any device is missing or the kernel is not the PWNAGE-SSP kernel, it exits
non-zero; systemd then leaves orientation Auto truthfully unavailable.
"""

from __future__ import annotations

import argparse
import errno
import os
import signal
import struct
import sys
import threading
import time
from collections import deque

try:
    import nuxel_meif_framing as _meif_rx
except ImportError:  # loaded from a non-script context in tests
    _meif_rx = None
try:
    import nuxel_mcu_owner as _mcu_owner
except ImportError:
    _mcu_owner = None

BBD_SENSOR = "/dev/bbd_sensor"
BBD_CONTROL = "/dev/bbd_control"
TTY_BCM = "/dev/ttyBCM"
SSP_DIAG = "/sys/class/sensors/ssp_sensor/nuxel_hub_diag"
SSP_BRINGUP = "/sys/class/sensors/ssp_sensor/nuxel_bringup"
SSP_STREAM = "/sys/class/sensors/ssp_sensor/nuxel_stream"
SSP_STATE = "/sys/class/sensors/ssp_sensor/sensor_state"
SSP_HUB_DIAG = "/sys/class/sensors/ssp_sensor/nuxel_hub_diag"
SSP_ENABLE = "/sys/class/sensors/ssp_sensor/enable"
ACCEL_RAW = "/sys/class/sensors/accelerometer_sensor/raw_data"
GYRO_RAW = "/sys/class/sensors/gyro_sensor/raw_data"
PHASE_PATH = "/run/nuxel-ssp-bridge/phase"

LOG_PATH = os.environ.get("NUXEL_SSP_BRIDGE_LOG", "")

# ---------------------------------------------------------------------------
# TL/RPC constants (bbd_rpc_lh.c / nuxel_bbd_flash.c)
# ---------------------------------------------------------------------------
ESC = 0xB0
ESC_ESC = 0x03
ESC_XON = 0x04
ESC_XOFF = 0x05
XON = 0x11
XOFF = 0x13
EOP = 0x01

F_ACK = 1 << 0
F_RELIABLE = 1 << 1
F_REL_ACK = 1 << 2
F_REL_NACK = 1 << 3
F_MSG_LOST = 1 << 4
F_GARBAGE = 1 << 5
F_SIZE_EXT = 1 << 6
F_EXT = 1 << 7
F_INTERNAL = 1 << 8
F_IGN_SEQ = 1 << 9

RPC_SENSOR_REQUEST = 32   # IRpcSensorRequest_Data  (AP -> MCU)
MSG2SSP_AP_MCU_SET_TIME = 0xFE  # kernel ssp_i2c.c::set_time()
MSG2SSP_INST_CURRENT_TIMESTAMP = 0xA7  # kernel ssp_bbd.c::bbd_send_timestamp()
RPC_SENSOR_RESPONSE = 33  # IRpcSensorResponse_Data (MCU -> AP, kernel consumes)

MAX_RPC_PAYLOAD = 2048
MAX_PEER_FRAME = 1024

# CRC-8 table from GlUtlCrc::ucCrcTable (identical to bbd_rpc_lh.c).
CRC_TBL = bytes((
    0x00, 0x4d, 0x9a, 0xd7, 0x79, 0x34, 0xe3, 0xae, 0xf2, 0xbf, 0x68, 0x25, 0x8b, 0xc6, 0x11, 0x5c,
    0xa9, 0xe4, 0x33, 0x7e, 0xd0, 0x9d, 0x4a, 0x07, 0x5b, 0x16, 0xc1, 0x8c, 0x22, 0x6f, 0xb8, 0xf5,
    0x1f, 0x52, 0x85, 0xc8, 0x66, 0x2b, 0xfc, 0xb1, 0xed, 0xa0, 0x77, 0x3a, 0x94, 0xd9, 0x0e, 0x43,
    0xb6, 0xfb, 0x2c, 0x61, 0xcf, 0x82, 0x55, 0x18, 0x44, 0x09, 0xde, 0x93, 0x3d, 0x70, 0xa7, 0xea,
    0x3e, 0x73, 0xa4, 0xe9, 0x47, 0x0a, 0xdd, 0x90, 0xcc, 0x81, 0x56, 0x1b, 0xb5, 0xf8, 0x2f, 0x62,
    0x97, 0xda, 0x0d, 0x40, 0xee, 0xa3, 0x74, 0x39, 0x65, 0x28, 0xff, 0xb2, 0x1c, 0x51, 0x86, 0xcb,
    0x21, 0x6c, 0xbb, 0xf6, 0x58, 0x15, 0xc2, 0x8f, 0xd3, 0x9e, 0x49, 0x04, 0xaa, 0xe7, 0x30, 0x7d,
    0x88, 0xc5, 0x12, 0x5f, 0xf1, 0xbc, 0x6b, 0x26, 0x7a, 0x37, 0xe0, 0xad, 0x03, 0x4e, 0x99, 0xd4,
    0x7c, 0x31, 0xe6, 0xab, 0x05, 0x48, 0x9f, 0xd2, 0x8e, 0xc3, 0x14, 0x59, 0xf7, 0xba, 0x6d, 0x20,
    0xd5, 0x98, 0x4f, 0x02, 0xac, 0xe1, 0x36, 0x7b, 0x27, 0x6a, 0xbd, 0xf0, 0x5e, 0x13, 0xc4, 0x89,
    0x63, 0x2e, 0xf9, 0xb4, 0x1a, 0x57, 0x80, 0xcd, 0x91, 0xdc, 0x0b, 0x46, 0xe8, 0xa5, 0x72, 0x3f,
    0xca, 0x87, 0x50, 0x1d, 0xb3, 0xfe, 0x29, 0x64, 0x38, 0x75, 0xa2, 0xef, 0x41, 0x0c, 0xdb, 0x96,
    0x42, 0x0f, 0xd8, 0x95, 0x3b, 0x76, 0xa1, 0xec, 0xb0, 0xfd, 0x2a, 0x67, 0xc9, 0x84, 0x53, 0x1e,
    0xeb, 0xa6, 0x71, 0x3c, 0x92, 0xdf, 0x08, 0x45, 0x19, 0x54, 0x83, 0xce, 0x60, 0x2d, 0xfa, 0xb7,
    0x5d, 0x10, 0xc7, 0x8a, 0x24, 0x69, 0xbe, 0xf3, 0xaf, 0xe2, 0x35, 0x78, 0xd6, 0x9b, 0x4c, 0x01,
    0xf4, 0xb9, 0x6e, 0x23, 0x8d, 0xc0, 0x17, 0x5a, 0x06, 0x4b, 0x9c, 0xd1, 0x7f, 0x32, 0xe5, 0xa8,
))


def crc8(data):
    """CRC-8 (GlUtlCrc) over ``data``."""
    crc = 0
    for b in data:
        crc = CRC_TBL[crc ^ b]
    return crc


def tl_packet(seq, flags, payload, rel_seq=0):
    """Build one TL wire packet (compare ``tl_build`` in nuxel_bbd_flash.c).

    The size field is the payload byte count only; flag-detail bytes are
    emitted in bit order for bits 0..15 (the same contract bbd_rpc_lh.c
    enforces with ``usFlags == 0 && usPayloadSize == usLen``).
    """
    size = len(payload)
    if size > MAX_RPC_PAYLOAD:
        raise ValueError("TL payload too large: %d" % size)
    if size > 0xFF:
        flags |= F_SIZE_EXT
    if flags >> 8:
        flags |= F_EXT

    body = bytearray()
    body.append(seq & 0xFF)
    body.append(size & 0xFF)
    body.append(flags & 0xFF)
    for bit in range(16):
        mask = 1 << bit
        if not (flags & mask):
            continue
        if mask == F_SIZE_EXT:
            body.append((size >> 8) & 0xFF)
        elif mask == F_EXT:
            body.append((flags >> 8) & 0xFF)
        elif mask == F_RELIABLE:
            body.append(rel_seq & 0xFF)
        else:
            body.append(0)
    body.extend(payload)

    crc = crc8(body[1:])
    crc = ((crc & 0x0F) << 4) | ((crc & 0xF0) >> 4)

    wire = bytearray((ESC, 0x00))
    for b in body:
        if b == ESC:
            wire += bytes((ESC, ESC_ESC))
        elif b == XON:
            wire += bytes((ESC, ESC_XON))
        elif b == XOFF:
            wire += bytes((ESC, ESC_XOFF))
        else:
            wire.append(b)
    # the CRC is a byte of the message body; escape it too
    if crc == ESC:
        wire += bytes((ESC, ESC_ESC))
    elif crc == XON:
        wire += bytes((ESC, ESC_XON))
    elif crc == XOFF:
        wire += bytes((ESC, ESC_XOFF))
    else:
        wire.append(crc)
    wire += bytes((ESC, EOP))
    return bytes(wire)


def rpc_field(value):
    """Encode one RPC id/length field (7-bit continuation, big-endian pair)."""
    if value >= 0x80:
        return bytes((((value >> 8) & 0x7F) | 0x80, value & 0xFF))
    return bytes((value & 0xFF,))


def rpc_record(rpc_id, payload):
    return rpc_field(rpc_id) + rpc_field(len(payload)) + bytes(payload)


def sensor_request_tl(seq, peer_frame):
    """Wrap one kernel peer frame as a TL packet carrying RPC 32.

    ``peer_frame`` is exactly what ``nuxel_bbd_peer_send()`` put in
    /dev/bbd_sensor: ``[u16 total][9-byte ssp_msg][payload]``.  The same bytes
    are the RPC 32 SensorRequest body (u16 size + ssp_msg + payload).
    """
    payload = rpc_record(RPC_SENSOR_REQUEST, peer_frame)
    return tl_packet(seq, 0, payload)


def parse_peer_stream(buf):
    """Split accumulated /dev/bbd_sensor bytes into complete peer frames.

    Returns (frames, remaining).  A frame is ``[u16 total][total bytes]``.
    """
    frames = []
    off = 0
    n = len(buf)
    while n - off >= 2:
        total = buf[off] | (buf[off + 1] << 8)
        if total == 0 or total > MAX_PEER_FRAME:
            # Unframeable garbage: resynchronise by dropping one byte.
            off += 1
            continue
        if n - off < 2 + total:
            break
        frames.append(bytes(buf[off + 2:off + 2 + total]))
        off += 2 + total
    return frames, buf[off:]


def time_sync_ssp_msg(now_ns=None):
    """Build the kernel-equivalent ``set_time()`` ssp_msg (MSG2SSP_AP_MCU_SET_TIME).

    The MCU stamps its bypass data with this AP time; without it the app sends
    all-zero timestamps and ``report_acc_data()`` (ssp_iio.c) drops such
    samples (its CTS-suspend exception: non-zero data with timestamp 0).
    Byte layout is exactly ssp_i2c.c::set_time(): hour, min, sec, am/pm,
    wday(0=Sunday), month(1-12), mday, year%100, nsec(LE32).
    """
    import calendar
    if now_ns is None:
        now_ns = time.time_ns()
    sec = now_ns // 1_000_000_000
    nsec = now_ns % 1_000_000_000
    gm = time.gmtime(sec)
    wday = (gm.tm_wday + 1) % 7  # Python: Monday=0 -> kernel rtc_time_to_tm: Sunday=0
    payload = bytes((
        gm.tm_hour & 0xFF,
        gm.tm_min & 0xFF,
        gm.tm_sec & 0xFF,
        64 if gm.tm_hour > 11 else 0,
        wday & 0xFF,
        gm.tm_mon & 0xFF,
        gm.tm_mday & 0xFF,
        gm.tm_year % 100,
    )) + struct.pack("<I", nsec)
    hdr = struct.pack("<BHH", MSG2SSP_AP_MCU_SET_TIME, len(payload), 1)  # AP2HUB_WRITE
    msg = hdr + struct.pack("<I", 0) + payload
    return struct.pack("<H", len(msg)) + msg


def current_timestamp_ssp_msg(now_ns=None):
    """The kernel's ``bbd_send_timestamp()`` instruction (MSG2SSP_INST_CURRENT_TIMESTAMP).

    In vendor mode ``callback_bbd_on_packet()`` emits this every third
    HUB2AP_WRITE frame via ``bbd_send_packet()``, which the native peer patch
    short-circuits (``if (bbd_nuxel_peer_active()) return size;``).  The MCU
    then never hears the AP clock, so its bypass-data timestamps stay 0 and
    ``report_acc_data()`` in ssp_iio.c drops samples (non-zero values with a
    zero timestamp are the CTS-suspend exception).  The relay therefore sends
    the same instruction itself, with CLOCK_BOOTTIME ns to match
    ``ktime_get_boottime()``.
    """
    if now_ns is None:
        try:
            now_ns = time.clock_gettime_ns(time.CLOCK_BOOTTIME)
        except (AttributeError, OSError):
            now_ns = time.monotonic_ns()
    hdr = struct.pack("<BHH", MSG2SSP_INST_CURRENT_TIMESTAMP, 8, 1)  # AP2HUB_WRITE
    msg = hdr + struct.pack("<I", 0) + struct.pack("<q", now_ns)
    return struct.pack("<H", len(msg)) + msg


def decode_peer_frame(frame):
    """Return (cmd, length, options, data, payload) or None if malformed."""
    if len(frame) < 9:
        return None
    cmd, length, options = struct.unpack_from("<BHH", frame, 0)
    # packed: u8 cmd; u16 length; u16 options; u32 data -> data starts at 5
    data = struct.unpack_from("<I", frame, 5)[0]
    payload = frame[9:9 + length]
    return cmd, length, options, data, payload


def log(msg):
    line = "nuxel-ssp-bridge: %s\n" % msg
    sys.stderr.write(line)
    sys.stderr.flush()
    # Nuxel's login shell banner can claim fd 2 on some boots; keep a file
    # copy so diagnostics are always retrievable.
    if LOG_PATH:
        try:
            with open(LOG_PATH, "a") as fh:
                fh.write(line)
        except OSError:
            pass


def read_text(path, default=""):
    try:
        with open(path) as f:
            return f.read().strip()
    except OSError:
        return default


def write_text(path, value):
    with open(path, "w") as f:
        f.write(str(value))
        f.flush()


def write_phase(phase, detail=""):
    try:
        os.makedirs(os.path.dirname(PHASE_PATH), exist_ok=True)
        with open(PHASE_PATH, "w") as f:
            f.write("%s %s\n" % (phase, detail))
    except OSError:
        pass


def _streaming():
    """True once the hub actually delivers non-zero accel/gyro samples."""
    accel = read_text(ACCEL_RAW)
    gyro = read_text(GYRO_RAW)
    try:
        a = [int(v) for v in accel.split(",")]
        g = [int(v) for v in gyro.split(",")]
    except ValueError:
        return False
    return any(a) or any(g)


def classify_gnss_rx_frame(frame, payload):
    """Classify one MCU->AP peer frame without consuming the kernel's SSP reply.

    The kernel owns RPC 33 sensor responses; this function only labels the
    frame for the shared owner's demux and never re-injects it.  Returns
    ``(kind, summary)`` where kind is ``"sensor"``, ``"gnss"`` or ``"other"``.
    """
    if not isinstance(frame, (bytes, bytearray)) or len(frame) < 10:
        return "other", {"bytes": len(frame) if frame else 0}
    cmd = frame[0] & 0xFF
    summary = {"cmd": cmd, "payload_bytes": len(payload) if payload else 0}
    if cmd in (0x0F, 0xA1, 0xFE, 0xA7):
        return "sensor", summary
    # A nested/escaped MEIF frame can appear in a GNSS RPC; keep it bounded
    # and labelled for the owner, never converted to a fix here.
    blob = bytes(frame) + (bytes(payload) if payload else b"")
    if b"\xa5\x93" in blob:
        return "gnss", summary
    return "other", summary


class Bridge:
    def __init__(self, args):
        self.args = args
        self.sensor_fd = None
        self.tty_fd = None
        self.stopping = False
        self.rx_buf = bytearray()
        self.tx_seq = 0
        self.meif_parser = _meif_rx.MeifFrameParser() if _meif_rx is not None else None
        self.meif_rx_frames = 0
        self.bounded_rx_chunks = deque(maxlen=64)
        self.stats = {
            "peer_frames": 0,
            "tl_sent": 0,
            "bad_frames": 0,
            "write_errors": 0,
            "bytes_in": 0,
            "bytes_out": 0,
        }
        self.last_stat = time.monotonic()

    # -- bring-up -----------------------------------------------------------
    def bring_up(self):
        """Ask the kernel to run its own documented hub bring-up.

        The peer contract (open of /dev/bbd_sensor) is already active; the
        kernel drives SSI and decodes the replies itself.  Nothing here claims
        the hub is alive: ``initialize_mcu`` still has to get a real chip-ID
        answer and ``nuxel_stream`` still has to be accepted.

        PREMATURE READINESS REMOVED: an earlier build fell back to writing
        ``ESW:READY`` into /dev/bbd_control when the ``nuxel_bringup`` sysfs
        was absent.  That string is a daemon *notification* that queues the
        kernel's MCU-ready worker (and can power/reset the hub); synthesising
        it without a verified firmware/app readiness condition is exactly the
        hazard the SSP protocol report prohibits.  The single authoritative
        owner of initialization is the kernel via ``nuxel_bringup``; if that
        ABI is missing the bridge must report the hub unavailable, never emit
        a fake ready event.
        """
        if not os.path.exists(SSP_BRINGUP):
            log("kernel has no %s (pre-PWNAGE-SSP image); hub remains "
                "unavailable (no ESW:READY synthesis)" % SSP_BRINGUP)
            return False
        try:
            write_text(SSP_BRINGUP, 1)
            log("hub bring-up accepted by kernel (initialize_mcu returned OK)")
        except OSError as exc:
            # The kernel returns -EIO when initialize_mcu() failed.  That is
            # the truthful answer; report it and let diagnostics explain it.
            log("hub bring-up failed: %s (%s)" % (exc, read_text(SSP_HUB_DIAG)))
            return False
        return self.start_stream()

    def start_stream(self):
        """Ask the kernel to add accelerometer+gyroscope after bring-up."""
        if not os.path.exists(SSP_STREAM):
            log("kernel has no %s (pre-stream kernel); relying on enable writes"
                % SSP_STREAM)
            return True
        try:
            write_text(SSP_STREAM, 1)
        except OSError as exc:
            log("stream start failed: %s (hub: %s)"
                % (exc, read_text(SSP_HUB_DIAG)))
            return False
        log("kernel started accel+gyro stream")
        return True

    def dump_state(self, label):
        log("-- %s --" % label)
        log("mcu_name=%s mcu_rev=%s" % (
            read_text("/sys/class/sensors/ssp_sensor/mcu_name"),
            read_text("/sys/class/sensors/ssp_sensor/mcu_rev")))
        log("hub=%s" % read_text(SSP_HUB_DIAG).strip())
        log("sensor_state=%s enable=%s accel=%s gyro=%s" % (
            read_text(SSP_STATE), read_text(SSP_ENABLE),
            read_text(ACCEL_RAW), read_text(GYRO_RAW)))
        log("stats=%r" % (self.stats,))
        if self.meif_parser is not None:
            log("meif_rx_frames=%d meif_dropped=%d" %
                (self.meif_rx_frames, self.meif_parser.dropped))

    # -- transport ----------------------------------------------------------
    def open_devices(self):
        # Opening /dev/bbd_sensor is what makes the kernel treat this process
        # as the BBD peer: AP->MCU frames are queued here, and the kernel's
        # receive path runs its own TL/RPC decode into the SSP state machine.
        self.sensor_fd = os.open(BBD_SENSOR, os.O_RDWR | os.O_NONBLOCK)
        # ttyBCM is the kernel's SSI transmit queue; writing one TL/RPC-32
        # frame here sends exactly one SSP instruction to the MCU.
        try:
            self.tty_fd = os.open(TTY_BCM, os.O_RDWR | os.O_NONBLOCK)
        except OSError as exc:
            log("cannot open %s: %s" % (TTY_BCM, exc))
            raise
        self.rx_buf = bytearray()
        # A fresh peer session starts a fresh TL stream (the MCU state machine
        # was restarted by the firmware load, so the AP TL sequence starts
        # from zero for this transport session).
        self.tx_seq = 0

    def close_devices(self):
        for name in ("tty_fd", "sensor_fd"):
            fd = getattr(self, name)
            if fd is not None:
                try:
                    os.close(fd)
                except OSError:
                    pass
                setattr(self, name, None)

    def _write_all_tty(self, data):
        """Write one TL packet to /dev/ttyBCM, handling partial writes."""
        view = memoryview(data)
        sent = 0
        deadline = time.monotonic() + 0.5
        while sent < len(view):
            try:
                n = os.write(self.tty_fd, view[sent:])
                if n <= 0:
                    raise OSError(errno.EIO, "short write")
                sent += n
            except BlockingIOError:
                if time.monotonic() > deadline:
                    raise OSError(errno.EAGAIN, "ttyBCM write timeout")
                time.sleep(0.005)
        return sent

    def bounded_rx_sink(self, chunk):
        """Retain a bounded copy of non-sensor GNSS bytes for the owner demux."""
        if not isinstance(chunk, (bytes, bytearray)) or not chunk:
            return
        self.bounded_rx_chunks.append(bytes(chunk))

    def relay_peer_frames(self):
        """Drain /dev/bbd_sensor and emit TL/RPC-32 frames on /dev/ttyBCM."""
        try:
            chunk = os.read(self.sensor_fd, 4096)
        except BlockingIOError:
            chunk = b""
        except OSError as exc:
            raise
        if not chunk:
            return 0
        self.stats["bytes_in"] += len(chunk)
        if hasattr(self, "on_transport_rx"):
            self.on_transport_rx(chunk)
        self.rx_buf.extend(chunk)
        frames, rest = parse_peer_stream(self.rx_buf)
        self.rx_buf = bytearray(rest)
        sent_count = 0
        for frame in frames:
            dec = decode_peer_frame(frame)
            if dec is None:
                self.stats["bad_frames"] += 1
                log("malformed peer frame %d bytes: %s"
                    % (len(frame), frame[:16].hex()))
                continue
            cmd, length, options, data, payload = dec
            # The kernel peer frame already is the RPC-32 SensorRequest body
            # ([u16 total][ssp_msg][payload]); wrap it in TL for the MCU.
            total = len(frame)
            body = struct.pack("<H", total) + frame
            wire = sensor_request_tl(self.tx_seq, body)
            try:
                self._write_all_tty(wire)
            except OSError as exc:
                self.stats["write_errors"] += 1
                log("ttyBCM write failed: %s" % exc)
                break
            self.tx_seq = (self.tx_seq + 1) & 0xFF
            self.stats["peer_frames"] += 1
            self.stats["tl_sent"] += 1
            self.stats["bytes_out"] += len(wire)
            sent_count += 1
            if self.args.verbose:
                log("peer->tl seq=%d cmd=0x%02x len=%d opt=0x%04x data=0x%08x "
                    "payload=%d wire=%d"
                    % (self.tx_seq - 1, cmd, length, options, data,
                       len(payload), len(wire)))
        return sent_count

    def _drain_gnss_ipc(self):
        """Best-effort bounded queue handshake with the shared owner.

        This only observes the queue depth; GNSS command transmit is gated on
        the verified acquisition state machine and is not enabled here.
        """
        if _mcu_owner is None:
            return
        try:
            lease = _mcu_owner.gnss_lease()
        except Exception:
            return
        if lease.get("gnss_state") in ("requested", "stopping", "revoked"):
            # No unverified command is ever emitted by the sensor relay.
            return

    def process_meif_rx(self, data):
        """Parse any MEIF-framed payloads seen on the shared transport.

        The normal bridge only writes the AP->MCU half; this hook is called
        for any bounded receive bytes the kernel exposes to the owner.  It
        records raw frame counts/ids and never treats them as a fix.
        """
        if self.meif_parser is None or not data:
            return 0
        frames = self.meif_parser.push(bytes(data))
        for payload in frames:
            self.meif_rx_frames += 1
            if len(payload) >= 2:
                msg_id = int.from_bytes(payload[:2], "little")
                self.stats["meif_rx_%04x" % msg_id] = (
                    self.stats.get("meif_rx_%04x" % msg_id, 0) + 1)
        return len(frames)

    def send_verified_meif(self, payload):
        """Queue/transmit one verified MEIF payload through the existing TL stream.

        ``payload`` MUST already be produced by the byte-exact command encoder
        and accepted by ``meif_command_frame.validate_ap_command``.  This
        helper exists for the shared-owner GNSS path and refuses anything else.
        """
        if not isinstance(payload, (bytes, bytearray)) or not payload:
            raise ValueError("verified MEIF payload required")
        # The verified AP frame is already complete; the shared TL/RPC
        # transport wrapping is supplied by the owner when the acquisition
        # state machine is wired.  Refuse raw writes from the sensor relay
        # until then: a well-formed MEIF frame is not by itself a complete
        # verified acquisition transaction.
        raise RuntimeError("MEIF transmit gate not enabled in sensor relay")

    def send_current_timestamp(self):
        """Send the AP boot clock (MSG2SSP_INST_CURRENT_TIMESTAMP) to the MCU."""
        frame = current_timestamp_ssp_msg()
        wire = sensor_request_tl(self.tx_seq, frame)
        self._write_all_tty(wire)
        self.tx_seq = (self.tx_seq + 1) & 0xFF
        self.stats["timestamps"] = self.stats.get("timestamps", 0) + 1
        if self.args.verbose:
            log("sent MSG2SSP_INST_CURRENT_TIMESTAMP (tl seq=%d)" % (self.tx_seq - 1))

    def send_time_sync(self):
        """Send the AP time to the MCU as an SSP instruction (RPC-32/TL)."""
        frame = time_sync_ssp_msg()
        wire = sensor_request_tl(self.tx_seq, frame)
        self._write_all_tty(wire)
        self.tx_seq = (self.tx_seq + 1) & 0xFF
        self.stats["time_sync"] = self.stats.get("time_sync", 0) + 1
        log("sent MSG2SSP_AP_MCU_SET_TIME (rpc32 tl seq=%d)" % (self.tx_seq - 1))

    def _enospc(self, exc):
        return isinstance(exc, OSError) and exc.errno == errno.ENOSPC

    def run(self):
        if not os.access(BBD_SENSOR, os.R_OK) or not os.access(TTY_BCM, os.R_OK):
            log("missing device node(s): %s %s" % (BBD_SENSOR, TTY_BCM))
            return 2
        signal.signal(signal.SIGTERM, self._stop)
        signal.signal(signal.SIGINT, self._stop)
        write_phase("opening")
        try:
            self.open_devices()
        except OSError as exc:
            if self._enospc(exc):
                log("bbd_sensor busy (another SSP client holds it): %s" % exc)
            else:
                log("open failed: %s" % exc)
            return 2

        write_phase("bringup")
        if self.args.no_bringup:
            write_phase("peer", "relay-only")
        # Keep the peer contract alive while bring-up runs in kernel context.
        result = {}

        def _bringup():
            try:
                result["ok"] = self.bring_up()
            except Exception as exc:  # never lose the peer on a bad bring-up
                result["ok"] = False
                log("bring-up raised: %s" % exc)

        if not self.args.no_bringup:
            worker = threading.Thread(target=_bringup, name="ssp-bringup", daemon=True)
            worker.start()
        else:
            worker = None

        last_state = time.monotonic()
        blocked_logged = False
        time_sync_done = False
        last_ts = 0.0
        while not self.stopping:
            if (self.args.time_sync_trigger and not time_sync_done
                    and os.path.exists(self.args.time_sync_trigger)):
                try:
                    self.send_time_sync()
                    time_sync_done = True
                except OSError as exc:
                    log("time sync write failed: %s" % exc)
            # Relay the kernel's AP->MCU SSP instructions to the MCU as proper
            # TL/RPC-32 SensorRequest envelopes.  The kernel's own TL decoder
            # consumes the MCU replies (RPC 33) and feeds the SSP state machine,
            # so this loop is exactly one direction.
            if self.args.timestamp_interval > 0:
                now = time.monotonic()
                if now - last_ts >= self.args.timestamp_interval:
                    last_ts = now
                    try:
                        self.send_current_timestamp()
                    except OSError as exc:
                        log("timestamp write failed: %s" % exc)
            self._drain_gnss_ipc()
            try:
                self.relay_peer_frames()
            except OSError as exc:
                log("transport error: %s" % exc)
                if self.args.exit_on_transport_error:
                    self.close_devices()
                    write_phase("blocked", str(exc))
                    return 3
                self.close_devices()
                time.sleep(1.0)
                try:
                    self.open_devices()
                except OSError as exc2:
                    log("reopen failed: %s" % exc2)
                    write_phase("blocked", str(exc2))
                    return 3

            if (worker is not None and not worker.is_alive()
                    and "reported" not in result and "ok" in result):
                result["reported"] = True
                self.dump_state("after bring-up (%s)" %
                                ("ok" if result["ok"] else "failed"))
                if result["ok"]:
                    write_phase("relay")
                else:
                    write_phase("blocked", "bring-up failed")
                    blocked_logged = True

            if time.monotonic() - last_state > 30.0:
                last_state = time.monotonic()
                if result.get("ok") and not _streaming():
                    self.dump_state("periodic (bring-up ok, no samples yet)")
                elif worker is not None and not result.get("ok") and not blocked_logged:
                    self.dump_state("periodic (bring-up failed)")
                    blocked_logged = True
                elif self.args.verbose:
                    self.dump_state("periodic")
            time.sleep(0.002)

        self.close_devices()
        write_phase("stopped")
        return 0

    def _stop(self, signum, frame):
        self.stopping = True


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--selftest", action="store_true",
                    help="check the kernel ABI export exists, then exit")
    ap.add_argument("--no-bringup", action="store_true",
                    help="relay only; do not write nuxel_bringup/nuxel_stream")
    ap.add_argument("--exit-on-transport-error", action="store_true",
                    help="exit 3 on a ttyBCM error instead of re-opening")
    ap.add_argument("--time-sync-trigger", default="",
                    help="send MSG2SSP_AP_MCU_SET_TIME when this path appears")
    ap.add_argument("--timestamp-interval", type=float,
                    default=float(os.environ.get("NUXEL_SSP_TIMESTAMP_INTERVAL",
                                                 "0.5")),
                    help="seconds between MSG2SSP_INST_CURRENT_TIMESTAMP sends "
                         "(0 disables; vendor kernel cadence is ~0.5s)")
    args = ap.parse_args(argv)
    if args.selftest:
        ok = (os.path.exists(SSP_BRINGUP) and os.path.exists(SSP_DIAG)
              and os.path.exists(BBD_SENSOR))
        print("PASS ssp bridge ABI" if ok else
              "FAIL ssp bridge ABI (kernel patch missing?)")
        return 0 if ok else 1
    return Bridge(args).run()


if __name__ == "__main__":
    sys.exit(main())
