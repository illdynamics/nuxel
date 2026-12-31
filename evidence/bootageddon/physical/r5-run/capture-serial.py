#!/usr/bin/env python3
"""Capture host wall-clock + SOC serial log during an R5 normal reboot."""
import os, sys, time, select, tty, termios
port = "/dev/cu.usbmodem1101"
out = sys.argv[1] if len(sys.argv) > 1 else "serial/boot.log"
dur = float(sys.argv[2]) if len(sys.argv) > 2 else 90.0
fd = os.open(port, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
tty.setraw(fd)
seq = sys.argv[3] if len(sys.argv) > 3 else ""
if seq:
    os.write(fd, seq.encode())
t0 = time.time()
end = t0 + dur
with open(out, "w") as f:
    f.write("# host_t0=%.3f\n" % t0)
    buf = b""
    while time.time() < end:
        r, _, _ = select.select([fd], [], [], 0.2)
        if not r:
            continue
        try:
            data = os.read(fd, 4096)
        except OSError:
            continue
        if not data:
            continue
        n = time.time()
        buf += data
        while b"\n" in buf:
            line, buf = buf.split(b"\n", 1)
            f.write("%.3f %s\n" % (n - t0, line.decode("utf-8", "replace").rstrip("\r")))
            f.flush()
    if buf:
        f.write("%.3f %s\n" % (time.time() - t0, buf.decode("utf-8", "replace")))
os.close(fd)
