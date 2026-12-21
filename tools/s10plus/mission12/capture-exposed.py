#!/usr/bin/env python3
"""Capture a settled physical RAW still at reported V4L2 exposure/gain maxima.

Run inside nuxel-camera-runtime --switch ROLE --command. Restore controls on exit.
"""
import fcntl
import os
import struct
import subprocess
import sys

EXPOSURE = 0x00980911
GAIN = 0x009e0903
QUERY = 0xC0445624
GET = 0xC008561B
SET = 0xC008561C


def ctrl(fd, request, ident, value=0):
    buf = bytearray(struct.pack("<Ii", ident, value))
    fcntl.ioctl(fd, request, buf)
    return struct.unpack_from("<i", buf, 4)[0]


def maximum(fd, ident):
    buf = bytearray(68)
    struct.pack_into("<I", buf, 0, ident)
    fcntl.ioctl(fd, QUERY, buf)
    return struct.unpack_from("<i", buf, 44)[0]


def main():
    name, device, output = sys.argv[1:4]
    nodes = []
    for node in sorted(os.listdir("/sys/class/video4linux")):
        if node.startswith("v4l-subdev"):
            try:
                label = open("/sys/class/video4linux/%s/name" % node).read()
            except OSError:
                continue
            if label.startswith(name + " "):
                nodes.append("/dev/" + node)
    if len(nodes) != 1:
        raise RuntimeError("expected exactly one subdevice for %s: %r" % (name, nodes))
    fd = os.open(nodes[0], os.O_RDWR | os.O_NONBLOCK)
    old = {ident: ctrl(fd, GET, ident) for ident in (EXPOSURE, GAIN)}
    try:
        for ident in (EXPOSURE, GAIN):
            target = maximum(fd, ident)
            ctrl(fd, SET, ident, target)
            print("control %x: %d -> %d" % (ident, old[ident], ctrl(fd, GET, ident)), flush=True)
        subprocess.run(["/usr/local/libexec/nuxel-camera-rawdump", "4", "4", device, output], check=True)
    finally:
        for ident in (EXPOSURE, GAIN):
            ctrl(fd, SET, ident, old[ident])
        os.close(fd)


if __name__ == "__main__":
    main()
