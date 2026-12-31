"""Kernel NCI client for the S10+ S3NRN82 controller.

The production path is the Linux NFC generic-netlink device from s3fwrn5_i2c.  Userspace never touches
I2C directly: the kernel NCI core owns CORE_RESET/CORE_INIT and RF discovery,
and this module speaks the standard Linux NFC netlink + AF_NFC raw-socket ABI
(linux/nfc.h).  It has no third-party dependency: CPython's socket/select
modules and the kernel UAPI constants are sufficient.

Discovery uses a GET_TARGET dump; a poll ACK never implies a target.
The downstream event and AF_NFC activation path still require device proof.
"""

from __future__ import annotations

import os
import errno
import select
import socket
import struct
import time

from . import abi

NETLINK_GENERIC = 16
GENL_ID_CTRL = 0x10
GENL_CMD_GETFAMILY = 3
GENL_ATTR_FAMILY_ID = 1
GENL_ATTR_FAMILY_NAME = 2

NLM_F_REQUEST = 0x01
NLM_F_ACK = 0x04
NLM_F_DUMP = 0x300
NLMSG_ERROR = 2
NLMSG_DONE = 3
NLM_F_DUMP_INTR = 0x10

NFC_GENL_NAME = "nfc"
NFC_GENL_VERSION = 1

# enum nfc_commands in the 4.14 UAPI (NFC_CMD_UNSPEC is zero).
NFC_CMD_GET_DEVICE = 1
NFC_CMD_DEV_UP = 2
NFC_CMD_DEV_DOWN = 3
NFC_CMD_DEP_LINK_UP = 4
NFC_CMD_DEP_LINK_DOWN = 5
NFC_CMD_START_POLL = 6
NFC_CMD_STOP_POLL = 7
NFC_CMD_GET_TARGET = 8

# enum nfc_attrs in the 4.14 UAPI (verified against include/uapi/linux/nfc.h).
NFC_ATTR_DEVICE_INDEX = 1
NFC_ATTR_DEVICE_NAME = 2
NFC_ATTR_PROTOCOLS = 3
NFC_ATTR_TARGET_INDEX = 4
NFC_ATTR_TARGET_SENS_RES = 5
NFC_ATTR_TARGET_SEL_RES = 6
NFC_ATTR_TARGET_NFCID1 = 7
NFC_ATTR_TARGET_SENSB_RES = 8
NFC_ATTR_TARGET_SENSF_RES = 9
NFC_ATTR_IM_PROTOCOLS = 13
NFC_ATTR_TM_PROTOCOLS = 14

NFC_PROTO_JEWEL = 1
NFC_PROTO_MIFARE = 2
NFC_PROTO_FELICA = 3
NFC_PROTO_ISO14443 = 4
NFC_PROTO_NFC_DEP = 5
NFC_PROTO_ISO14443_B = 6

NFC_PROTO_JEWEL_MASK = 1 << NFC_PROTO_JEWEL
NFC_PROTO_MIFARE_MASK = 1 << NFC_PROTO_MIFARE
NFC_PROTO_FELICA_MASK = 1 << NFC_PROTO_FELICA
NFC_PROTO_ISO14443_MASK = 1 << NFC_PROTO_ISO14443
NFC_PROTO_NFC_DEP_MASK = 1 << NFC_PROTO_NFC_DEP
NFC_PROTO_ISO14443_B_MASK = 1 << NFC_PROTO_ISO14443_B

# Read-only discovery; target mode is always zero.  This daemon is never a
# card, never a payment device and never enables a secure element.
POLL_PROTOCOLS = (NFC_PROTO_JEWEL_MASK | NFC_PROTO_MIFARE_MASK |
                  NFC_PROTO_FELICA_MASK | NFC_PROTO_ISO14443_MASK |
                  NFC_PROTO_NFC_DEP_MASK | NFC_PROTO_ISO14443_B_MASK)

AF_NFC = 39
# The kernel NCI raw endpoint is not exposed by CPython's socket module on
# every Python build.  The optional native helper accepts the exact pinned
# Linux NFC UAPI without importing Android or third-party runtime code.
NATIVE_AID_HELPER = os.environ.get(
    "NUXEL_NFC_AID_HELPER", "/usr/libexec/nuxel/nuxel-nfc-aid")
