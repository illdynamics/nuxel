#!/usr/bin/env python3
"""Settled physical RAW still with bounded auto-exposure convergence.

Run inside ``nuxel-camera-runtime --switch ROLE --command``.  Uses the sensor's
real V4L2 exposure/analogue-gain controls (queried from the driver, never
assumed), measures the genuine black-subtracted green mean of each captured
RAW10 frame, and iterates exposure then gain toward a 12 % target (the same
target the native preview AE uses).  The final RAW set is captured after
convergence; controls are restored on exit.  Prints a JSON summary on stdout.

Usage: capture-ae.py SENSOR_NAME CAPTURE_NODE PREFIX [FRAMES]
"""
import fcntl
import json
import os
import struct
import subprocess
import sys
import time

EXPOSURE = 0x00980911
GAIN = 0x009e0903
QUERY = 0xC0445624
GET = 0xC008561B
SET = 0xC008561C
BLACK = 64
WHITE = 1023
TARGET = (WHITE - BLACK) * 0.12
RAWDUMP = "/usr/local/libexec/nuxel-camera-rawdump"


def ctrl(fd, request, ident, value=0):
    buf = bytearray(struct.pack("<Ii", ident, value))
    fcntl.ioctl(fd, request, buf)
    return struct.unpack_from("<i", buf, 4)[0]


def range_of(fd, ident):
    buf = bytearray(120)
    struct.pack_into("<I", buf, 0, ident)
    fcntl.ioctl(fd, QUERY, buf)
    return struct.unpack_from("<iiii", buf, 40)[:4]   # min max step default


def find_subdev(name):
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
    return nodes[0]


def raw_mean_green(path, width, height):
    """Black-subtracted green mean of an unpacked little-endian RAW10 frame."""
    data = open(path, "rb").read()
    if len(data) != width * height * 2:
        raise ValueError("RAW size mismatch: %d != %d" % (len(data), width * height * 2))
    import array
    words = array.array("H")
    words.frombytes(data)
    if sys.byteorder != "little":
        words.byteswap()
    gs = gn = 0
    for y in range(0, height, 2):
        base = y * width
        for x in range(0, width, 2):
            v = words[base + x] & 0x3FF
            if v > BLACK:
                gs += v - BLACK
            gn += 1
        for x in range(1, width, 2):
            v = words[base + x] & 0x3FF
            if v > BLACK:
                gs += v - BLACK
            gn += 1
    return gs / gn if gn else 0.0


def main():
    name, device, prefix = sys.argv[1:4]
    frames = int(sys.argv[4]) if len(sys.argv) > 4 else 4
    width = int(sys.argv[5]) if len(sys.argv) > 5 else 2016
    height = int(sys.argv[6]) if len(sys.argv) > 6 else 1512
    sub = find_subdev(name)
    fd = os.open(sub, os.O_RDWR | os.O_NONBLOCK)
    emin, emax, _es, edef = range_of(fd, EXPOSURE)
    gmin, gmax, _gs, gdef = range_of(fd, GAIN)
    old = {EXPOSURE: ctrl(fd, GET, EXPOSURE), GAIN: ctrl(fd, GET, GAIN)}
    steps = []
    try:
        exposure = old[EXPOSURE]
        gain = old[GAIN]
        for it in range(8):
            probe = prefix + ".probe"
            subprocess.run([RAWDUMP, "2", "4", device, probe],
                           check=True, capture_output=True)
            mean = raw_mean_green(probe + "_1.raw", width, height)
            for p in (probe + "_0.raw", probe + "_1.raw"):
                try: os.unlink(p)
                except OSError: pass
            steps.append({"iter": it, "exposure": exposure, "gain": gain,
                          "green_mean": round(mean, 2)})
            if abs(mean - TARGET) <= TARGET * 0.08:
                break
            if mean < TARGET:
                # raise exposure first, then gain
                if exposure < emax:
                    ne = int(exposure * TARGET / max(mean, 1.0))
                    ne = min(emax, max(ne, exposure + 1))
                    ctrl(fd, SET, EXPOSURE, ne)
                    if ctrl(fd, GET, EXPOSURE) == ne:
                        exposure = ne
                elif gain < gmax:
                    ng = min(gmax, max(gain + max(1, gain >> 2), gain + 1))
                    ctrl(fd, SET, GAIN, ng)
                    if ctrl(fd, GET, GAIN) == ng:
                        gain = ng
                else:
                    break
            else:
                # lower exposure first; when it is at min, lower gain
                if exposure > emin:
                    ne = int(exposure * TARGET / mean)
                    ne = max(emin, min(ne, exposure - 1))
                    ctrl(fd, SET, EXPOSURE, ne)
                    if ctrl(fd, GET, EXPOSURE) == ne:
                        exposure = ne
                elif gain > gmin:
                    ng = max(gmin, gain - max(1, gain >> 3))
                    ctrl(fd, SET, GAIN, ng)
                    if ctrl(fd, GET, GAIN) == ng:
                        gain = ng
                else:
                    break
        # Let the sensor settle at the converged controls, then capture the set.
        time.sleep(0.25)
        subprocess.run([RAWDUMP, str(frames), "4", device, prefix], check=True)
        final_exposure = ctrl(fd, GET, EXPOSURE)
        final_gain = ctrl(fd, GET, GAIN)
        print(json.dumps({
            "sensor": name, "subdev": sub, "device": device,
            "range": {"exposure": [emin, emax, edef], "gain": [gmin, gmax, gdef]},
            "original": {"exposure": old[EXPOSURE], "gain": old[GAIN]},
            "final": {"exposure": final_exposure, "gain": final_gain},
            "target_green_mean": round(TARGET, 2), "steps": steps,
        }), flush=True)
    finally:
        for ident, value in old.items():
            ctrl(fd, SET, ident, value)
        os.close(fd)


if __name__ == "__main__":
    main()
