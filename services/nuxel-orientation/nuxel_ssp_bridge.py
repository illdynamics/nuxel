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
# The GNSS serializer (nuxel_gnss_version) depends on nuxel_bbd_tl; both live
# alongside the other GNSS modules.  Add the native GNSS module dir to the import
# path when it exists so this process can build the verified version request.
_GNSS_SRC_DIRS = ("/usr/lib/nuxel/nuxel-gnss",)
for _d in _GNSS_SRC_DIRS:
    if os.path.isdir(_d) and _d not in sys.path:
        sys.path.insert(0, _d)
try:
    import nuxel_gnss_version as _gnss_version
    import nuxel_bbd_tl as _gnss_tl
    try:
        import nuxel_meif_8002 as _gnss_meif
    except ImportError:
        _gnss_meif = None
    try:
        import nuxel_gnss_transaction as _gnss_tx
    except ImportError:
        _gnss_tx = None
except ImportError:
    # The GNSS serializer lives next door in nuxel-gnss/src; add it when present.
    _gnss_version = None
    _gnss_tl = None
    _gnss_meif = None
    _gnss_tx = None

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

def _decode_known_rpc(rpc_id, data):
    """Best-effort decode of observed MCU reply/notification bodies.

    Evidence-based only (OP XL live response map); never invents fields:
      RPC-3  GetVersion reply        -> asic id LE32 first word (0x004775B0)
      RPC-59 GetVersionExt reply     -> embedded ASCII library version string
      RPC-24 firmware diagnostic  -> source file, line and diagnostic words
    """
    data = bytes(data or b"")
    if not data:
        return None
    out = {"rpc": rpc_id, "len": len(data)}
    try:
        if rpc_id == 0x03 and len(data) >= 4:
            out["asic_id"] = "0x%08x" % int.from_bytes(data[:4], "little")
        elif rpc_id == 0x3B:
            text = bytes(b for b in data if 32 <= b < 127)
            s = text.decode("ascii", "replace").strip()
            if s:
                out["version_text"] = s[:160]
        elif rpc_id == 0x18:
            diagnostic = decode_rpc24_diagnostic(data)
            if diagnostic is not None:
                out.update(diagnostic)
    except Exception:
        pass
    return out


def decode_rpc24_diagnostic(data):
    """Decode the firmware diagnostic delivered on RPC-24.

    Matched DTK9 lhd dispatch (RPC-24 dispatcher 0x3d364, ID 0x18 branch at
    0x3d3a4) reads five LE32 words through vtable+112 -- line, Arg2, Arg3,
    Arg4 and the firmware timestamp -- then a u8-length-prefixed source
    string (pointer via vtable+120).  The interface callback at vtable+24
    formats the assert/log record; it does not advance a transaction.

    Live 36-byte rpc_engine.cpp vector, decoded exactly by this layout:
      de000000 line=222 | 00000000 Arg2 | 00000000 Arg3 | 78ae8f00
      Arg4=0x008fae78 | b1495868 ts=0x685849b1 | 0f "rpc_engine.cpp\0".
    The separate ``ReliableAvailableSize`` string at 0x905a belongs to the
    AP navigation-data sender at 0x36198, not this received payload.
    """
    d = bytes(data or b"")
    if len(d) < 21:
        return None
    vals = [int.from_bytes(d[i:i + 4], "little") for i in range(0, 20, 4)]
    # u8 length-prefixed NUL-terminated source string at offset 20.
    source = None
    srclen = d[20]
    if srclen and len(d) >= 21 + srclen:
        raw = d[21:21 + srclen].split(b"\x00", 1)[0]
        if raw and all(32 <= b < 127 for b in raw):
            source = raw.decode("ascii")
    if source is None:
        # Backward-compatible fallback: NUL-terminated ".cpp" scan after the
        # fixed field block (older captures carried a different tag layout).
        for i in range(20, len(d)):
            tail = d[i:]
            start = tail.find(b".cpp")
            if start < 0:
                continue
            j = start
            while j > 0 and 32 <= tail[j - 1] < 127:
                j -= 1
            source = tail[j:start + 4].decode("ascii", "replace")
            break
    if source is None:
        return None
    return {
        "line": vals[0],
        "arg2": vals[1],
        "arg3": vals[2],
        "arg4": vals[3],
        "timestamp": vals[4],
        "source": source,
        "raw_len": len(d),
    }


RPC_SENSOR_REQUEST = 32   # IRpcSensorRequest_Data  (AP -> MCU)
MSG2SSP_AP_MCU_SET_TIME = 0xFE  # kernel ssp_i2c.c::set_time()
MSG2SSP_INST_CURRENT_TIMESTAMP = 0xA7  # kernel ssp_bbd.c::bbd_send_timestamp()
RPC_SENSOR_RESPONSE = 33  # IRpcSensorResponse_Data (MCU -> AP, kernel consumes)
RPC_NAVIGATION_REQUEST = 30   # IRpcNavigationRequest_Data  (AP -> MCU GNSS)
RPC_NAVIGATION_RESPONSE = 31  # IRpcNavigationResponse_Data (MCU -> AP GNSS)

# Shared-owner GNSS version-query handshake (nuxel_mcu_owner runtime dir).
GNSS_REQUEST_PATH = "/run/nuxel-mcu/gnss-version-request.json"
GNSS_RESULT_PATH = "/run/nuxel-mcu/gnss-version-result.json"
GNSS_AUTH_GATE = "/run/nuxel/ssp-06_01/gnss-owner-authorized"
# The MCU's transport-layer reliable receive state is shared by every RPC
# carried on /dev/ttyBCM (the firmware loader's MemoryWrite queue and the
# GNSS RPC-30 channel live in the same TL session).  After a fresh firmware
# load + application start the loader's last reliable packet was the
# post-start GetVersion at sequence 0, so the next reliable sequence the MCU
# accepts is 1.  Persist the next value per boot so a bridge restart continues
# the same TL session rather than restarting at 0 (which the MCU rejects with
# F_ACK|F_REL_NACK carrying its last accepted sequence).
GNSS_RELIABLE_PATH = "/run/nuxel-mcu/gnss-reliable-seq.json"
GNSS_RELIABLE_GEN_PATH = "/run/nuxel-mcu/gnss-reliable-gen.txt"
GNSS_MEIF_SEQ_PATH = "/run/nuxel-mcu/gnss-meif-seq.json"
GNSS_PACKET_SEQ_PATH = "/run/nuxel-mcu/gnss-packet-seq.json"
# Vendor lhd RPC-30 chunking: the MEIF byte stream (a5 93 ... a5 68) is cut
# into <= 0x3e8-byte chunks (lhd 0x36068..0x36178: `cmp w8,#0x3e8; csel`),
# each carried as its own RPC-30 message; the RPC engine rejects any RPC
# record >= 0x400 bytes (lhd 0x3e514 `cmp w10,#0x400; b.lo`).  A larger MEIF
# frame sent as one RPC-30 is silently dropped by the peer (no ACK, no NACK).
GNSS_RPC30_CHUNK = 1000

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


def _decode_version_fields_from_packet(packet):
    """Extract the 7-byte version record from a response inner packet.

    The response inner packet is ``0xe0 0x00 <body> 0xe0 0x01``; the body
    dispatches to Pike ParseMethod(0x10, 2) which reads the 7-byte record
    ``u8 flags, u8 interface_version, u8 version_byte, u32 image_version``
    (little-endian).  Returns (flags, iface_ver, ver_byte, image_ver) or None.
    """
    if not isinstance(packet, (bytes, bytearray)) or len(packet) < 4:
        return None
    data = bytes(packet)
    start = data.find(b"\xe0\x00")
    if start >= 0:
        cursor = start + 2
    else:
        if b"\xe0" in data:
            return None
        cursor = 0
    body = bytearray()
    while cursor < len(data):
        b = data[cursor]
        cursor += 1
        if b == 0xE0:
            if cursor >= len(data):
                return None
            nxt = data[cursor]
            cursor += 1
            if nxt == 0x01:
                break
            if nxt == 0x02:
                body.append(0xE0)
            elif nxt == 0x03:
                body.append(0x11)
            elif nxt == 0x04:
                body.append(0x13)
            else:
                return None
        else:
            body.append(b)
    if len(body) < 7:
        return None
    # The seven-byte application record is the final seven bytes of the body.
    record = bytes(body[-7:])
    flags = record[0]
    iface_ver = record[1]
    ver_byte = record[2]
    image_ver = int.from_bytes(record[3:7], "little")
    return (flags, iface_ver, ver_byte, image_ver)


def _parse_gnss_meif_reply(rpc_data):
    """Validate one firmware RPC-31 MEIF frame, including both length fields.

    The sequence at MEIF offset 4 belongs to the receiver's transmit counter.
    Live RPC-31 replies carry 0x0101, 0x0102, 0x0203 while our corresponding
    requests carried 0x0001, 0x0001, 0x0002.  It is not a request echo.
    """
    if not isinstance(rpc_data, (bytes, bytearray)) or len(rpc_data) < 14:
        return None
    blob = bytes(rpc_data)
    if int.from_bytes(blob[:2], "little") != len(blob) - 2:
        return None
    meif = blob[2:]
    if not meif.startswith(b"\xa5\x93") or not meif.endswith(b"\xa5\x68"):
        return None
    raw = bytearray()
    i = 2
    end = len(meif) - 2
    while i < end:
        b = meif[i]
        i += 1
        if b == 0xA5:
            if i >= end or meif[i] != 0xA5:
                return None
            i += 1
        raw.append(b)
    if len(raw) < 8 or int.from_bytes(raw[2:4], "little") != len(raw) - 2:
        return None
    if int.from_bytes(raw[-2:], "little") != sum(raw[:-2]) & 0xFFFF:
        return None
    msg_id = int.from_bytes(raw[:2], "little")
    out = {"msg_id": msg_id, "rx_serial": int.from_bytes(raw[4:6], "little"),
           "body": bytes(raw[6:-2])}
    if msg_id == 0x8002:
        if len(raw) < 10:
            return None
        packet_len = int.from_bytes(raw[6:8], "little")
        if packet_len > len(raw) - 10:
            return None
        out["packet"] = bytes(raw[8:8 + packet_len])
    return out


def _parse_meif_nack_body(body):
    """Decode a MEIF NACK body to ``(reason, detail)`` (matched meif_nack_msg).

    Matched DTK9 gpsd 0x47ed7c reads the u16 little-endian wire body as
    ``reason = body[0], detail = body[1]``.  The historical code in this file
    inverted the two bytes, so a real ``0x0100`` was mislabeled as reason 0
    detail 1.  Keep the wire bytes authoritative and fail closed on short
    payloads.
    """
    if not isinstance(body, (bytes, bytearray)) or len(body) < 2:
        return None
    return int(body[0]), int(body[1])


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


def _gnss_reliable_load():
    """Read the next reliable sequence for the shared TL session.

    The value is per-boot (tmpfs); the default 1 continues after the firmware
    loader's post-start GetVersion at reliable sequence 0.  A NACK from the
    MCU always overrides this via its reported last-accepted value.
    """
    try:
        import json as _json
        with open(GNSS_RELIABLE_PATH) as f:
            doc = _json.load(f)
        v = int(doc.get("next"))
        if 0 <= v <= 255:
            return v
    except (OSError, ValueError, TypeError):
        pass
    return 1


def _gnss_reliable_store(value):
    """Persist the next reliable sequence (best effort, atomic)."""
    try:
        import json as _json
        tmp = GNSS_RELIABLE_PATH + ".tmp"
        with open(tmp, "w") as f:
            _json.dump({"next": int(value) & 0xFF}, f)
        os.replace(tmp, GNSS_RELIABLE_PATH)
    except OSError:
        pass


