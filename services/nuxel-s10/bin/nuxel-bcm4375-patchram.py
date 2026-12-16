#!/usr/bin/env python3
"""Nuxel S10+ BCM4375 patchram loader (recovered handset helper).

The handset implementation was recovered from /usr/lib/nuxel and its exact
hash was verified before integration.  It speaks the Broadcom HCI H4 command
protocol only: controller reset, Broadcom download-minidriver command
(0xFC2E), the verified BCM4375 HCD records, and a final reset.  It never
guesses GPIOs, baud parameters, or firmware contents.
"""
import os
import termios
import time
import select
import struct

HCD = os.environ.get("NUXEL_BT_HCD", "/lib/firmware/BCM4375B1.hcd")
TTY = os.environ.get("NUXEL_BT_TTY", "/dev/ttySAC1")


def open_tty():
    fd = os.open(TTY, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
    a = termios.tcgetattr(fd)
    a[0] = termios.IGNBRK
    a[1] = 0
    a[2] = termios.CLOCAL | termios.CREAD | termios.CS8 | termios.CRTSCTS
    a[3] = 0
    a[4] = termios.B115200
    a[5] = termios.B115200
    termios.tcsetattr(fd, termios.TCSANOW, a)
    termios.tcflush(fd, termios.TCIFLUSH | termios.TCOFLUSH)
    return fd


def send_cmd(fd, opcode, payload=b""):
    pkt = bytes([0x01]) + struct.pack("<H", opcode) + bytes([len(payload)]) + payload
    os.write(fd, pkt)


def read_events(fd, opcode, timeout=3.0):
    buf = b""
    end = time.time() + timeout
    while time.time() < end:
        r, _, _ = select.select([fd], [], [], 0.1)
        if r:
            try:
                c = os.read(fd, 8192)
            except BlockingIOError:
                c = b""
            if c:
                buf += c
        while len(buf) >= 3 and buf[0] == 0x04:
            ev = buf[1]
            ln = buf[2]
            if len(buf) < 3 + ln:
                break
            data = buf[3:3 + ln]
            buf = buf[3 + ln:]
            if ev == 0x0E and len(data) >= 3:
                op = struct.unpack("<H", data[1:3])[0]
                if op == opcode:
                    return 0, data[3:]
        if buf and buf[0] != 0x04:
            buf = buf[1:]
    return -1, buf


def main():
    fd = open_tty()
    time.sleep(0.2)
    send_cmd(fd, 0x0C03)
    rc, data = read_events(fd, 0x0C03, 3)
    print("reset", rc, data.hex() if isinstance(data, bytes) else data, flush=True)
    send_cmd(fd, 0xFC2E)
    rc, data = read_events(fd, 0xFC2E, 3)
    print("download_minidrv", rc, data.hex() if isinstance(data, bytes) else data, flush=True)
    time.sleep(0.05)
    d = open(HCD, "rb").read()
    i = 0
    ok = 0
    fail = 0
    t0 = time.time()
    while i + 3 <= len(d):
        op = struct.unpack("<H", d[i:i + 2])[0]
        plen = d[i + 2]
        payload = d[i + 3:i + 3 + plen]
        i += 3 + plen
        send_cmd(fd, op, payload)
        rc, data = read_events(fd, op, 3)
        if rc == 0:
            ok += 1
        else:
            fail += 1
            print("FAIL", ok + fail, "op", hex(op), "rc", rc, flush=True)
            if fail > 8:
                break
        if (ok + fail) % 200 == 0:
            print("progress", ok + fail, "ok", ok, "fail", fail, flush=True)
    print("patchram_done ok", ok, "fail", fail, "elapsed", round(time.time() - t0, 2), flush=True)
    time.sleep(0.25)
    send_cmd(fd, 0x0C03)
    rc, data = read_events(fd, 0x0C03, 3)
    print("final_reset", rc, data.hex() if isinstance(data, bytes) else data, flush=True)
    os.close(fd)


if __name__ == "__main__":
    main()
