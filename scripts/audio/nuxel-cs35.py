#!/usr/bin/env python3
"""Tiny CS35L40/41 I2C register helper for Nuxel live diagnostics.

usage: nuxel-cs35.py ADDR r REG [REG...]
       nuxel-cs35.py ADDR WRITE_REG VALUE
ADDR is 0x40 or 0x41 on /dev/i2c-11.
"""
import ctypes, os, struct, sys

libc = ctypes.CDLL("libc.so.6", use_errno=True)
I2C_SLAVE_FORCE = 0x0706
I2C_RDWR = 0x0707

class i2c_msg(ctypes.Structure):
    _fields_ = [("addr", ctypes.c_ushort), ("flags", ctypes.c_ushort),
                ("len", ctypes.c_ushort), ("buf", ctypes.POINTER(ctypes.c_char))]

class i2c_rdwr_ioctl_data(ctypes.Structure):
    _fields_ = [("msgs", ctypes.POINTER(i2c_msg)), ("nmsgs", ctypes.c_uint)]

def _open(addr):
    fd = os.open("/dev/i2c-11", os.O_RDWR)
    if libc.ioctl(fd, I2C_SLAVE_FORCE, addr) < 0:
        e = ctypes.get_errno()
        raise OSError(e, os.strerror(e))
    return fd

def read(fd, addr, reg):
    w = ctypes.create_string_buffer(struct.pack(">I", reg), 4)
    r = ctypes.create_string_buffer(4)
    msgs = (i2c_msg * 2)(
        i2c_msg(addr, 0, 4, ctypes.cast(w, ctypes.POINTER(ctypes.c_char))),
        i2c_msg(addr, 1, 4, ctypes.cast(r, ctypes.POINTER(ctypes.c_char))),
    )
    req = i2c_rdwr_ioctl_data(msgs, 2)
    if libc.ioctl(fd, I2C_RDWR, ctypes.byref(req)) < 0:
        e = ctypes.get_errno()
        raise OSError(e, "read %#x: %s" % (reg, os.strerror(e)))
    return int.from_bytes(r.raw, "big")

def write(fd, addr, reg, val):
    w = ctypes.create_string_buffer(struct.pack(">II", reg, val), 8)
    msgs = (i2c_msg * 1)(i2c_msg(addr, 0, 8, ctypes.cast(w, ctypes.POINTER(ctypes.c_char))))
    req = i2c_rdwr_ioctl_data(msgs, 1)
    if libc.ioctl(fd, I2C_RDWR, ctypes.byref(req)) < 0:
        e = ctypes.get_errno()
        raise OSError(e, "write %#x: %s" % (reg, os.strerror(e)))

def main():
    if len(sys.argv) < 4:
        raise SystemExit(__doc__)
    addr = int(sys.argv[1], 0)
    fd = _open(addr)
    if sys.argv[2] == "r":
        for reg in sys.argv[3:]:
            r = int(reg, 0)
            print("%#010x %#010x" % (r, read(fd, addr, r)))
    else:
        write(fd, addr, int(sys.argv[2], 0), int(sys.argv[3], 0))

if __name__ == "__main__":
    main()