def _gnss_meif_load(generation):
    """Return the next host MEIF serial for this firmware generation."""
    try:
        import json as _json
        with open(GNSS_MEIF_SEQ_PATH) as f:
            doc = _json.load(f)
        value = doc.get("next")
        if doc.get("generation") == generation and type(value) is int and 0 <= value <= 0xFFFF:
            return value
    except (OSError, ValueError, TypeError):
        pass
    return 0


def _gnss_meif_store(generation, value):
    """Persist the pre-send codec counter for this firmware generation.

    The stored value is codec state before the next ``EncodeData`` call.
    ``build_full_meif_8002`` consumes that counter and places
    ``(seq & 0xff00) | ((seq + 1) & 0xff)`` in the envelope, then the next
    pre-send state is that same on-wire value because the vendor's increment
    is low-byte-only (codec ``+0xc20``; EncodeData 0x48637c).
    """
    try:
        import json as _json
        tmp = GNSS_MEIF_SEQ_PATH + ".tmp"
        with open(tmp, "w") as f:
            _json.dump({"generation": generation, "next": int(value) & 0xFFFF}, f)
        os.replace(tmp, GNSS_MEIF_SEQ_PATH)
    except OSError:
        pass


def _gnss_packet_state_load(generation):
    """Return ``(packet_seq, reliable_element_id)`` for this firmware load."""
    try:
        import json as _json
        with open(GNSS_PACKET_SEQ_PATH) as f:
            doc = _json.load(f)
        ps = doc.get("packet_seq")
        eid = doc.get("element_id")
        if (doc.get("generation") == generation and type(ps) is int
                and 0 <= ps <= 0xFF and type(eid) is int
                and 0 <= eid <= 0xFF):
            return ps, eid
    except (OSError, ValueError, TypeError):
        pass
    return 0, 0


def _gnss_packet_state_store(generation, packet_seq, element_id):
    """Persist independent PacketManager/element counters for this load."""
    try:
        import json as _json
        tmp = GNSS_PACKET_SEQ_PATH + ".tmp"
        with open(tmp, "w") as f:
            _json.dump({"generation": generation,
                        "packet_seq": int(packet_seq) & 0xFF,
                        "element_id": int(element_id) & 0xFF}, f)
        os.replace(tmp, GNSS_PACKET_SEQ_PATH)
    except OSError:
        pass


def _gnss_reliable_generation():
    """Return the boot id + firmware load serial for sequence-reuse checks.

    The reliable counter is per-boot and per firmware load.  Resetting it only
    after observing that the MCU state file changed to a new firmware load
    avoids reusing an old reliable sequence inside the same firmware session.
    """
    import json as _json
    try:
        with open("/run/nuxel-mcu/state.json") as f:
            st = _json.load(f)
        return "%s:%s:%s" % (st.get("boot_id", ""), st.get("serial", ""),
                             st.get("updated_at", ""))
    except (OSError, ValueError, TypeError):
        return ""


def _gnss_reliable_generation_cached(bridge):
    gen = getattr(bridge, "_gnss_reliable_gen", "")
    if gen:
        return gen
    try:
        with open(GNSS_RELIABLE_GEN_PATH) as f:
            return f.read().strip()
    except OSError:
        return ""


def _gnss_wire_record_boundaries(wire: bytes):
    """Return offsets immediately after each Add() record in a wire stream.

    ``records_to_wire`` (GlMeSrdTransaction::Add, gpsd 0x49541c) emits a
    three-byte bit-packed header followed by the payload.  The receiver's
    GlMeSrdPacketManager has a 0x5d0-byte wire buffer (gpsd 0x496c24): a
    receiver-parameter walk with 1072 bytes of records therefore cannot be
    one Complete/flush.  The matched programmer starts a new transaction at
    its natural 28-record and 100-record boundaries; preserve any supplied
    record boundaries instead of splitting an escaped 0x8002 frame in the
    middle.  Returns [] when the stream cannot be parsed (fail closed).
    """
    if not isinstance(wire, (bytes, bytearray)) or not wire:
        return []
    data = bytes(wire)
    off = 0
    ends = []
    while off + 3 <= len(data):
        h0, h1, h2 = data[off], data[off + 1], data[off + 2]
        plen = (h0 | ((h1 & 0xC0) << 2) | ((h1 & 0x20) << 5))
        # method id is h1 & 0x1f; sub id is h2; the 11-bit length is capped
        # by the vendor Add implementation at 0x7ff.
        if plen > 0x7FF:
            return []
        nxt = off + 3 + plen
        if nxt > len(data):
            return []
        ends.append(nxt)
        off = nxt
    return ends if off == len(data) else []


