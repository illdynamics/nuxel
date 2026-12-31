#!/usr/bin/env python3
"""Offline rev26 R7 delta for the verified R3 NFC BOOT candidate. Never flash."""
import argparse
import hashlib
import lzma
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'tools/s10plus'))
from newc import iter_records  # noqa: E402

BASE = 'd3cc82f78779d103921fcd16e0e515455a5ac4269558c51d5e7b795ab61c3ad0'
PLAYER = '3426c3e94db370686c9f141c96da46fdffd181bbdadd4c1ef68f7f8d1fd46c36'
PLAYER_PATH = 'opt/nuxel/nuxel-anim-player'
START = b'    # --- bounded handshake: MP4 owns'
END = b'    nuxel_marker FIRST_LIGHT_STOPPED'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def handshake(data):
    if data.count(START) != 1 or data.count(END) != 1:
        raise ValueError('ambiguous MP4 handoff')
    return data[data.index(START):data.index(END, data.index(START))]


def patch_cpio(raw, init, player):
    # Keep the qualified live init's other device-specific decisions, record
    # metadata, ordering, and private trailer padding exactly as supplied.
    result = bytearray()
    replaced = set()
    for off, name, mode, size, pos, padded in iter_records(raw):
        end = pos + padded
        if name not in ('init', PLAYER_PATH):
            result.extend(raw[off:end])
            continue
        if name in replaced or mode != 0o100755:
            raise ValueError('unexpected executable metadata')
        replaced.add(name)
        payload = raw[pos:pos + size]
        if name == 'init':
            payload = payload.replace(handshake(payload), handshake(init), 1)
        else:
            payload = player
        header = bytearray(raw[off:pos])
        header[54:62] = b'%08x' % len(payload)
        result.extend(header + payload + bytes(-len(payload) % 4))
    if replaced != {'init', PLAYER_PATH} or any(raw[end:]):
        raise ValueError('missing executable or unexpected trailer')
    return bytes(result) + raw[end:]


def prepare(base, player, init):
    if digest(base) != BASE or digest(player) != PLAYER:
        raise ValueError('unrecognized NFC image or animation player')
    # v1 BOOT has a fixed padded ramdisk slot and separate DTB/DTBO.
    kernel_size, _, size = struct.unpack_from('<III', base, 8)
    page, = struct.unpack_from('<I', base, 36)
    start = page + (kernel_size + page - 1) // page * page
    dec = lzma.LZMADecompressor(format=lzma.FORMAT_ALONE)
    raw = dec.decompress(base[start:start + size])
    if not dec.eof or any(dec.unused_data):
        raise ValueError('unexpected ramdisk layout')
    cpio = patch_cpio(raw, init, player)
    compressed = lzma.compress(cpio, format=lzma.FORMAT_ALONE, preset=6)
    if len(compressed) > size:
        raise ValueError('repacked initramfs exceeds the original slot')
    ramdisk = compressed.ljust(size, b'\0')
    if lzma.LZMADecompressor(format=lzma.FORMAT_ALONE).decompress(ramdisk) != cpio:
        raise ValueError('ramdisk readback failed')
    print('ramdisk', digest(ramdisk), 'slot slack', size - len(compressed))
    return base[:start] + ramdisk + base[start + size:]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('candidate', 'player', 'output'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    image = prepare(args.candidate.read_bytes(), args.player.read_bytes(),
                    (ROOT / 'boot/initramfs/init.sh').read_bytes())
    # Exclusive creation guards against overwriting a rollback copy.
    with args.output.open('xb') as f:
        f.write(image)
    print('BOOT', digest(image))


if __name__ == '__main__':
    main()