# Kernel rawsock_create() rejects anything but SOCK_RAW/SEQPACKET for PF_NFC.
# The data protocol selector is NFC_SOCKPROTO_RAW = 0 in linux/nfc.h.
NFC_SOCKTYPE = socket.SOCK_SEQPACKET
NFC_SOCKPROTO_RAW = 0
NFC_HEADER_SIZE = 1
# struct sockaddr_nfc: sa_family_t + 2 bytes padding, then three __u32.
SOCKADDR_NFC = "=H2xIII"
SOCKADDR_NFC_LEN = struct.calcsize(SOCKADDR_NFC)

# NFC protocol ID -> the raw protocol that must be selected in sockaddr_nfc.
# The mask returned by GET_TARGET is a bitfield; AF_NFC connect() takes the
# single protocol value (2 = MIFARE for Type 2/Ultralight).
_SINGLE_PROTOCOLS = (NFC_PROTO_MIFARE, NFC_PROTO_ISO14443, NFC_PROTO_JEWEL,
                     NFC_PROTO_FELICA, NFC_PROTO_NFC_DEP, NFC_PROTO_ISO14443_B)


def protocol_from_mask(mask):
    """Pick the raw protocol for a GET_TARGET protocols bitfield."""
    mask = int(mask or 0)
    if mask & NFC_PROTO_MIFARE_MASK:
        return NFC_PROTO_MIFARE
    for proto in _SINGLE_PROTOCOLS:
        if mask & (1 << proto):
            return proto
    raise KernelNciError("unsupported NFC protocol mask 0x%x" % mask,
                         "NFC_BAD_PROTOCOL")


class KernelNciError(RuntimeError):
    def __init__(self, message, code="NCI_ERROR"):
        super().__init__(message)
        self.code = code


def _align4(n):
    return (n + 3) & ~3


def _attr(kind, payload):
    n = len(payload)
    pad = _align4(4 + n) - (4 + n)
    return struct.pack("=HH", 4 + n, kind) + payload + b"\x00" * pad


def _u32(value):
    return struct.pack("=I", int(value))


def _parse_attrs(blob):
    out = []
    pos = 0
    while pos + 4 <= len(blob):
        alen, atype = struct.unpack_from("=HH", blob, pos)
        if alen < 4 or pos + alen > len(blob):
            raise KernelNciError("malformed netlink attribute", "ENETLINK")
        out.append((atype, blob[pos + 4:pos + alen]))
        pos += _align4(alen)
    if pos < len(blob):
        raise KernelNciError("trailing netlink attribute bytes", "ENETLINK")
    return out


def _parse_genl(data):
    if len(data) < 16:
        raise KernelNciError("short netlink message", "ENETLINK")
    mlen, mtype, flags, seq, pid = struct.unpack_from("=IHHII", data, 0)
    if mlen < 16 or mlen > len(data):
        raise KernelNciError("invalid netlink message length", "ENETLINK")
    body = data[16:mlen]
    if len(body) < 4:
        raise KernelNciError("short generic-netlink header", "ENETLINK")
    cmd, version, _res = struct.unpack_from("=BBH", body, 0)
    return {"type": mtype, "flags": flags, "seq": seq, "pid": pid,
            "cmd": cmd, "version": version, "attrs": _parse_attrs(body[4:])}


def _send(sock, msg_type, cmd, version, attrs=b"", flags=NLM_F_REQUEST, seq=1):
    body = struct.pack("=BBH", cmd, version, 0) + attrs
    sock.send(struct.pack("=IHHII", 16 + len(body), msg_type, flags, seq, 0) +
              body)