class Bridge:
    def __init__(self, args):
        self.args = args
        self.sensor_fd = None
        self.tty_fd = None
        self.stopping = False
        self.rx_buf = bytearray()
        self.tx_seq = 0
        self._gnss_pending = None
        self._gnss_reliable_seq = _gnss_reliable_load()
        self._gnss_reliable_gen = _gnss_reliable_generation()
        self._gnss_meif_gen = self._gnss_reliable_gen
        self._gnss_meif_seq = _gnss_meif_load(self._gnss_meif_gen)
        (self._gnss_packet_seq,
         self._gnss_element_id) = _gnss_packet_state_load(self._gnss_meif_gen)
        try:
            with open(GNSS_RELIABLE_GEN_PATH) as _gf:
                prev_gen = _gf.read().strip()
        except OSError:
            prev_gen = ""
        if self._gnss_reliable_gen and prev_gen != self._gnss_reliable_gen:
            # New boot / fresh firmware load: the MCU loader ends at seq 0.
            self._gnss_reliable_seq = 1
            try:
                with open(GNSS_RELIABLE_GEN_PATH, "w") as _gf:
                    _gf.write(self._gnss_reliable_gen)
            except OSError:
                pass
        self._gnss_rx_buf = bytearray()
        self.meif_parser = _meif_rx.MeifFrameParser() if _meif_rx is not None else None
        self.meif_rx_frames = 0
        self.bounded_rx_chunks = deque(maxlen=64)
        self.bounded_rx_packets = deque(maxlen=64)
        # bounded GNSS transaction timeline (tx / ack / nack / retry / timeout)
        self.gnss_events = deque(maxlen=64)
        # Single TL demultiplexer for the shared /dev/ttyBCM stream.  The
        # kernel's bbd_rpc_lh.c already validates CRC, reliable sequence and
        # RPC framing, then hands *all* non-sensor packets (RPC-30/31 GNSS,
        # firmware RPC-3, etc.) to this owner.  Parsing them with the same
        # state machine here is the receive-side half of the native peer
        # contract; it avoids scanning for byte patterns and survives arbitrary
        # chunk boundaries and concatenated packets.
        self._gnss_tl_parser = (_gnss_tl.TransportLayerParser()
                                  if _gnss_tl is not None else None)
        self._gnss_tl_session = (_gnss_tl.TransportLayerSession(
            self._gnss_tl_parser) if _gnss_tl is not None else None)
        self._gnss_tl_packets = 0
        self._gnss_tl_bad = 0
        self._gnss_gnss_packets = 0
        self._gnss_gnss_rpcs = 0
        self._gnss_rx_rpc_any = 0
        self._gnss_other_packets = 0
        self._gnss_last_rx_rpc = None
        self._tty_rx_seen = 0
        # TL internal-sync state (matched DTK9 lhd).  The MCU RpcEngine must be
        # synchronized (opcode-0 request / opcode-1 response) before any RPC is
        # sent, otherwise it asserts rpc_engine.cpp:222 on the first answer.
        self._gnss_tl_sync_active = False
        self._gnss_tl_sync_token = 0
        # Deferred requests wait in a bounded FIFO while the TL internal sync
        # handshake is outstanding.  A single slot silently dropped every
        # request that arrived during an earlier sync cycle (observed live:
        # the E6 endpoint sweep lost ids 2-4 and most of the queue to
        # overwrites); the queue preserves arrival order instead.
        self._gnss_deferred_q = deque(maxlen=32)
        self._gnss_tl_sync_generation = ""
        self._gnss_tl_sync = {}
        # monotonic time of the last relayed kernel SSP peer frame; the
        # periodic timestamp is gated on it (drain ordering, see run()).
        self._last_peer_frame_t = 0.0
        self._status_path = os.path.join(os.path.dirname(PHASE_PATH), "stats.json")
        self.stats = {
            "peer_frames": 0,
            "tl_sent": 0,
            "bad_frames": 0,
            "write_errors": 0,
            "bytes_in": 0,
            "bytes_out": 0,
            "gnss_rx_packets": 0,
            "gnss_rx_rpcs": 0,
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
            self._last_peer_frame_t = time.monotonic()
            sent_count += 1
            if self.args.verbose:
                log("peer->tl seq=%d cmd=0x%02x len=%d opt=0x%04x data=0x%08x "
                    "payload=%d wire=%d"
                    % (self.tx_seq - 1, cmd, length, options, data,
                       len(payload), len(wire)))
        return sent_count

    # -- shared-owner GNSS transport (RPC-30 request/reply on the owned tty) --
    def _drain_gnss_tty_rx(self):
        """Drain /dev/ttyBCM and demultiplex by verified TL/RPC semantics.

        With the native peer attached, the kernel's BBD transport decoder has
        already checked TL CRC/flags/reliable sequence and stripped sensor RPC
        33 before calling ``bcm_on_packet_received``.  It forwards the complete
        TL stream to this owner.  We consume it through the same bounded TL
        parser used for serialization, then dispatch by RPC id: RPC-30/31 are
        GNSS, everything else remains diagnostic/other.  This never inspects
        payload byte signatures and never consumes sensor traffic (the kernel
        delivers that through the SSP state machine).
        """
        if self.tty_fd is None or _gnss_tl is None:
            return 0
        try:
            chunk = os.read(self.tty_fd, 4096)
        except BlockingIOError:
            return 0
        except OSError as exc:
            # ttyBCM can return EIO from the character driver when the peer's
            # ISR/workqueue has no kernel userspace reader left; that is a
            # transport status, not an unhandled process crash.  Bounded
            # diagnostics let the supervisor recover instead of respawning in
            # a tight loop.
            self.stats["rx_errors"] = self.stats.get("rx_errors", 0) + 1
            if self.args.verbose and self.stats["rx_errors"] <= 8:
                log("ttyBCM read error (will retry bounded): %s" % exc)
            return 0
        if not chunk:
            return 0
        self._tty_rx_seen += len(chunk)
        if self._gnss_tl_session is not None:
            packets, ack_intents = self._gnss_tl_session.process(chunk)
        else:
            packets, ack_intents = [], []
        self._gnss_tl_bad = self._gnss_tl_parser.garbage_bytes
        self.bounded_rx_sink(chunk)
        if hasattr(self, "on_transport_rx"):
            self.on_transport_rx(chunk)
        # Exactly one ACK policy for the shared owner: the session above
        # decided whether this packet needs PACKET_ACK / RELIABLE_ACK / NACK.
        # Transmit those intents using the owner's single outbound sequence.
        # Only the packets accepted by TransportLayerSession can produce an
        # intent; correlate each intent back to its decoded pkt so INTERNAL
        # and IGNORE_SEQID notifications are never answered with a TL ACK.
        # Matching by the acknowledged seq_id (rather than zipping the two
        # lists) keeps the association correct when a burst contains several
        # packets and some are filtered by the session policy.
        pending_acks = list(ack_intents)
        for _pkt in packets:
            _seq_for_intent = _pkt.get("seq_id")
            for _idx, _ack in enumerate(pending_acks):
                _ack_seq, _ack_flags, _ack_details = _ack
                if _ack_seq == _seq_for_intent:
                    self._gnss_emit_ack_intent(
                        _ack_seq, _ack_flags, _ack_details, pkt=_pkt)
                    pending_acks.pop(_idx)
                    break
        for _ack_seq, _ack_flags, _ack_details in pending_acks:
            self._gnss_emit_ack_intent(_ack_seq, _ack_flags, _ack_details)
        handled = 0
        for pkt in packets:
            self._gnss_tl_packets += 1
            # bounded, payload-free receipt evidence for transport debugging
            self.bounded_rx_packets.append({
                "seq_id": pkt.get("seq_id"),
                "flags": pkt.get("flags"),
                "payload_size": pkt.get("payload_size"),
                "reliable": bool(pkt.get("reliable")),
                "reliable_seq": pkt.get("reliable_seq"),
                "ack": bool(pkt.get("ack")),
                "ack_seq": pkt.get("ack_seq"),
                "reliable_ack_seq": pkt.get("reliable_ack_seq"),
                "reliable_nack_seq": pkt.get("reliable_nack_seq"),
                "payload_hex": bytes(pkt.get("payload") or b"")[:160].hex(),
            })
            self.stats["gnss_rx_packets"] = self._gnss_tl_packets
            self.stats["tty_rx_bytes"] = self._tty_rx_seen
            self._gnss_handle_transport_ack(pkt)
            if pkt.get("internal"):
                self._gnss_handle_internal_message(pkt)
                continue
            if pkt.get("payload_size", 0) > 0 and not pkt.get("ack"):
                self._gnss_event(ev="raw_rx", seq_id=pkt.get("seq_id"),
                                 flags=pkt.get("flags"),
                                 payload_size=pkt.get("payload_size"),
                                 payload_hex=bytes(pkt.get("payload") or b"")[:256].hex())
                try:
                    raw_path = "/run/nuxel-ssp-bridge/gnss-rx-%d.bin" % int(time.monotonic() * 1000)
                    with open(raw_path, "wb") as _rf:
                        _rf.write(bytes(pkt.get("payload") or b"")[:4096])
                    self.stats["gnss_last_raw_path"] = raw_path
                except OSError:
                    pass
            try:
                rpcs = _gnss_tl.parse_rpc_payload(pkt["payload"])
            except ValueError:
                self._gnss_tl_bad += 1
                continue
            pending_now = getattr(self, "_gnss_pending", None) or {}
            for rpc_id, rpc_data in rpcs:
                self._gnss_last_rx_rpc = rpc_id
                self.stats["last_rx_rpc"] = rpc_id
                self._gnss_rx_rpc_any += 1
                self.stats["gnss_rx_rpc_any"] = self._gnss_rx_rpc_any
                if pending_now.get("kind") in ("probe", "raw") and rpc_id not in (
                        RPC_SENSOR_REQUEST, RPC_SENSOR_RESPONSE):
                    # Probe endpoint mapping: collect every non-sensor reply
                    # record inside the probe window.  Spontaneous RPC-24
                    # notifications also land here; the result carries them all
                    # with arrival deltas so request-driven replies can be told
                    # apart from autonomous bursts offline.  Raw capture only.
                    rx_list = pending_now.setdefault("probe_rx", [])
                    if len(rx_list) < 16:
                        entry = {
                            "rpc_id": rpc_id,
                            "n": len(rpc_data),
                            "hex": bytes(rpc_data)[:512].hex(),
                            "dt_ms": int((time.monotonic() - pending_now.get(
                                "started", time.monotonic())) * 1000),
                            "frame": {
                                "seq_id": pkt.get("seq_id"),
                                "flags": pkt.get("flags"),
                                "reliable": bool(pkt.get("reliable")),
                                "reliable_seq": pkt.get("reliable_seq"),
                            },
                        }
                        if rpc_id == 0x18:
                            diagnostic = decode_rpc24_diagnostic(rpc_data)
                            if diagnostic is not None:
                                entry["rpc24"] = diagnostic
                                self.stats["rpc24_line"] = diagnostic["line"]
                                self.stats["rpc24_source"] = diagnostic["source"]
                        rx_list.append(entry)
                    continue
                if rpc_id not in (RPC_NAVIGATION_REQUEST,
                                  RPC_NAVIGATION_RESPONSE):
                    self._gnss_other_packets += 1
                    decoded = _decode_known_rpc(rpc_id, rpc_data)
                    ev = {"ev": "rx_rpc_other", "rpc": rpc_id,
                          "n": len(rpc_data),
                          "hex": bytes(rpc_data)[:64].hex()}
                    if decoded:
                        ev["decoded"] = decoded
                    self._gnss_event(**ev)
                    continue
                self._gnss_gnss_rpcs += 1
                self.stats["gnss_rx_rpcs"] = self._gnss_gnss_rpcs
                self._gnss_gnss_packets += 1
                handled += 1
                self._consume_gnss_tl_packet(pkt, rpc_id, rpc_data)
        return handled

    def _gnss_event(self, **kw):
        kw["t"] = time.monotonic()
        self.gnss_events.append(kw)
        # Keep the bounded diagnostic timeline visible even when a request
        # never completes (for example an RPC-24 notification burst).
        self._flush_status(force=True)

    def _gnss_emit_ack_intent(self, ack_seq, flags, details, pkt=None):
        """Transmit one session-owned TL acknowledgement intent.

        The session (TransportLayerSession) is the sole policy owner and does
        not allocate wire sequence numbers.  This function uses the one
        outbound TL sequence allocator owned by the bridge.

        Firmware notifications with IGNORE_SEQID do not advance the packet
        sequence domain. The observed RPC-24 flags are 0x280 (EXTENDED plus
        IGNORE_SEQID), without INTERNAL. Preserve the XLIV suppression until
        a matched vendor transmit trace establishes an alternative policy.
        """
        if pkt is not None and (pkt.get("internal") or pkt.get("ignore_seqid")):
            self._gnss_event(ev="tl_ack_suppressed", seq=ack_seq, flags=flags,
                             pkt_flags=pkt.get("flags"))
            return False
        if _gnss_tl is None or self.tty_fd is None:
            return False
        try:
            wire = _gnss_tl.build_frame(self.tx_seq & 0xFF, b"", flags, details)
            self._write_all_tty(wire)
        except (OSError, ValueError) as exc:
            self.stats["tl_ack_errors"] = self.stats.get("tl_ack_errors", 0) + 1
            if getattr(self.args, "verbose", False) and self.stats["tl_ack_errors"] <= 8:
                log("TL ack write failed: %s" % exc)
            return False
        self.tx_seq = (self.tx_seq + 1) & 0xFF
        self.stats["tl_acks_sent"] = self.stats.get("tl_acks_sent", 0) + 1
        self._gnss_event(ev="tl_ack", seq=ack_seq, flags=flags,
                         details={str(k): v for k, v in details.items()},
                         tx_seq=(self.tx_seq - 1) & 0xFF, wire_hex=wire.hex())
        if getattr(self.args, "verbose", False):
            log("TL ack intent sent for seq=%d flags=0x%x tl=%d"
                % (ack_seq, flags, (self.tx_seq - 1) & 0xFF))
        return True

    def reset_gnss_tl_generation(self):
        """Invalidate all TL sequence/reliability state for a new MCU generation."""
        if self._gnss_tl_session is not None:
            self._gnss_tl_session.new_generation()
        # A fresh firmware generation must re-synchronize the internal TL
        # session before the next RPC (matched DTK9 lhd startup sequence).
        self._gnss_tl_sync_active = False
        self._gnss_tl_sync_generation = ""
        self._gnss_tl_sync = {}
        self._gnss_deferred_q.clear()

    def _expire_gnss_sync(self):
        """Bound the TL internal-sync handshake.

        If the MCU never answers the opcode-0 sync request, clear the active
        flag and let the deferred request re-fire (the sync gate retries with
        a fresh token).  Bound total attempts so a permanently-silent MCU can
        never spin the owner in a sync loop; publish a fail-closed result for
        the deferred request once it is abandoned.
        """
        if not self._gnss_tl_sync_active:
            return
        started = self._gnss_tl_sync.get("started", time.monotonic())
        if time.monotonic() - started < 2.0:
            return
        attempts = self._gnss_tl_sync.get("attempts", 0)
        self._gnss_event(ev="tl_sync_timeout", token=self._gnss_tl_sync_token,
                         attempts=attempts)
        self._gnss_tl_sync_active = False
        if attempts >= 5:
            # The MCU never synchronizes; fail closed rather than loop.
            # Retire only the oldest queued request with an explicit failed
            # result; the remaining queue is retried on the next cycle so a
            # burst of requests cannot be silently eaten by one dead sync.
            if self._gnss_deferred_q:
                deferred = self._gnss_deferred_q.popleft()
                self._publish_gnss_result({
                    "token": str(deferred.get("token") or ""),
                    "ok": False,
                    "error": "TL internal sync response absent (attempts >= 5)"})
            self._gnss_tl_sync = {}
            self._gnss_tl_sync_generation = ""
            return
        # Retry on the next _drain_gnss_ipc pass via the deferred request.
        # Reset the generation so the sync gate re-fires (sends a fresh sync).
        self._gnss_tl_sync_generation = ""

    def _gnss_send_init_chunk(self, pending, chunk, reliable_seq):
        """Emit one MEIF chunk as an RPC-30 reliable packet (vendor chunking).

        Each chunk is ``u16(len) + chunk`` inside an RPC-30 record, exactly as
        ``lhd RpcTxNavigationEncoder::Data`` serializes one <=1000-byte piece
        of the a5-framed MEIF stream.
        """
        tl_seq = self.tx_seq & 0xFF
        record = _gnss_tl.build_rpc_packet(
            RPC_NAVIGATION_REQUEST, struct.pack("<H", len(chunk)) + chunk)
        wire = _gnss_tl.build_frame(tl_seq, record, F_RELIABLE,
                                    {F_RELIABLE: reliable_seq})
        self._write_all_tty(wire)
        self.tx_seq = (self.tx_seq + 1) & 0xFF
        self.stats["gnss_last_reliable_seq"] = reliable_seq
        self._gnss_event(ev="tx_chunk", rel=reliable_seq, tl=tl_seq,
                         idx=pending.get("chunk_index", 0), n=len(chunk))
        if self.args.verbose:
            log("gnss init chunk %d sent (rel=%d tl=%d len=%d)"
                % (pending.get("chunk_index", 0), reliable_seq, tl_seq,
                   len(chunk)))

    def _gnss_send_nvram_record(self, pending, record_bytes, reliable_seq):
        """Emit one 0x48e330-stuffed BRI NV-RAM record as a reliable RPC-30.

        The BRI layer serializer (Bri_RequestNvRamWord7 -> 0x48e330) produces
        the raw 0xe0-stuffed record; it is NOT MEIF 0x8002-wrapped.  It is
        carried in the same RPC-30 navigation channel (u16 len + record) as
        the verified ESW stream.
        """
        tl_seq = self.tx_seq & 0xFF
        record = _gnss_tl.build_rpc_packet(
            RPC_NAVIGATION_REQUEST,
            struct.pack("<H", len(record_bytes)) + record_bytes)
        wire = _gnss_tl.build_frame(tl_seq, record, F_RELIABLE,
                                    {F_RELIABLE: reliable_seq})
        self._write_all_tty(wire)
        self.tx_seq = (self.tx_seq + 1) & 0xFF
        self.stats["gnss_last_reliable_seq"] = reliable_seq
        self._gnss_event(ev="tx_nvram", rel=reliable_seq, tl=tl_seq,
                         idx=pending.get("chunk_index", 0),
                         n=len(record_bytes))
        if self.args.verbose:
            log("gnss nvram record %d sent (rel=%d tl=%d len=%d)"
                % (pending.get("chunk_index", 0), reliable_seq, tl_seq,
                   len(record_bytes)))

    def _gnss_tl_send_sync(self, generation=""):
        """Perform the TL internal-sync handshake (matched DTK9 lhd).

        The MCU RpcEngine asserts rpc_engine.cpp:222 on the first RPC it
        answers when its transport session was never synchronized.  lhd sends
        an internal TL message ``[0x00, token]`` with flags
        INTERNAL|IGNORE_SEQID (0x300 wire: EXTENDED|INTERNAL|IGNORE_SEQID)
        before any RPC, then uses the 8-byte opcode-1 reply to seed the
        reliable send/receive bases.  This emits exactly that request using
        the owner's single outbound sequence.  Idempotent: a sync is only
        outstanding once per firmware generation.
        """
        if _gnss_tl is None or self.tty_fd is None:
            return False
        gen = generation or _gnss_reliable_generation()
        if self._gnss_tl_sync_active and self._gnss_tl_sync_generation == gen:
            return True
        self._gnss_tl_sync_token = (self._gnss_tl_sync_token + 1) & 0xFF
        tl_seq = self.tx_seq & 0xFF
        wire = _gnss_tl.build_internal_sync_frame(tl_seq, self._gnss_tl_sync_token)
        self._write_all_tty(wire)
        self.tx_seq = (self.tx_seq + 1) & 0xFF
        self._gnss_tl_sync_active = True
        self._gnss_tl_sync_generation = gen
        self._gnss_tl_sync = {
            "token": self._gnss_tl_sync_token,
            "tl_seq": tl_seq,
            "started": time.monotonic(),
            "attempts": self._gnss_tl_sync.get("attempts", 0) + 1,
        }
        self.stats["tl_sync_sent"] = self.stats.get("tl_sync_sent", 0) + 1
        self._gnss_event(ev="tl_sync_tx", token=self._gnss_tl_sync_token,
                         tl=tl_seq, generation=gen, wire_hex=wire.hex())
        if getattr(self.args, "verbose", False):
            log("TL internal sync sent (token=%d tl=%d gen=%s)"
                % (self._gnss_tl_sync_token, tl_seq, gen))
        return True

    def _gnss_handle_internal_message(self, pkt):
        """Handle an internal TL message (INTERNAL flag).

        The only internal message the firmware emits that the shared owner must
        act on is the opcode-1 sync response (8 bytes).  Its bases are APPLIED to
        this owner's sequence state exactly as the matched DTK9 lhd applies them
        at ``0x40a9c..0x40aec``:

            outbound packet seq (+0xc56) = d[2] + 1
            reliable send base (+0x34f0) = d[4] + 1
            next reliable receive(+0x34f1) = d[4]

        The vendor gates the apply on sync-active and a matching token echo, so
        this does the same: a response whose token is not the outstanding one is
        recorded but never mutates sequence state.  Other internal opcodes are
        bounded observations only.
        """
        self._gnss_other_packets += 1
        synced = _gnss_tl.parse_internal_sync_response(
            bytes(pkt.get("payload") or b"")) if _gnss_tl is not None else None
        if synced is None:
            self._gnss_event(ev="tl_internal",
                             payload_hex=bytes(pkt.get("payload") or b"")[:64].hex())
            return
        # Vendor gate 1: only an outstanding sync may be answered.
        token_ok = (self._gnss_tl_sync_active
                    and synced["token"] == self._gnss_tl_sync_token)
        active_gen = self._gnss_tl_sync_generation
        self._gnss_tl_sync_active = False
        self._gnss_tl_sync["response"] = synced
        self._gnss_tl_sync["answered"] = time.monotonic()
        self.stats["tl_sync_done"] = self.stats.get("tl_sync_done", 0) + 1

        applied = {}
        if token_ok:
            # Vendor gate 2 equivalent: seed the owner's single outbound TL
            # packet-sequence domain from the peer's reported base.  Without this
            # the owner keeps transmitting on its own stale counter (observed live:
            # RPC-0 sent at TL seq 147 while the MCU context was ~213/216).
            prev_tx = self.tx_seq & 0xFF
            self.tx_seq = synced["next_packet_seq"]
            applied["tx_seq"] = (prev_tx, self.tx_seq)
            # Reliable bases: send base and next-receive both derive from d[4].
            rel_prev = self._gnss_reliable_seq & 0xFF
            self._gnss_reliable_seq = synced["next_reliable_send"]
            _gnss_reliable_store(self._gnss_reliable_seq)
            applied["reliable_seq"] = (rel_prev, self._gnss_reliable_seq)
            # Receive-side reliable base for the session's duplicate detection.
            if self._gnss_tl_session is not None:
                self._gnss_tl_session.reliable_seq = synced[
                    "next_reliable_receive"] & 0xFF
            self.stats["gnss_reliable_seq"] = self._gnss_reliable_seq
        else:
            self._gnss_event(ev="tl_sync_token_mismatch",
                             token=synced["token"],
                             expected=self._gnss_tl_sync_token,
                             active=self._gnss_tl_sync_active)

        self._gnss_event(ev="tl_sync_rx", token=synced["token"],
                         applied=token_ok, generation=active_gen,
                         next_packet_seq=synced["next_packet_seq"],
                         next_reliable_send=synced["next_reliable_send"],
                         next_reliable_receive=synced["next_reliable_receive"],
                         f428=synced["f428"],
                         f431_minus_one=synced["f431_minus_one"])
        if getattr(self.args, "verbose", False):
            log("TL internal sync response: %s applied=%s" % (synced, token_ok))

    def _gnss_sync_meif_serial(self, reply):
        """Apply the matched vendor host rule for a MEIF "unexpected serial" NACK.

        Disassembly of the hash-matched DTK9 ``gpsd`` ``GlMeMeifCodec::
        SetInputPacket`` (0x486584) shows the exact host reaction:

            ldrb w21, [x19, #6]        ; body[0] = reason
            tst  w21, #0xff
            b.ne done                  ; only reason == 0 is handled
            ldrb w8, [x19, #5]         ; byte at MEIF buffer offset 5
            strb w8, [x20, #0xc20]     ; codec transmit-sequence low byte

        The received MEIF header is ``u16 msg_id (0..1) | u16 length (2..3)
        | u16 sequence (4..5) | body (6..)``, so ``[x19, #5]`` is the high
        byte of the reply's sequence u16 (the bridge parses that u16 as
        ``rx_serial``).  This is the receiver's "chip received sequence"
        byte logged by the same function as ``ME2PESEQ ... chip rcvd seq``.

        The vendor host does NOT use the NACK ``detail`` byte for the
        ``GlMeMeifCodec::EncodeData`` sequence counter; the detail is only
        the rejected host low byte.  The separate ``GlPe_MeIfImpl`` field
        ``+0x26`` (``GetSerial``/``meif_nack_msg`` 0x47ed7c) is an unrelated
        PeMeIf-originated serial domain and must not be confused with the
        0x8002 codec state at codec+0xc20.

        The bridge therefore sets the low byte of the persisted pre-send
        MEIF state to ``(rx_serial >> 8) & 0xff`` for a reason-0 NACK.  The
        next EncodeData advances that byte by one (the vendor transform
        ``(seq & ~0xff) | ((seq + 1) & 0xff)``), so the next wire value is
        ``chip_rcvd_seq + 1``.
        """
        if not isinstance(reply, dict) or reply.get("msg_id") != 1:
            return None
        body = _parse_meif_nack_body(reply.get("body") or b"")
        if body is None or body[0] != 0:
            return None
        # Vendor SetInputPacket: codec+0xc20 low byte = received buffer[5],
        # which is the high byte of the u16 the bridge calls rx_serial.
        rx_serial = int(reply.get("rx_serial") or 0) & 0xFFFF
        chip_rcvd_seq = (rx_serial >> 8) & 0xFF
        new_next = (int(self._gnss_meif_seq) & 0xFF00) | chip_rcvd_seq
        if new_next != self._gnss_meif_seq:
            self._gnss_meif_seq = new_next
            _gnss_meif_store(self._gnss_meif_gen, new_next)
            self.stats["gnss_meif_reported_serial"] = chip_rcvd_seq
        self._gnss_event(ev="meif_serial_nack",
                         detail=int(body[1]) & 0xFF,
                         rx_serial=rx_serial,
                         chip_rcvd_seq=chip_rcvd_seq,
                         next_meif_pre_send=new_next)
        return new_next

    def _gnss_handle_transport_ack(self, pkt):
        """Track the MCU's TL reliable ACK/NACK for the shared session.

        The MCU transport acknowledges a reliable packet with
        ``F_ACK|F_REL_ACK`` whose detail is the reliable sequence it accepted,
        or rejects an out-of-sequence packet with ``F_ACK|F_REL_NACK`` whose
        detail is the last reliable sequence it accepted.  Both details pin
        the next sequence the peer will accept: detail + 1 (mod 256).  The
        vendor reliable queue semantics (lhd 0x40674) confirm this: a NACK
        retires the prefix through the reported base and resends the suffix.
        """
        pending = getattr(self, "_gnss_pending", None)
        rel_ack = pkt.get("reliable_ack_seq")
        rel_nack = pkt.get("reliable_nack_seq")
        if rel_ack is None and rel_nack is None:
            return
        if rel_ack is not None:
            # The peer accepted a reliable packet: the session's next sequence
            # is one past what it last accepted.
            self._gnss_event(ev="rel_ack", seq=int(rel_ack),
                             ack_seq=pkt.get("ack_seq"))
            nxt = (int(rel_ack) + 1) & 0xFF
            if nxt != self._gnss_reliable_seq:
                self._gnss_reliable_seq = nxt
                _gnss_reliable_store(nxt)
                self.stats["gnss_reliable_seq"] = nxt
            # Chunked init transaction: after the peer's reliable ACK for the
            # current chunk, send the next chunk (vendor lhd 0x36068 loop).
            chunks = (pending or {}).get("init_chunks") if pending else None
            if (chunks and pending.get("kind") == "init"
                    and int(rel_ack) == pending.get("reliable_seq")):
                ci = pending.get("chunk_index", 0)
                if ci + 1 < len(chunks):
                    pending["chunk_index"] = ci + 1
                    pending["reliable_seq"] = nxt
                    pending["retried"] = False
                    self._gnss_send_init_chunk(pending, chunks[ci + 1], nxt)
                else:
                    # all chunks accepted: application response should follow
                    pending["deadline"] = time.monotonic() + 10.0
            nv = (pending or {}).get("nvram_chunks") if pending else None
            if (nv and pending.get("kind") == "nvram"
                    and int(rel_ack) == pending.get("reliable_seq")):
                ci = pending.get("chunk_index", 0)
                if ci + 1 < len(nv):
                    pending["chunk_index"] = ci + 1
                    pending["reliable_seq"] = nxt
                    pending["retried"] = False
                    self._gnss_send_nvram_record(pending, nv[ci + 1], nxt)
                else:
                    pending["deadline"] = time.monotonic() + 10.0
            return
        # NACK: the peer reports the last reliable sequence it accepted.
        nxt = (int(rel_nack) + 1) & 0xFF
        self._gnss_event(ev="rel_nack", base=int(rel_nack),
                         ack_seq=pkt.get("ack_seq"))
        self.stats["gnss_reliable_nack"] = int(rel_nack)
        if nxt != self._gnss_reliable_seq:
            self._gnss_reliable_seq = nxt
            _gnss_reliable_store(nxt)
            self.stats["gnss_reliable_seq"] = nxt
        if pending is None or pending.get("retried"):
            return
        # Our reliable sequence was out of sequence: the transport told us the
        # peer's base, so retry the SAME pending request exactly once at the
        # sequence the peer expects (never an unbounded loop).
        pending["retried"] = True
        pending["reliable_seq"] = nxt
        try:
            tl_seq = self.tx_seq & 0xFF
            if pending.get("kind") == "init" and pending.get("init_chunks"):
                ci = pending.get("chunk_index", 0)
                chunk = pending["init_chunks"][ci]
                record = _gnss_tl.build_rpc_packet(
                    RPC_NAVIGATION_REQUEST,
                    struct.pack("<H", len(chunk)) + chunk)
                wire = _gnss_tl.build_frame(
                    tl_seq, record, F_RELIABLE, {F_RELIABLE: nxt})
            elif pending.get("kind") in ("nvram", "bri") and pending.get("nvram_chunks"):
                ci = pending.get("chunk_index", 0)
                chunk = pending["nvram_chunks"][ci]
                if pending.get("kind") == "bri":
                    payload = (struct.pack("<H", len(chunk))
                               if pending.get("bri_u16_prefix", True) else b"") + chunk
                    if pending.get("bri_rpc_id", RPC_NAVIGATION_REQUEST) is None:
                        record = payload
                    else:
                        record = _gnss_tl.build_rpc_packet(
                            int(pending["bri_rpc_id"]), payload)
                else:
                    record = _gnss_tl.build_rpc_packet(
                        RPC_NAVIGATION_REQUEST,
                        struct.pack("<H", len(chunk)) + chunk)
                wire = _gnss_tl.build_frame(
                    tl_seq, record, F_RELIABLE, {F_RELIABLE: nxt})
            else:
                # Retry the exact RPC that the peer NACKed. Endpoint probes
                # may carry a control command or a MEIF frame; replacing one
                # with get_version would execute a different operation.  The
                # MEIF codec allocates a serial only for a new encoded request
                # and a transport-layer NACK is a resend, so keep the original
                # wire record/serial unchanged.
                record = pending.get("probe_record")
                if pending.get("kind") == "raw":
                    wire = pending.get("raw_wire")
                    if not wire:
                        raise ValueError("raw retry bytes missing")
                elif pending.get("kind") == "probe":
                    if record is None:
                        raise ValueError("probe retry record missing")
                    wire = _gnss_tl.build_frame(
                        tl_seq, record, F_RELIABLE, {F_RELIABLE: nxt})
                else:
                    wire = _gnss_version.version_request(
                        pending["seq"] & 0xFF, pending["seq"], tl_seq, nxt)
            self._write_all_tty(wire)
            self.tx_seq = (self.tx_seq + 1) & 0xFF
            pending["deadline"] = time.monotonic() + 10.0
            self.stats["gnss_reliable_retry"] = (
                self.stats.get("gnss_reliable_retry", 0) + 1)
            self._gnss_event(ev="retry", rel=nxt, tl=tl_seq)
            if self.args.verbose:
                log("gnss reliable NACK base=%d -> retry reliable_seq=%d tl=%d"
                    % (rel_nack, nxt, tl_seq))
        except (OSError, ValueError) as exc:
            self._publish_gnss_result({
                "token": pending["token"], "ok": False,
                "error": "reliable retry write failed: %s" % exc})
            self._gnss_pending = None

    def _expire_gnss_pending(self):
        """Publish one timeout when an in-flight GNSS query passes its deadline.

        The bridge services IPC and RX on the same event loop.  A request that
        receives no payload-bearing RPC must still be finalized when its
        deadline expires; otherwise the next shared-owner query is refused by
        the single-pending-request invariant.  Timeout is an explicit failed
        result, never a receiver response or a correlated success.
        """
        pending = getattr(self, "_gnss_pending", None)
        if pending is None or time.monotonic() <= pending["deadline"]:
            return False
        try:
            if pending.get("kind") in ("probe", "raw"):
                replies = pending.get("probe_rx") or []
                expected_rpc = pending.get("expected_rpc_id")
                # RPC-24 (0x18) notifications are autonomous firmware assert
                # diagnostics, never request replies.  Classify them apart so
                # an assert storm cannot masquerade as correlation and a real
                # application reply is not discarded because expected_rpc_id
                # was never supplied by the caller.
                app_replies = [r for r in replies if r.get("rpc_id") != 0x18]
                rpc24_count = len(replies) - len(app_replies)
                if expected_rpc is not None:
                    matched = any(r.get("rpc_id") == expected_rpc
                                  for r in app_replies)
                else:
                    # No explicit expectation: correlate on any application-
                    # family reply observed inside the probe window.
                    matched = bool(app_replies)
                self._gnss_event(ev="timeout", kind="probe",
                                 req_rpc=pending.get("bri_rpc_id"),
                                 replies=len(replies), app=len(app_replies),
                                 rpc24=rpc24_count, matched=bool(matched))
                self._publish_gnss_result({
                    "token": pending["token"],
                    "kind": ("raw" if pending.get("kind") == "raw" else "probe"),
                    "ok": True,
                    "correlated": matched,
                    # response_observed means the window collected records at
                    # all; app_reply_count/rpc24_count carry the classification.
                    "response_observed": bool(replies),
                    "timed_out": True,
                    "expected_rpc_id": expected_rpc,
                    "app_reply_count": len(app_replies),
                    "rpc24_count": rpc24_count,
                    "tl_seq": pending.get("tl_seq"),
                    "reliable_seq": pending.get("reliable_seq"),
                    "wire_hex": pending.get("wire_hex"),
                    "req_rpc_id": pending.get("bri_rpc_id"),
                    "replies": replies,
                    "firmware_generation": pending.get(
                        "firmware_generation"),
                })
                return True
            self._gnss_event(ev="timeout", kind=pending.get("kind"),
                             seq=pending.get("seq"),
                             rel=pending.get("reliable_seq"))
            reports = pending.get("state_reports") or []
            self._publish_gnss_result({
                "token": pending["token"], "kind": pending.get("kind"),
                "ok": False, "correlated": bool(reports),
                "error": "%s response timeout" % pending.get("kind", "GNSS"),
                "state_reports": reports})
            log("gnss %s response timeout (token=%s)"
                % (pending.get("kind"), pending["token"]))
        finally:
            self._gnss_pending = None
        return True

    def _consume_gnss_tl_packet(self, pkt, rpc_id, data):
        """Feed one verified RPC-30/31 record to the active GNSS request."""
        pending = getattr(self, "_gnss_pending", None)
        if pending is None:
            return
        if self._expire_gnss_pending():
            return
        if (pending.get("kind") in ("init", "version")
                and rpc_id != RPC_NAVIGATION_RESPONSE):
            return
        if pending.get("kind") == "init":
            result = self._decode_gnss_init_response(pending, data)
            if (pending.get("is_control") and result is not None
                    and result.get("meif_msg_id") == 0):
                # Matched GlMe_PeIfImpl control handler (ram_image 0x81c2fe)
                # emits MEIF ACK (msg 0) for EVERY control message BEFORE the
                # transition dispatch.  An ACK therefore only acknowledges
                # receipt of the control frame; the terminal answer is the
                # STATE_REPORT/ERROR/NACK that follows (or a deadline).
                pending.setdefault("control_acks", []).append(
                    result.get("meif_rx_serial"))
                interim = dict(result)
                interim["provisional"] = True
                interim["control_ack"] = True
                interim["ok"] = False
                interim["application_accepted"] = False
                interim["state_reports"] = list(
                    pending.get("state_reports") or [])
                self._publish_gnss_result(interim)
                return
            if (result is not None
                    and result.get("response_type") == "state_report"):
                # A STATE_REPORT is a correlated receiver-state observation,
                # not terminal transaction acceptance.  Accumulate it, publish
                # an interim view for the live runner, and keep the pending
                # slot armed for the real ACK/ERROR/data reply until deadline.
                pending.setdefault("state_reports", []).append({
                    "current": result.get("meif_state_current"),
                    "current_name": result.get("meif_state_current_name"),
                    "requested": result.get("meif_state_requested"),
                    "requested_name": result.get("meif_state_requested_name"),
                    "rx_serial": result.get("meif_rx_serial"),
                })
                interim = dict(result)
                interim["provisional"] = True
                interim["state_reports"] = list(pending["state_reports"])
                self._publish_gnss_result(interim)
                return
        elif pending.get("kind") in ("nvram", "bri"):
            result = self._decode_gnss_nvram_response(pending, data)
        else:
            result = self._decode_gnss_version_response(pending, data)
        if result is not None:
            # An init transaction is one Complete() MEIF frame.  lhd may
            # carry it in several <=1000-byte RPC-30 pieces, but only the
            # completed frame's ACK is application acceptance; a timeout is
            # an explicit failure.  Do not treat partial transport ACKs as
            # receiver initialization.
            if pending.get("kind") == "init":
                pending.setdefault("chunk_results", []).append(result)
                result = dict(result)
                if pending.get("state_reports"):
                    result["state_reports"] = list(pending["state_reports"])
                result["init_chunk_results"] = list(pending["chunk_results"])
                result["init_chunks_total"] = len(
                    pending.get("init_chunks") or [])
                result["validated_records"] = len(
                    pending.get("wire_records") or [])
                out = result.get("ok") is True
                if out:
                    result["application_accepted"] = True
                    result["response_type"] = "init_accepted"
                elif not result.get("error"):
                    result["error"] = "init transaction not accepted"
            self._publish_gnss_result(result)
            self._gnss_pending = None

    def _decode_gnss_init_response(self, pending, data):
        """Classify an RPC-31 response; only MEIF ACK accepts the transaction."""
        reply = _parse_gnss_meif_reply(data)
        if reply is None:
            return None
        out = self._gnss_meif_result(pending, data, reply)
        self._gnss_sync_meif_serial(reply)
        if reply["msg_id"] == 0:
            out.update(ok=True, application_accepted=True, response_type="ack")
        elif reply["msg_id"] == 4:
            # STATE_REPORT: correlated receiver state observation (decoded in
            # _gnss_meif_result).  It is not transaction acceptance; the
            # pending slot stays armed for the real ACK/ERROR reply.
            out.update(correlated=True, response_observed=True)
        elif reply["msg_id"] == 0x8002:
            out.update(packet_len=len(reply["packet"]),
                       packet_hex=reply["packet"][:2048].hex(),
                       error="unexpected MEIF data response to init")
        elif reply["msg_id"] not in (1, 2):
            out.update(error="unexpected MEIF message 0x%04x" % reply["msg_id"])
        return out

    def _gnss_meif_result(self, pending, data, reply):
        """Construct an observed application outcome, including negative replies."""
        msg_id = reply["msg_id"]
        out = {
            "token": pending["token"], "kind": pending.get("kind"),
            "ok": False, "correlated": True, "response_observed": True,
            "application_accepted": False,
            "meif_msg_id": msg_id, "meif_rx_serial": reply["rx_serial"],
            "meif_tx_serial": pending.get("meif_seq_on_wire"),
            "firmware_generation": pending.get("firmware_generation"),
            "rpc31_len": len(data), "rpc31_hex": bytes(data)[:2048].hex(),
        }
        body = reply["body"]
        nack = _parse_meif_nack_body(body) if msg_id == 1 else None
        if nack is not None:
            reason, detail = nack
            code = int.from_bytes(body[:2], "little")
            # Matched DTK9 gpsd GlPe_MeIfImpl::meif_nack_msg table:
            # 0 unexpected serial, 1 illegal length, 2 checksum error.
            reason_name = {
                0: "unexpected serial",
                1: "illegal length",
                2: "checksum error",
            }.get(reason, "unknown reason")
            out.update(response_type="nack", meif_nack_code=code,
                       meif_nack_reason=reason,
                       meif_nack_detail=detail,
                       error="MEIF NACK 0x%04x (%s)" % (code, reason_name))
        elif msg_id == 2 and len(body) >= 2:
            # Matched DTK9 meif_error_msg decode (0x47fd10 / 0x486d88): the
            # u16 code at body[0] selects the message.  For codes < 0x8000
            # the switch is on ``code - 0x1001`` via table 0x154cc5, and the
            # argument u16 sits at raw offset 8 == body[2]:
            #   0x1001 Illegal state transition %u->%u (from@body[2], to@body[4])
            #   0x1007 Unsupported message 0x%04x received (arg@body[2]).
            code = int.from_bytes(body[:2], "little")
            out.update(response_type="error", meif_error_code=code,
                       error="MEIF error 0x%04x" % code)
            if code == 0x1007 and len(body) >= 4:
                out["unsupported_message"] = int.from_bytes(body[2:4], "little")
                out["error"] = ("MEIF error 0x1007 unsupported message 0x%04x"
                                % out["unsupported_message"])
            elif code == 0x1001 and len(body) >= 10:
                # Matched DTK9 meif_error_msg (0x47fd10) loads the two
                # transition operands with ``ldp w3, w4, [x19, #8]`` — two
                # u32 fields at raw offset 8 (body[2:6]) and 12
                # (body[6:10]).  Decoding them as u16 pair from body[2:6]
                # read the high half of the "from" word as "to" (physical
                # E-opli-3 ctrl_off 1->0 instead of the requested 2).
                out["state_from"] = int.from_bytes(body[2:6], "little")
                out["state_to"] = int.from_bytes(body[6:10], "little")
                out["error"] = ("MEIF error 0x1001 illegal state transition "
                                "%d->%d" % (out["state_from"], out["state_to"]))
            elif code == 0x1001 and len(body) >= 6:
                out["state_from"] = int.from_bytes(body[2:4], "little")
                out["state_to"] = int.from_bytes(body[4:6], "little")
                out["error"] = ("MEIF error 0x1001 illegal state transition "
                                "%d->%d" % (out["state_from"], out["state_to"]))
        elif msg_id == 4 and len(body) >= 4:
            # Matched DTK9 meif_state_report_msg (0x47e420): the message
            # buffer starts at the envelope header, so raw[6] (== body[0]) is
            # the s16 CURRENT state and raw[8] (== body[2]) the u16
            # REQUESTED/new state.  State enum (name table 0x2d868):
            # RESET=0 SETUP=1 OFF=2 SLEEP=3 IDLE=4 ON=5 POWER_SAVE=6 TEST=7
            # SHUTDOWN=8 ERROR=9 PASSTHROUGH=10.
            cur = int.from_bytes(body[0:2], "little", signed=True)
            req = int.from_bytes(body[2:4], "little")
            names = {0: "RESET", 1: "SETUP", 2: "OFF", 3: "SLEEP", 4: "IDLE",
                     5: "ON", 6: "POWER_SAVE", 7: "TEST", 8: "SHUTDOWN",
                     9: "ERROR", 10: "PASSTHROUGH"}
            out.update(response_type="state_report",
                       meif_state_current=cur,
                       meif_state_current_name=names.get(cur, "?%d" % cur),
                       meif_state_requested=req,
                       meif_state_requested_name=names.get(req, "?%d" % req),
                       error=None)
        return out

    def _decode_gnss_nvram_response(self, pending, data):
        """Correlate a firmware bridge reply to the NV-RAM word-7 query.

        The reply to a BRI-layer query is a firmware-originated raw record
        (0xfe/0xfd framed word data, the same shape the vendor's word-7
        receive state machine 0x487b00 / 0x48e4b0 parses).  No MEIF envelope
        is assumed.  A correlated reply is captured raw and the candidate
        subtype byte is surfaced only when it passes the same strict frame
        checks the vendor parser applies; otherwise the result is a raw-only
        observation, never a subtype.
        """
        if not isinstance(data, (bytes, bytearray)) or len(data) < 4:
            return None
        blob = bytes(data)
        out = {
            "token": pending["token"],
            "kind": pending.get("kind") or "nvram",
            "ok": True,
            "correlated": True,
            "firmware_generation": pending.get("firmware_generation"),
            "nvram_rx_len": len(blob),
            "nvram_rx_hex": blob[:512].hex(),
        }
        # The vendor word-7 reply (0x48e4b0) is 0xfe .. 0xfc, with the subtype
        # byte at record offset 3 (after fe 00 fd) for the family-3 Pike path.
        if blob[0] == 0xFE and len(blob) >= 6 and blob[-1] == 0xFC:
            cand = blob[3] & 0x1F
            out["nvram_frame"] = "word7"
            out["nf_subtype_candidate"] = cand
        else:
            out["nvram_frame"] = "raw"
        return out

    def _gnss_transport_ready(self):
        """True when the GNSS serializer + shared owner are both available."""
        return _mcu_owner is not None and _gnss_version is not None

    def _gnss_authorized(self):
        """The acquisition authorization gate must exist (owner-created)."""
        try:
            return os.path.exists(GNSS_AUTH_GATE)
        except OSError:
            return False

    def _read_gnss_request(self):
        """Read + consume one pending GNSS version-query request (bounded)."""
        try:
            with open(GNSS_REQUEST_PATH) as f:
                doc = __import__("json").load(f)
        except (OSError, ValueError):
            return None
        if not isinstance(doc, dict) or not doc.get("token"):
            return None
        # Consume atomically: the request is single-shot.
        try:
            os.unlink(GNSS_REQUEST_PATH)
        except OSError:
            pass
        return doc

    def _publish_gnss_result(self, result):
        """Atomically publish a GNSS version result for the requesting owner."""
        import json as _json
        tmp = GNSS_RESULT_PATH + ".tmp"
        with open(tmp, "w") as f:
            _json.dump(result, f)
        os.replace(tmp, GNSS_RESULT_PATH)

    def _poll_tty_readable(self, timeout_ms=2, force=False):
        """Wait for either a peer frame or a ttyBCM receive packet.

        Polling the tty before sleeping keeps the receive loop from adding an
        avoidable wire-latency delay.  It is non-blocking and bounded.

        ``timeout_ms`` is the idle wait.  The relay loop calls this with a short
        timeout while work is flowing and a longer one when the shared owner is
        idle; without that backoff an idle owner spins at ~500 Hz and pins a
        core (observed live: 100% CPU for >60 min with no peer frames).
        """
        # ``os.poll`` does not exist on Linux; polling lives in the select
        # module.  The old hasattr(os, "poll") guard was always False here, so
        # this returned instantly every iteration and the idle backoff never
        # slept (observed live: relay loop at ~2600 Hz / 100% CPU with zero
        # ppoll syscalls in strace).  Use select.poll directly and guarantee a
        # sleep fallback whenever polling cannot run or returns instantly.
        try:
            poller = __import__("select").poll()
            fds = []
            if self.sensor_fd is not None:
                os.fstat(self.sensor_fd)  # stale/closed fd -> OSError fallback
                poller.register(self.sensor_fd, 1)
                fds.append(self.sensor_fd)
            if self.tty_fd is not None:
                os.fstat(self.tty_fd)
                poller.register(self.tty_fd, 1)
                fds.append(self.tty_fd)
            if not fds:
                time.sleep(timeout_ms / 1000.0)
                return
            t0 = time.monotonic()
            events = poller.poll(timeout_ms)
            # Permanently-readable/hung-up character devices and POLLHUP can
            # make poll return immediately.  Never busy-spin: if it returned
            # before the idle interval and the only events are HUP/ERR (no
            # readable bytes), sleep the remainder.  A real readable event is
            # handled right away (low latency).
            readable = any(ev & 0x0001 for _fd, ev in events)
            if (force or not readable) and timeout_ms > 0:
                remaining = timeout_ms / 1000.0 - (time.monotonic() - t0)
                if remaining > 0:
                    time.sleep(remaining)
        except Exception as exc:
            self._poll_err_count = getattr(self, "_poll_err_count", 0) + 1
            if self.args.verbose and self._poll_err_count <= 5:
                log("tty poll failed (%s); falling back to sleep" % exc)
            time.sleep(timeout_ms / 1000.0)

    def _drain_gnss_ipc(self):
        """Handle one pending shared-owner GNSS version query (RPC-30).

        This is the *qualified* transmission path that replaces the prior
        refusal stub: it only ever emits the byte-exact, vendor-verified
        get_version request (``nuxel_gnss_version.version_meif``), gated on the
        acquisition authorization marker and the shared-owner lease, and it
        performs the full send on the single ttyBCM fd this process owns.
        Fail-closed: any unmet gate leaves the request unserved (the requesting
        owner times out) and an error is published rather than invented bytes.
        """
        if not self._gnss_transport_ready():
            return
        req = self._read_gnss_request()
        if req is None:
            # Deferred requests complete after the TL internal sync resolves;
            # re-inject them oldest-first so arrival order is preserved.
            if self._gnss_deferred_q and not self._gnss_tl_sync_active:
                import json as _json
                deferred = self._gnss_deferred_q.popleft()
                try:
                    with open(GNSS_REQUEST_PATH + ".tmp", "w") as _df:
                        _json.dump(deferred, _df)
                    os.replace(GNSS_REQUEST_PATH + ".tmp", GNSS_REQUEST_PATH)
                except OSError:
                    pass
            return
        token = str(req.get("token") or "")
        firmware_gen = str(req.get("firmware_generation") or "")
        try:
            if not self._gnss_authorized():
                self._publish_gnss_result({
                    "token": token, "ok": False,
                    "error": "acquisition authorization gate absent"})
                return
            # Verify the caller is a legitimate shared-owner GNSS consumer.
            lease = _mcu_owner.gnss_lease()
            if lease.get("gnss_state") not in ("requested", "active", "idle"):
                self._publish_gnss_result({
                    "token": token, "ok": False,
                    "error": "shared-owner lease not granted (%s)"
                             % lease.get("gnss_state")})
                return
            # A firmware reload starts a new TL reliable session at seq 1.
            # The bridge may stay alive across a supervisor reload, so recheck
            # the firmware generation on every request, not just at startup.
            gen_now = _gnss_reliable_generation()
            if firmware_gen and gen_now and firmware_gen != gen_now:
                self._publish_gnss_result({
                    "token": token, "ok": False,
                    "error": "firmware generation changed",
                    "firmware_generation": gen_now})
                return
            firmware_gen = gen_now or firmware_gen
            _prev_gen = ""
            try:
                with open(GNSS_RELIABLE_GEN_PATH) as _gf:
                    _prev_gen = _gf.read().strip()
            except OSError:
                pass
            if gen_now and gen_now != _prev_gen:
                self._gnss_reliable_seq = 1
                setattr(self, "_gnss_reliable_gen", gen_now)
                try:
                    with open(GNSS_RELIABLE_GEN_PATH, "w") as _gf:
                        _gf.write(gen_now)
                except OSError:
                    pass
            if firmware_gen != self._gnss_meif_gen:
                self._gnss_meif_gen = firmware_gen
                self._gnss_meif_seq = _gnss_meif_load(firmware_gen)
                (self._gnss_packet_seq,
                 self._gnss_element_id) = _gnss_packet_state_load(firmware_gen)
            kind = str(req.get("kind") or "version")
            if kind not in ("nvram", "bri", "probe", "init", "raw"):
                kind = "version"
            # Host serial is owned by this one codec.  A caller-supplied
            # sequence is diagnostic input only; the shared owner always uses
            # its persisted next counter for the MEIF messages.
            seq = int(req.get("seq") or 0) & 0xFFFF
            if kind in ("version", "init"):
                seq = self._gnss_meif_seq
            # TL internal sync gate (matched DTK9 lhd): the MCU RpcEngine must
            # be synchronized before any RPC is sent.  On a fresh firmware
            # generation, send the opcode-0 sync request, defer this request,
            # and process it only after the opcode-1 sync response arrives.
            # Skip the gate when no real firmware generation is known (the
            # transport owner is not actually driving a live MCU session).
            if firmware_gen and (
                    self._gnss_tl_sync_generation != firmware_gen
                    or self._gnss_tl_sync_active):
                if (self._gnss_tl_sync_active
                        and self._gnss_tl_sync_generation == firmware_gen):
                    # A sync is already in flight; defer until it completes.
                    self._gnss_deferred_q.append(req)
                    return
                self._gnss_deferred_q.append(req)
                if not self._gnss_tl_send_sync(firmware_gen):
                    try:
                        self._gnss_deferred_q.pop()
                    except IndexError:
                        pass
                    self._publish_gnss_result({
                        "token": token, "ok": False,
                        "error": "TL internal sync send unavailable"})
                return
            tl_seq = self.tx_seq & 0xFF
            reliable_seq = self._gnss_reliable_seq & 0xFF
            if kind == "nvram":
                # Bri_RequestNvRamWord7 (0x4878d8) read-only NV-RAM word-7 query.
                # Each record is the 0x48e330 0xe0-stuffed BRI request; the BRI
                # layer is NOT MEIF 0x8002-wrapped (section 13 of
                # PWN-GNSS-TRANSACTION-SERIALIZER.md).  Records are emitted
                # one per reliable RPC-30 (u16 len + record) with ACK chaining.
                try:
                    recs = [bytes.fromhex(str(r)) for r in (req.get("records_hex") or [])]
                except (ValueError, TypeError):
                    recs = []
                if not recs or any(not r for r in recs):
                    self._publish_gnss_result({
                        "token": token, "ok": False,
                        "error": "nvram records_hex missing/invalid"})
                    return
                nvram_chunks = recs
                init_meif = None
                init_chunks = None
                chunk0 = nvram_chunks[0]
                record = _gnss_tl.build_rpc_packet(
                    RPC_NAVIGATION_REQUEST,
                    struct.pack("<H", len(chunk0)) + chunk0)
                wire = _gnss_tl.build_frame(
                    tl_seq, record, F_RELIABLE, {F_RELIABLE: reliable_seq})
            elif kind == "raw":
                # Verbatim wire emission.  The vendor GlMeSrdAsicinit hands a
                # COMPLETE BBD artifact to its transport: 16 UART autobaud bytes
                # (0x80) followed by one already-framed TL packet
                # (B0 00 <seq|len|flags|payload|crc> B0 01) whose payload is a
                # concatenation of RPC records (RPC-6 masked writes, RPC-55
                # ServiceStart, RPC-2 and the RPC-52 RF-config family).  It
                # carries its own TL sequence (3), its own CRC and its own
                # escaping, so wrapping it in another RPC record or another TL
                # frame double-frames it: the MCU RpcEngine then sees a nested
                # packet with autobaud bytes inside an RPC payload and the MEIF
                # application stops answering (E-opli-9).  This path writes the
                # bytes to /dev/ttyBCM exactly as supplied and consumes no TL,
                # reliable or MEIF sequence of its own.
                try:
                    wire = bytes.fromhex(str(req.get("wire_hex") or ""))
                except ValueError:
                    self._publish_gnss_result({
                        "token": token, "ok": False,
                        "error": "raw wire_hex invalid"})
                    return
                if not wire:
                    self._publish_gnss_result({
                        "token": token, "ok": False,
                        "error": "raw wire_hex missing"})
                    return
                record = None
                init_meif = None
                init_chunks = None
                nvram_chunks = None
            elif kind == "bri":
                # Raw BRI-layer records exactly as the vendor GlMeSrdAsicinit
                # hands them to its transport (0x48e330 0xe0-stuffer ->
                # [this+136].vtable[+40] Send).  gpsd does NOT wrap them in a
                # MEIF envelope; production puts them on a pipe owned by lhd,
                # whose RpcEngine frames them onto the wire.  The RPC id and the
                # u16 length prefix are therefore *unproven* for this channel, so
                # both are request-selectable here to isolate the endpoint:
                #   rpc_id=null -> no RPC record header at all (bare payload)
                #   rpc_id=N    -> one {RpcId,RpcLen,data} record with id N
                #   u16_prefix  -> vendor-style u16 LE length before the record
                try:
                    recs = [bytes.fromhex(str(r)) for r in (req.get("records_hex") or [])]
                except (ValueError, TypeError):
                    recs = []
                if not recs or any(not r for r in recs):
                    self._publish_gnss_result({
                        "token": token, "ok": False,
                        "error": "bri records_hex missing/invalid"})
                    return
                rpc_id = req.get("rpc_id", RPC_NAVIGATION_REQUEST)
                u16_prefix = bool(req.get("u16_prefix", True))
                if rpc_id is not None and not 0 <= int(rpc_id) <= 0x7FFF:
                    self._publish_gnss_result({
                        "token": token, "ok": False,
                        "error": "rpc_id outside 0..32767"})
                    return
                nvram_chunks = recs
                init_meif = None
                init_chunks = None
                chunk0 = recs[0]
                payload = (struct.pack("<H", len(chunk0)) + chunk0) if u16_prefix else chunk0
                if rpc_id is None:
                    record = payload
                else:
                    record = _gnss_tl.build_rpc_packet(int(rpc_id), payload)
                wire = _gnss_tl.build_frame(
                    tl_seq, record, F_RELIABLE, {F_RELIABLE: reliable_seq})
            elif kind == "probe":
                # Bare RPC endpoint-mapping probe: one reliable frame carrying
                # one {RpcId,RpcLen,payload} record with an arbitrary id and an
                # optional payload.  Every non-sensor reply record inside the
                # bounded window is collected (RX loop) and published on expiry;
                # timeout publishes an explicit empty-reply result, never a
                # fabricated response.
                rpc_id = int(req.get("rpc_id", 0))
                expected_rpc_id = req.get("expected_rpc_id")
                if expected_rpc_id is not None:
                    expected_rpc_id = int(expected_rpc_id)
                    if not (0 <= expected_rpc_id <= 0x7FFF):
                        self._publish_gnss_result({
                            "token": token, "ok": False,
                            "error": "expected_rpc_id outside 0..32767"})
                        return
                if not (0 <= rpc_id <= 0x7FFF):
                    self._publish_gnss_result({
                        "token": token, "ok": False,
                        "error": "rpc_id outside 0..32767"})
                    return
                try:
                    payload = bytes.fromhex(str(req.get("payload_hex") or ""))
                except ValueError:
                    self._publish_gnss_result({
                        "token": token, "ok": False,
                        "error": "probe payload_hex invalid"})
                    return
                u16_prefix = bool(req.get("u16_prefix", False))
                # Live XLIX finding (physical reproductions): a u16 length
                # prefix on the bare query RPCs (0 GetVersion, 1 GetState,
                # 58 GetVersionExt) deterministically drives the MCU RpcEngine
                # into the ``rpc_engine.cpp:222`` assertion after the genuine
                # reply, which wedges the application (no further RPC answers,
                # sensor stream stops, MCU TX timeouts) until a firmware
                # reload.  The same ids sent as zero-length records (no
                # prefix) are clean and sustained (30/30 correlated, 0 RPC-24).
                # rpc-30 navigation data keeps its vendor u16 length prefix
                # (the activation chain is clean with it).  Fail closed rather
                # than emit the asserting form.
                if u16_prefix and (not payload or rpc_id in (0, 1, 58)):
                    self._publish_gnss_result({
                        "token": token, "ok": False,
                        "error": ("probe u16 prefix on a query RPC would drive "
                                  "rpc_engine.cpp:222; use u16_prefix=false "
                                  "for zero-length query probes")})
                    return
                wire_payload = ((struct.pack("<H", len(payload)) + payload)
                                if u16_prefix else payload)
                init_meif = None
                init_chunks = None
                nvram_chunks = None
                record = _gnss_tl.build_rpc_packet(rpc_id, wire_payload)
                # Default is the vendor reliable request; a probe may ask
                # for a plain (non-reliable) TL frame to discriminate MCU
                # reliable-transaction bookkeeping from plain framing
                # (`"reliable": false`).
                reliable = bool(req.get("reliable", True))
                if reliable:
                    wire = _gnss_tl.build_frame(
                        tl_seq, record, F_RELIABLE, {F_RELIABLE: reliable_seq})
                else:
                    wire = _gnss_tl.build_frame(tl_seq, record, 0, {})
            elif kind == "init":
                # Receiver-parameter transaction(s) from the recovered vendor
                # walk: ``wire_hex`` is the records_to_wire stream of one
                # GlMeSrdTransaction (one Complete per transaction).  It is
                # wrapped in the 0x8002 envelope exactly as the PacketManager
                # -> EncodeData -> WrapPacketAndSend chain does.
                if _gnss_meif is None:
                    self._publish_gnss_result({
                        "token": token, "ok": False,
                        "error": "nuxel_meif_8002 unavailable"})
                    return
                meif_msg_id = int(req.get("meif_msg_id", 0x8002)) & 0xFFFF
                ctrl_state = req.get("ctrl_state")
                if meif_msg_id == 0x0003 and ctrl_state is not None:
                    # MEIF_CONTROL_MSG (matched GlPe_MeIfImpl::SendControlMsg
                    # 0x47bb6c): raw eight-byte serialization [msg_id][0x0008]
                    # [serial][requested state] + byte-sum checksum, with NO
                    # PacketManager inner packet.  ctrl_state selects the
                    # requested transition (RESET=0 SETUP=1 OFF=2 SLEEP=3
                    # IDLE=4 ON=5 POWER_SAVE=6 TEST=7 SHUTDOWN=8 ERROR=9
                    # PASSTHROUGH=10).
                    frame = _gnss_meif.build_control_frame(seq, int(ctrl_state))
                    boundaries = [frame]
                    wire_payload = frame[4:-2]
                else:
                    try:
                        wire_payload = bytes.fromhex(str(req.get("wire_hex") or ""))
                    except ValueError:
                        wire_payload = b""
                    if not wire_payload:
                        self._publish_gnss_result({
                            "token": token, "ok": False,
                            "error": "init transaction wire_hex missing/invalid"})
                        return
                    # Verify the supplied wire is a complete Add-record stream.
                    # The 1072-byte receiver-parameter group is 12 records, not
                    # an intermediate byte buffer.  The matched lhd navigation
                    # Data path carries a 0x8002 frame in <=1000-byte RPC-30
                    # pieces (lhd 0x36068; 0x3e514 rejects one RPC record >=0x400
                    # including its u16 length and record header).  Keep that
                    # exact wire contract: 1000 + 94 for the 1094-byte MEIF.
                    boundaries = _gnss_wire_record_boundaries(wire_payload)
                    if not boundaries:
                        self._publish_gnss_result({
                            "token": token, "ok": False,
                            "error": "init wire_hex is not a complete record stream"})
                        return
                # One Complete() transaction is one 0x8002 frame.  The outer
                # MEIF parser is incremental and accepts its chunks across
                # consecutive RPC-30 records.  The 0x8002 declared length and
                # checksum remain on the full frame; never truncate them.
                # The matched receiver-parameter service uses
                # GlMeSrdPacketManager::SendReliableElement (0x4979f4):
                # [packet_seq=u8][element_type=0x01][element_id=u8][wire].
                # The vendor executable harness confirms the 0x01/0x00 prefix
                # before the 1072-byte record stream and CRC 0x6e.
                    pseq = int(self._gnss_packet_seq) & 0xFF
                    eid = int(self._gnss_element_id) & 0xFF
                    frame = _gnss_meif.build_full_meif_8002(
                        pseq, seq, wire_payload,
                        element_type=0x01, element_id=eid,
                        msg_id=meif_msg_id)
                if len(frame) > 0x8000:
                    self._publish_gnss_result({
                        "token": token, "ok": False,
                        "error": "init transformation wire exceeds MEIF limit"})
                    return
                init_chunks = [frame[i:i + GNSS_RPC30_CHUNK]
                               for i in range(0, len(frame), GNSS_RPC30_CHUNK)]
                chunk_meta = [{"index": i, "records": len(boundaries),
                               "wire_len": len(wire_payload),
                               "meif_len": len(c),
                               "chunk_len": len(c)}
                              for i, c in enumerate(init_chunks) if i == 0]
                init_meif = frame
                chunk0 = init_chunks[0]
                record = _gnss_tl.build_rpc_packet(
                    RPC_NAVIGATION_REQUEST,
                    struct.pack("<H", len(chunk0)) + chunk0)
                wire = _gnss_tl.build_frame(
                    tl_seq, record, F_RELIABLE, {F_RELIABLE: reliable_seq})
            else:
                # Use the byte-exact, vendor-verified reliable request serializer.
                # The TL sequence number is the bridge's own (continuous with the
                # sensor RPC-32 stream on the same tty); the reliable sub-sequence
                # and MEIF sequence are fresh per GNSS query.
                #   version_meif(packet_sequence, meif_sequence) uses the low byte
                #   of meif_sequence as the packet sequence; pass seq/seq.
                kind = "version"
                init_meif = None
                init_chunks = None
                pseq = int(self._gnss_packet_seq) & 0xFF
                wire = _gnss_version.version_request(
                    pseq, seq, tl_seq, reliable_seq)
            old_pending = self._gnss_pending
            if old_pending is not None:
                # A new request supersedes any unresolved in-flight query.
                # Publish its bounded result now (collected replies or an
                # explicit timeout) instead of silently dropping it when the
                # single-pending slot is overwritten by the next request.
                old_pending["deadline"] = 0.0
                self._expire_gnss_pending()
            self._write_all_tty(wire)
            if kind in ("version", "init"):
                # One MEIF 0x8002 envelope (one Complete transaction) consumes
                # exactly one host serial, even when lhd splits its bytes into
                # several <=1000-byte RPC-30 pieces.
                self._gnss_meif_seq = (seq & 0xFF00) | ((seq + 1) & 0xFF)
                _gnss_meif_store(firmware_gen, self._gnss_meif_seq)
                # PacketManager sequence is independent of the MEIF codec
                # serial.  A normal transaction consumes one PacketManager
                # packet; SendReliableElement also consumes one element id.
                self._gnss_packet_seq = (int(self._gnss_packet_seq) + 1) & 0xFF
                if kind == "init":
                    self._gnss_element_id = (
                        int(self._gnss_element_id) + 1) & 0xFF
                _gnss_packet_state_store(
                    firmware_gen, self._gnss_packet_seq,
                    self._gnss_element_id)
            if kind != "raw":
                # A verbatim frame owns its own TL sequence; the bridge counter
                # must not advance for it.
                self.tx_seq = (self.tx_seq + 1) & 0xFF
            if kind == "raw":
                pass
            elif kind != "probe" or bool(req.get("reliable", True)):
                # Vendor TL semantics: every reliable transmission consumes one
                # reliable sequence, so the next reliable frame carries sent+1.
                # Without this advance a stuck base makes every subsequent
                # reliable frame a duplicate of the first (MCU drops them
                # unprocessed).  A later MCU reliable ACK/NACK still overrides
                # via _gnss_handle_transport_ack.
                nxt = (reliable_seq + 1) & 0xFF
                if nxt != self._gnss_reliable_seq:
                    self._gnss_reliable_seq = nxt
                    _gnss_reliable_store(nxt)
                    self.stats["gnss_reliable_seq"] = nxt
            # Arm the correlated-receive state for this request (bounded).
            # ``reliable_seq`` is the TL reliable sequence this request carries;
            # the MCU's reliable ACK/NACK details are correlated against it.
            self._gnss_pending = {
                "token": token,
                "kind": kind,
                "seq": seq,
                "tl_seq": tl_seq,
                "reliable_seq": reliable_seq,
                "reliable": (bool(req.get("reliable", True))
                             if kind == "probe" else True),
                "retried": False,
                "wire_len": len(wire),
                "wire_hex": wire.hex(),
                "probe_record": record if kind == "probe" else None,
                "raw_wire": wire if kind == "raw" else None,
                "expected_rpc_id": (expected_rpc_id if kind == "probe" else None),
                "init_meif": init_meif,
                "init_chunks": init_chunks,
                "init_chunk_meta": chunk_meta if kind == "init" else None,
                "wire_records": (boundaries if kind == "init" else None),
                "nvram_chunks": (nvram_chunks
                                 if kind in ("nvram", "bri") else None),
                "bri_rpc_id": (rpc_id if kind in ("bri", "probe") else None),
                "bri_u16_prefix": bool(u16_prefix) if kind == "bri" else True,
                "chunk_index": 0,
                "meif_seq_on_wire": (seq & 0xFF00) | ((seq + 1) & 0xFF),
                "is_control": bool(kind == "init" and
                                   int(req.get("meif_msg_id", 0x8002)) == 0x0003
                                   and req.get("ctrl_state") is not None),
                "firmware_generation": firmware_gen,
                "started": time.monotonic(),
                "deadline": time.monotonic() + (
                    float(req.get("wait") or 10.0) if kind == "probe"
                    else min(60.0, max(1.0, float(req.get("wait") or 10.0)))),
            }
            self.stats["gnss_requests"] = self.stats.get("gnss_requests", 0) + 1
            self.stats["gnss_last_reliable_seq"] = reliable_seq
            self.stats["gnss_last_kind"] = kind
            self._gnss_event(ev="tx", kind=kind, token=token,
                             firmware_generation=firmware_gen,
                             seq=seq, rel=reliable_seq, tl=tl_seq,
                             wire_len=len(wire), wire_hex=wire.hex())
            if self.args.verbose:
                log("gnss %s request sent (token=%s seq=%d tl=%d rel=%d wire=%d)"
                    % (kind, token, seq, tl_seq, reliable_seq, len(wire)))
        except Exception as exc:
            self._publish_gnss_result({
                "token": token, "ok": False, "error": str(exc)})
            log("gnss request failed: %s" % exc)

    def _decode_gnss_version_response(self, pending, data):
        """Decode the version record or report the receiver's explicit refusal."""
        reply = _parse_gnss_meif_reply(data)
        if reply is None:
            return None
        out = self._gnss_meif_result(pending, data, reply)
        self._gnss_sync_meif_serial(reply)
        if reply["msg_id"] in (1, 2):
            return out
        if reply["msg_id"] != 0x8002:
            out["error"] = "MEIF reply 0x%04x contains no version" % reply["msg_id"]
            return out
        fields = _decode_version_fields_from_packet(reply["packet"])
        if fields is None:
            out["error"] = "MEIF data response contains no valid version record"
            return out
        flags, iface_ver, ver_byte, image_ver = fields
        out.update({
            "ok": True, "application_accepted": True,
            "response_type": "version",
            "flags": flags,
            "interface_version": iface_ver,
            "version_byte": ver_byte,
            "image_version": image_ver,
        })
        return out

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
        """Queue/transmit one verified version get_version request.

        ``payload`` MUST be the byte-exact ``version_meif`` output (a 0x8002
        envelope wrapped in a5 93 / a5 68 framing).  It is wrapped as an RPC-30
        navigation request and sent on the single owned ttyBCM fd.  Anything
        else is refused (fail closed).
        """
        if _gnss_version is None:
            raise RuntimeError("GNSS serializer unavailable to the sensor relay")
        if not isinstance(payload, (bytes, bytearray)) or not payload:
            raise ValueError("verified MEIF payload required")
        if not payload.startswith(b"\xa5\x93") or not payload.endswith(b"\xa5\x68"):
            raise ValueError("payload is not a verified MEIF frame")
        body = struct.pack("<H", len(payload)) + bytes(payload)
        record = rpc_record(RPC_NAVIGATION_REQUEST, body)
        wire = tl_packet(self.tx_seq, 0, record)
        self._write_all_tty(wire)
        self.tx_seq = (self.tx_seq + 1) & 0xFF
        self.stats["gnss_send"] = self.stats.get("gnss_send", 0) + 1
        return len(wire)

    def should_send_timestamp(self):
        """True when the periodic AP clock frame may be emitted now.

        Transport-ownership rule (Op XL-B, single ttyBCM TL owner): the
        synthetic MSG2SSP_INST_CURRENT_TIMESTAMP frame is a bridge-owned TL
        frame on the shared AP<->MCU sequence domain.  It must never be
        interleaved with the kernel SSP state machine's own SSP frames
        (relayed RPC-32 SensorRequests / kernel AP2HUB registers, whose
        completions the kernel is waiting for via RPC-33) or with an
        in-flight shared-owner GNSS (RPC-30) request.  Sending the clock
        only when the kernel stream has been quiet for a short grace period
        keeps the wire ordering: drain kernel frames -> clock -> next tick.

        The MCU still receives the AP clock (ACC/Gyro bypass samples need a
        non-zero AP timestamp), it just never lands inside a kernel
        transaction or a pending GNSS request.
        """
        if getattr(self, "_gnss_pending", None) is not None:
            return False
        quiet_s = float(getattr(self, "timestamp_min_quiet", 1.0))
        return (time.monotonic() - getattr(self, "_last_peer_frame_t", 0.0)) \
            >= quiet_s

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

    def _flush_status(self, force=False):
        """Bounded, token-free observability for the shared-owner RX path."""
        now = time.monotonic()
        if (not force and
                now - getattr(self, "_last_status_flush", 0.0) < 1.0):
            return
        self._last_status_flush = now
        try:
            import json as _json
            doc = {
                "updated": time.time(),
                "tx_seq": self.tx_seq,
                "stats": dict(self.stats),
                "tl_packets": self._gnss_tl_packets,
                "tl_bad": self._gnss_tl_bad,
                "gnss_rpcs": self._gnss_gnss_rpcs,
                "other_packets": self._gnss_other_packets,
                "last_rx_rpc": self._gnss_last_rx_rpc,
                "pending": bool(self._gnss_pending),
                "recent_packets": list(self.bounded_rx_packets)[-32:],
                "gnss_events": list(self.gnss_events)[-32:],
            }
            tmp = self._status_path + ".tmp"
            with open(tmp, "w") as fh:
                _json.dump(doc, fh)
            os.replace(tmp, self._status_path)
        except OSError:
            pass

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
        try:
            self.timestamp_min_quiet = float(os.environ.get(
                "NUXEL_SSP_TIMESTAMP_MIN_QUIET_S", "1.0"))
        except ValueError:
            self.timestamp_min_quiet = 1.0
        # Idle backoff for the shared owner (bounded, overridable for tests).
        try:
            self.idle_poll_ms = int(float(os.environ.get(
                "NUXEL_SSP_IDLE_POLL_MS", "50")))
        except ValueError:
            self.idle_poll_ms = 50
        if self.idle_poll_ms < 2:
            self.idle_poll_ms = 2
        while not self.stopping:
            before = (self.tx_seq, self.stats.get("peer_frames", 0),
                      self._gnss_tl_packets, len(self.rx_buf))
            if (self.args.time_sync_trigger and not time_sync_done
                    and os.path.exists(self.args.time_sync_trigger)):
                try:
                    self.send_time_sync()
                    time_sync_done = True
                except OSError as exc:
                    log("time sync write failed: %s" % exc)
            self._drain_gnss_ipc()
            self._expire_gnss_pending()
            self._expire_gnss_sync()
            self._flush_status()
            try:
                self._drain_gnss_tty_rx()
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

            # Periodic AP clock.  Emitted only after the relay above drained
            # every queued kernel SSP frame and only while the shared owner
            # has no GNSS request pending (see should_send_timestamp), so the
            # synthetic frame never interleaves with the kernel SSP frames
            # whose completions it waits for.
            if self.args.timestamp_interval > 0:
                now = time.monotonic()
                if (now - last_ts >= self.args.timestamp_interval
                        and self.should_send_timestamp()):
                    last_ts = now
                    try:
                        self.send_current_timestamp()
                    except OSError as exc:
                        log("timestamp write failed: %s" % exc)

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
            # Adaptive wait: poll tightly while the owner is doing work, and
            # back off when it is idle so an idle shared MCU does not burn a
            # core.  ``before``/``after`` compare every counter this loop can
            # advance; any change means real work happened this iteration.
            after = (self.tx_seq, self.stats.get("peer_frames", 0),
                     self._gnss_tl_packets, len(self.rx_buf))
            if after != before:
                self._poll_tty_readable(2)
            else:
                wait_start = time.monotonic()
                self._poll_tty_readable(self.idle_poll_ms)
                # Hard floor: even if poll returns instantly (hung-up fds or a
                # swallowed exception), an idle shared owner must not spin.
                remaining_ms = self.idle_poll_ms - \
                    (time.monotonic() - wait_start) * 1000.0
                if remaining_ms > 0:
                    time.sleep(remaining_ms / 1000.0)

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
