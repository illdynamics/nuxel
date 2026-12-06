#!/usr/bin/env python3
"""Replace an equal-sized raw Image in a verified S10+ BOOT readback.

This conservative path preserves every container byte outside the kernel,
including the compressed ramdisk, appended DTB and partition padding. A size
change or populated boot ID requires the general boot image builder instead.
This tool never writes a block device.
"""
import argparse
import hashlib
from pathlib import Path
import struct


def replace(base, kernel):
    assert len(base) == 57671680 and base[:8] == b"ANDROID!", "unexpected BOOT container"
    size = struct.unpack_from("<I", base, 8)[0]
    page, version = struct.unpack_from("<II", base, 36)
    assert page == 2048 and version == 1, "unexpected header"
    assert base[576:608] == bytes(32), "populated boot ID requires recomputation"
    assert kernel[56:60] == b"ARMd", "expected uncompressed ARM64 Image"
    assert len(kernel) == size, "kernel size changed: use general container builder"
    result = base[:page] + kernel + base[page + size:]
    assert len(result) == len(base)
    assert result[:page] == base[:page]
    assert result[page + size:] == base[page + size:]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("kernel", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--base-sha256", required=True)
    args = parser.parse_args()
    base = args.base.read_bytes()
    assert hashlib.sha256(base).hexdigest() == args.base_sha256, "base identity mismatch"
    result = replace(base, args.kernel.read_bytes())
    with args.output.open("xb") as stream:
        stream.write(result)
    assert args.output.read_bytes() == result
    print(hashlib.sha256(result).hexdigest(), args.output)


if __name__ == "__main__":
    main()