def _recv(sock, timeout_s, seq=1, *, ack=False, dump=False):
    """Read one transaction, including ACK-only replies and multipart dumps."""
    msgs = []
    end = time.monotonic() + max(0.0, float(timeout_s))
    while True:
        left = end - time.monotonic()
        if left <= 0 or not select.select([sock], [], [], max(0.0, left))[0]:
            raise KernelNciError("netlink transaction timed out", "NFC_NETLINK_TIMEOUT")
        data, sender = sock.recvfrom(65536)
        if sender[0] != 0:
            continue
        off = 0
        complete = False
        while off + 16 <= len(data):
            mlen, mtype, flags, mseq, pid = struct.unpack_from("=IHHII", data, off)
            if mlen < 16 or off + mlen > len(data):
                raise KernelNciError("malformed netlink reply", "ENETLINK")
            body = data[off + 16:off + mlen]
            frame = data[off:off + mlen]
            off += _align4(mlen)
            if mseq != seq:
                continue
            if flags & NLM_F_DUMP_INTR:
                raise KernelNciError("interrupted netlink dump", "ENETLINK")
            if mtype in (NLMSG_ERROR, NLMSG_DONE):
                if len(body) < 4 and (body or mtype == NLMSG_ERROR):
                    raise KernelNciError("short netlink ACK", "ENETLINK")
                err = struct.unpack_from("=i", body)[0] if len(body) >= 4 else 0
                if err:
                    number = abs(err)
                    raise KernelNciError("netlink errno %d: %s" % (number, os.strerror(number)),
                                         errno.errorcode.get(number, "ENETLINK"))
                if mtype == NLMSG_ERROR:
                    if ack and not dump:
                        msgs.append({"attrs": [], "ack": True})
                        complete = True
                elif dump:
                    complete = True
                continue
            msgs.append(_parse_genl(frame))
            if not ack and not dump:
                complete = True
        if off < len(data):
            raise KernelNciError("trailing netlink reply bytes", "ENETLINK")
        if complete:
            return msgs


def _bind(sock):
    """Bind once so ACKs are delivered to this socket's portid.

    An unbound netlink socket is implicitly bound on send(), but the kernel
    also subscribes it to the first multicast group of the family (nfc's group
    0 is "targets found").  Binding with groups=0 keeps discovery events out of
    the synchronous ACK/dump reads.
    """
    sock.bind((0, 0))


def _family_id(sock, timeout_s=2.0):
    _bind(sock)
    _send(sock, GENL_ID_CTRL, GENL_CMD_GETFAMILY, 1,
          _attr(GENL_ATTR_FAMILY_NAME, NFC_GENL_NAME.encode() + b"\x00"))
    for msg in _recv(sock, timeout_s):
        for kind, val in msg["attrs"]:
            if kind == GENL_ATTR_FAMILY_ID and len(val) >= 2:
                return struct.unpack("=H", val[:2])[0]
    raise KernelNciError("NFC generic-netlink family is unavailable",
                         "NFC_GENL_UNAVAILABLE")


