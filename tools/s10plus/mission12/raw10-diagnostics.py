#!/usr/bin/env python3
"""Read-only statistics for captured unpacked little-endian 16-bit GRBG10.
No camera access, frame writes, inferred bit shifts or calibration changes.
Use the actual negotiated dimensions and row stride. Output is diagnostic, not
proof of physical lighting, sensor identity, Bayer phase or optical acceptance.
"""
import argparse
import array
import hashlib
import json
from pathlib import Path
import sys


def analyze(data, width, height, stride=None, black=64, white=1023):
    stride = width * 2 if stride is None else stride
    if width <= 0 or height <= 0 or width % 2 or height % 2 or stride < width * 2 or stride % 2:
        raise ValueError("positive even dimensions and valid 16-bit row stride required")
    if len(data) != stride * height:
        raise ValueError("file length does not match dimensions and stride")
    if not 0 <= black < white <= 1023:
        raise ValueError("invalid nominal RAW10 levels")
    words = array.array("H")
    words.frombytes(data)
    if sys.byteorder != "little":
        words.byteswap()
    # Do not mask upper bits: an alignment/packing defect must remain visible.
    hist = [[0] * 65536 for _ in range(4)]
    row_words = stride // 2
    for y in range(height):
        offset = y * row_words
        for x in range(width):
            hist[(y % 2) * 2 + x % 2][words[offset + x]] += 1

    def summarize(h):
        n = sum(h)
        def quantile(p):
            rank = int((n - 1) * p)
            cumulative = 0
            for value, count in enumerate(h):
                cumulative += count
                if cumulative > rank:
                    return value
            raise AssertionError("empty histogram")
        return {
            "pixels": n, "min": quantile(0), "p01": quantile(.01),
            "p50": quantile(.50), "p95": quantile(.95), "p99": quantile(.99),
            "max": quantile(1),
            "mean": sum(i * count for i, count in enumerate(h)) / n,
            "at_or_below_nominal_black": sum(h[:black + 1]),
            "at_or_above_nominal_white": sum(h[white:]),
            "out_of_raw10_range": sum(h[1024:]),
        }
    overall = [sum(counts) for counts in zip(*hist)]
    return {"sha256": hashlib.sha256(data).hexdigest(),
            "width": width, "height": height, "stride": stride,
            "nominal_black": black, "nominal_white": white,
            "overall": summarize(overall),
            "grbg_parity_assumed": {label: summarize(h) for label, h in
                                    zip(("G_even", "R", "B", "G_odd"), hist)}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw", type=Path, nargs="+")
    parser.add_argument("--width", type=int, required=True)
    parser.add_argument("--height", type=int, required=True)
    parser.add_argument("--stride", type=int)
    parser.add_argument("--black", type=int, default=64)
    parser.add_argument("--white", type=int, default=1023)
    args = parser.parse_args()
    for path in args.raw:
        report = analyze(path.read_bytes(), args.width, args.height,
                         args.stride, args.black, args.white)
        print(json.dumps({"file": str(path), **report}, sort_keys=True))


if __name__ == "__main__":
    main()