class KernelNci:
    """Kernel NCI device state with explicit, verifiable netlink operations."""

    def __init__(self, device=abi.KERNEL_NCI_DEVICE, clock=time.monotonic):
        self.device = device
        self.clock = clock
        self._sequence = 10
        self.fd = -1
        self._sock = None
        self._family = None
        self._device_up = False
        self.dev_idx = None
        self.dev_name = None
        self.protocols = 0
        self.polling = False
        self.target_idx = None
        self.target_protocol = None
        self.target_uid = None
        self.activation_params = b""

    @staticmethod
    def present(device=abi.KERNEL_NCI_DEVICE):
        """Is a kernel NCI device registered?

        NUXEL: net/nfc exposes nfcN through /sys/class/nfc, but this kernel's
        NFC class registers no character device, so "nfc0" (the name the ABI
        here historically used) does not exist.  The device is present iff
        /sys/class/nfc/nfcN exists; the generic-netlink nfc family is the
        userspace entry point.  Keep accepting a real device path too.
        """
        if device and os.path.exists(device):
            return True
        return KernelNci.sysfs_device() is not None

    @staticmethod
    def sysfs_device():
        try:
            names = sorted(n for n in os.listdir(abi.NFC_SYSFS_CLASS)
                           if n.startswith("nfc"))
        except OSError:
            return None
        for name in names:
            if os.path.isdir(os.path.join(abi.NFC_SYSFS_CLASS, name)):
                return name
        return None

    def _ensure_fd(self):
        """Bind the generic-netlink "nfc" family.

        There is no character device to open: nfc0 is a netlink device.  The
        socket is created here once (AF_NETLINK/NETLINK_GENERIC) and the
        device index is discovered by refresh(); callers that only need
        presence must use present().
        """
        if self._sock is not None:
            return
        sock = socket.socket(socket.AF_NETLINK, socket.SOCK_RAW, NETLINK_GENERIC)
        try:
            self._family = _family_id(sock)
        except Exception:
            sock.close()
            raise
        self._sock = sock
        self.fd = sock.fileno()

    def open(self):
        try:
            self.refresh()
        except Exception:
            self.close()
            raise
        return self

    def close(self):
        try:
            if self.polling or self._device_up:
                self.stop_poll()
        finally:
            sock, self._sock = self._sock, None
            self._family = None
            self.fd = -1
            self.polling = False
            self._device_up = False
            self.target_idx = None
            self.target_protocol = None
            self.target_uid = None
            self.dev_idx = None
            self.dev_name = None
            self.protocols = 0
            self.activation_params = b""
            if sock is not None:
                sock.close()

    # -- device discovery --------------------------------------------------
    def _next_sequence(self):
        # Never accept a late multipart dump from a prior scan as this one.
        self._sequence = (self._sequence + 1) & 0xffffffff or 2
        return self._sequence

    def refresh(self):
        self._ensure_fd()
        self.dev_idx = None
        self.dev_name = None
        self.protocols = 0
        seq = self._next_sequence()
        _send(self._sock, self._family, NFC_CMD_GET_DEVICE, NFC_GENL_VERSION,
              flags=NLM_F_REQUEST | NLM_F_DUMP, seq=seq)
        devices = []
        for msg in _recv(self._sock, 2.0, seq=seq, dump=True):
            device = {}
            for kind, val in msg["attrs"]:
                if kind == NFC_ATTR_DEVICE_INDEX and len(val) >= 4:
                    device["index"] = struct.unpack("=I", val[:4])[0]
                elif kind == NFC_ATTR_DEVICE_NAME:
                    device["name"] = val.rstrip(b"\x00").decode("ascii", "replace")
                elif kind == NFC_ATTR_PROTOCOLS and len(val) >= 4:
                    device["protocols"] = struct.unpack("=I", val[:4])[0]
            if "index" in device:
                devices.append(device)
        sysdev = self.sysfs_device()
        matches = [item for item in devices if item.get("name") == sysdev]
        if not matches and len(devices) == 1:
            matches = devices
        if len(matches) != 1:
            raise KernelNciError("no unambiguous kernel NFC device", "NFC_DEVICE_MISSING")
        device = matches[0]
        self.dev_idx = device["index"]
        self.dev_name = device.get("name") or sysdev
        self.protocols = device.get("protocols", 0)
        return {"device_index": self.dev_idx, "device_name": self.dev_name,
                "protocols": self.protocols}

    def _command(self, cmd, seq, extra=b"", flags=NLM_F_REQUEST | NLM_F_ACK,
                 timeout_s=2.0):
        self._ensure_fd()
        seq = self._next_sequence()
        _send(self._sock, self._family, cmd, NFC_GENL_VERSION,
              _attr(NFC_ATTR_DEVICE_INDEX, _u32(self.dev_idx)) + extra,
              flags, seq=seq)
        return _recv(self._sock, timeout_s, seq=seq,
                     ack=bool(flags & NLM_F_ACK), dump=bool(flags & NLM_F_DUMP))

    def _device_command(self, cmd, seq):
        return self._command(cmd, seq)

    def start_poll(self, timeout_s=10.0):
        if self.dev_idx is None:
            self.refresh()
        if self.polling:
            return {"device_index": self.dev_idx, "device_name": self.dev_name,
                    "protocols": self.protocols & POLL_PROTOCOLS, "polling": True}
        self.target_idx = self.target_protocol = self.target_uid = None
        self.activation_params = b""
        if not self._device_up:
            try:
                self._device_command(NFC_CMD_DEV_UP, 2)
            except KernelNciError as exc:
                # The kernel keeps dev->dev_up across a netlink client's
                # death (the socket-release notifier only stops the poll).
                # A restarted daemon must reuse the still-up device instead
                # of failing enable with EALREADY.
                if exc.code != "EALREADY":
                    exc.stage = "DEV_UP"
                    raise
            self._device_up = True
        mask = self.protocols & POLL_PROTOCOLS
        try:
            if not mask:
                raise KernelNciError("no supported initiator protocols", "NFC_BAD_PROTOCOL")
            self._command(NFC_CMD_START_POLL, 3,
                          _attr(NFC_ATTR_IM_PROTOCOLS, _u32(mask)) +
                          _attr(NFC_ATTR_TM_PROTOCOLS, _u32(0)),
                          timeout_s=min(2.0, max(0.1, float(timeout_s))))
        except Exception as exc:
            if isinstance(exc, KernelNciError):
                exc.stage = "START_POLL"
            try:
                self.close()
            except Exception:
                # Preserve the original failing command for diagnosis.
                pass
            raise
        self.polling = True
        return {"device_index": self.dev_idx, "device_name": self.dev_name,
                "protocols": mask, "polling": True}

    def targets(self, timeout_s=2.0):
        """Dump kernel targets found by the current poll (NFC_CMD_GET_TARGET).

        The 4.14 kernel implements this command as a dumpit, so it returns
        one message per target even though there is no event-only API.
        """
        if self.dev_idx is None:
            raise KernelNciError("NFC device is not initialised",
                                 "NFC_DEVICE_MISSING")
        found = []
        msgs = []
        # NFC_CMD_GET_TARGET is 8 in the pinned 4.14.253 UAPI and is a dump.
        try:
            msgs = self._command(NFC_CMD_GET_TARGET, 4,
                                 flags=NLM_F_REQUEST | NLM_F_DUMP,
                                 timeout_s=timeout_s)
        except OSError as exc:
            raise KernelNciError("GET_TARGET dump failed: %s" % exc,
                                 "NFC_TARGET_DUMP_FAILED") from exc
        # An empty *completed* dump is an honest no-target result.
        for msg in msgs:
            target = {}
            for kind, val in msg["attrs"]:
                if kind == NFC_ATTR_TARGET_INDEX and len(val) >= 4:
                    target["target_index"] = struct.unpack("=I", val[:4])[0]
                elif kind == NFC_ATTR_PROTOCOLS and len(val) >= 4:
                    target["protocols"] = struct.unpack("=I", val[:4])[0]
                elif kind == NFC_ATTR_TARGET_NFCID1:
                    target["uid"] = val.hex(":").upper()
                elif kind == NFC_ATTR_TARGET_SENS_RES and len(val) >= 2:
                    target["sens_res"] = struct.unpack("=H", val[:2])[0]
                elif kind == NFC_ATTR_TARGET_SEL_RES:
                    target["sel_res"] = (val + b"\x00")[0]
            if "target_index" in target:
                found.append(target)
        if found:
            # The kernel ends the poll when targets are found
            # (nfc_targets_found sets dev->polling = false and leaves the
            # target list for the GET_TARGET dump).  Clear our own flag so
            # the next scan really re-arms START_POLL instead of treating
            # the stale target as freshly discovered.
            self.polling = False
        return found

    def stop_poll(self):
        if self._sock is None or self.dev_idx is None:
            return
        try:
            if self.polling:
                self._command(NFC_CMD_STOP_POLL, 5, timeout_s=1.0)
        finally:
            self.polling = False
            if self._device_up:
                try:
                    self._command(NFC_CMD_DEV_DOWN, 6, timeout_s=2.0)
                finally:
                    self._device_up = False

    # -- target I/O --------------------------------------------------------
    def set_target(self, target_idx, protocol=NFC_PROTO_ISO14443, uid=None):
        if not isinstance(target_idx, int) or target_idx < 0:
            raise KernelNciError("target index must be a non-negative integer",
                                 "NFC_BAD_TARGET")
        if protocol not in _SINGLE_PROTOCOLS:
            raise KernelNciError("unsupported NFC protocol %r" % (protocol,),
                                 "NFC_BAD_PROTOCOL")
        self.target_idx = target_idx
        self.target_protocol = protocol
        self.target_uid = uid

    def transceive(self, data, timeout_s=1.5):
        """Activate the selected target and exchange one APDU/frame.

        The kernel's AF_NFC endpoint is a connected SOCK_SEQPACKET socket with
        the Linux 4.14 ``struct sockaddr_nfc`` ABI.  CPython does not expose
        that address family on many builds, so the bounded native helper does
        exactly this one socket operation.  It returns one framed response on
        stdout: the kernel's rawsock header (one byte) followed by the payload.
        A helper failure is mapped to a structured error and never interpreted
        as a tag/NDEF success.
        """
        if self.target_idx is None:
            raise KernelNciError("no activated target", "NFC_NOT_ACTIVATED")
        if not data or len(data) > 1024:
            raise KernelNciError("invalid transceive length", "INVALID_LENGTH")
        import subprocess
        helper = os.environ.get("NUXEL_NFC_AID_HELPER", NATIVE_AID_HELPER)
        try:
            proc = subprocess.run(
                [helper, str(int(self.dev_idx)), str(int(self.target_idx)),
                 str(int(self.target_protocol)),
                 "%.3f" % max(0.05, float(timeout_s)), bytes(data).hex()],
                input=b"", stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                timeout=max(0.1, float(timeout_s)) + 1.0, check=False)
        except FileNotFoundError as exc:
            raise KernelNciError("native AF_NFC helper %s is unavailable" % helper,
                                 "NFC_HELPER_MISSING") from exc
        except subprocess.TimeoutExpired as exc:
            raise KernelNciError("native AF_NFC helper timed out",
                                 "NFC_TIMEOUT") from exc
        if proc.returncode != 0:
            detail = proc.stderr.decode("utf-8", "replace").strip()
            raise KernelNciError("native AF_NFC exchange failed: %s%s" %
                                 (detail or "exit %d" % proc.returncode,
                                  "" if not proc.stdout else
                                  " (partial response discarded)"),
                                 "NFC_TRANSCEIVE_FAILED")
        out = proc.stdout
        if out is None or len(out) < NFC_HEADER_SIZE:
            raise KernelNciError("empty NFC response", "NFC_SHORT_READ")
        return out[NFC_HEADER_SIZE:]


    def transceive_apdus(self, frames, timeout_s=3.0):
        """Exchange 2–8 ISO-DEP APDUs within one AF_NFC activation."""
        import math
        import subprocess
        if self.target_idx is None or self.dev_idx is None:
            raise KernelNciError("no selected target", "NFC_NOT_ACTIVATED")
        if self.target_protocol not in (NFC_PROTO_ISO14443, NFC_PROTO_ISO14443_B):
            raise KernelNciError("ISO-DEP target required", "NFC_BAD_PROTOCOL")
        frames = tuple(bytes(frame) for frame in frames)
        if not 2 <= len(frames) <= 8 or any(not 1 <= len(f) <= 1024 for f in frames):
            raise KernelNciError("invalid APDU batch", "INVALID_LENGTH")
        timeout_s = float(timeout_s)
        if not math.isfinite(timeout_s) or not 0.05 <= timeout_s <= 30.0:
            raise KernelNciError("invalid APDU timeout", "INVALID_TIMEOUT")
        helper = os.environ.get("NUXEL_NFC_AID_HELPER", NATIVE_AID_HELPER)
        try:
            proc = subprocess.run(
                [helper, str(self.dev_idx), str(self.target_idx),
                 str(self.target_protocol), "%.3f" % timeout_s,
                 *(f.hex() for f in frames)], input=b"",
                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                timeout=len(frames) * timeout_s * 2 + 2, check=False)
        except FileNotFoundError as exc:
            raise KernelNciError("native helper missing", "NFC_HELPER_MISSING") from exc
        except subprocess.TimeoutExpired as exc:
            raise KernelNciError("native helper timed out", "NFC_TIMEOUT") from exc
        if proc.returncode:
            raise KernelNciError("native APDU batch failed: " +
                                 proc.stderr.decode("utf-8", "replace").strip(),
                                 "NFC_TRANSCEIVE_FAILED")
        try:
            raw = [bytes.fromhex(line.decode("ascii")) for line in proc.stdout.splitlines()]
        except (ValueError, UnicodeError) as exc:
            raise KernelNciError("invalid helper batch framing", "NFC_SHORT_READ") from exc
        if not 1 <= len(raw) <= len(frames) or any(not 3 <= len(r) <= 4096 for r in raw):
            raise KernelNciError("invalid helper batch response", "NFC_SHORT_READ")
        replies = [r[NFC_HEADER_SIZE:] for r in raw]
        if (any(r[-2:] != b"\x90\x00" for r in replies[:-1]) or
                (len(replies) < len(frames) and replies[-1][-2:] == b"\x90\x00")):
            raise KernelNciError("incomplete or inconsistent APDU batch", "NFC_SHORT_READ")
        return replies


    def open_session(self, timeout_s=1.5):
        """Open one bounded interactive AF_NFC session and return an object.

        The object has ``call(frame)`` (returns one response payload) and
        ``close()``.  The native helper keeps one connected socket for the
        entire session, so dynamically chosen Type-2 READ pages share a single
        target activation.  ``close()`` is idempotent and always releases the
        target through the kernel raw-socket destructor path.
        """
        return _NativeNfcSession(self, timeout_s=timeout_s)


class _NativeNfcSession:
    def __init__(self, ctrl, timeout_s=1.5):
        import math
        import subprocess
        if ctrl.target_idx is None or ctrl.dev_idx is None:
            raise KernelNciError("no selected target", "NFC_NOT_ACTIVATED")
        if ctrl.target_protocol not in (NFC_PROTO_ISO14443, NFC_PROTO_ISO14443_B,
                                        NFC_PROTO_MIFARE):
            raise KernelNciError("unsupported target protocol", "NFC_BAD_PROTOCOL")
        timeout_s = float(timeout_s)
        if not math.isfinite(timeout_s) or not 0.05 <= timeout_s <= 30.0:
            raise KernelNciError("invalid session timeout", "INVALID_TIMEOUT")
        helper = os.environ.get("NUXEL_NFC_AID_HELPER", NATIVE_AID_HELPER)
        try:
            self.proc = subprocess.Popen(
                [helper, str(ctrl.dev_idx), str(ctrl.target_idx),
                 str(ctrl.target_protocol), "%.3f" % timeout_s, "--session"],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE)
        except FileNotFoundError as exc:
            raise KernelNciError("native helper missing", "NFC_HELPER_MISSING") from exc
        self.closed = False

    def call(self, frame):
        if self.closed:
            raise KernelNciError("AF_NFC session is closed", "NFC_NOT_ACTIVATED")
        frame = bytes(frame)
        if not 1 <= len(frame) <= 1024:
            raise KernelNciError("invalid session frame", "INVALID_LENGTH")
        if self.proc.poll() is not None:
            raise KernelNciError("native AF_NFC session closed early",
                                 "NFC_TRANSCEIVE_FAILED")
        try:
            self.proc.stdin.write((frame.hex() + "\n").encode("ascii"))
            self.proc.stdin.flush()
            line = self.proc.stdout.readline()
        except (OSError, BrokenPipeError) as exc:
            raise KernelNciError("native AF_NFC session closed",
                                 "NFC_TRANSCEIVE_FAILED") from exc
        if not line:
            raise KernelNciError("native AF_NFC target removed", "NFC_TARGET_LOST")
        try:
            raw = bytes.fromhex(line.decode("ascii").strip())
        except (ValueError, UnicodeError) as exc:
            raise KernelNciError("invalid session framing", "NFC_SHORT_READ") from exc
        if len(raw) < 2:
            raise KernelNciError("short session response", "NFC_SHORT_READ")
        return raw[NFC_HEADER_SIZE:]

    def close(self):
        if self.closed:
            return
        self.closed = True
        try:
            if self.proc.stdin:
                self.proc.stdin.close()
        except OSError:
            pass
        try:
            self.proc.wait(timeout=0.5)
        except Exception:
            try:
                self.proc.kill()
            except OSError:
                pass
            try:
                self.proc.wait(timeout=1.0)
            except Exception:
                pass
