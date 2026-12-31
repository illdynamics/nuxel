#!/usr/bin/env python3
"""Offline replacement of the final DT_TABLE payload in a full private readback.

Preserves all other payloads, offsets, descriptor metadata and partition padding.
Only the selected size, container total size and selected payload may change.
This is NOT S-Boot compatibility proof, a release gate or flash authorization.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

import dt_graph


def sha(data):
    return hashlib.sha256(data).hexdigest()


def replace_last(source, overlay, index, partition_bytes, expected_sha256):
    if len(source) != partition_bytes or sha(source) != expected_sha256:
        raise ValueError('baseline partition size/hash mismatch')
    entries = dt_graph.dtbo_entries(source)
    if not 0 <= index < len(entries):
        raise ValueError('selected index out of bounds')
    total, hsize, esize, count, eoff, page, version = struct.unpack_from('>7I', source, 4)
    if version != 0:
        raise ValueError('only uncompressed version-0 DT_TABLE is qualified')
    selected = entries[index]
    off, size = selected['offset'], selected['size']
    if off != max(e['offset'] for e in entries):
        raise ValueError('only final payload replacement is supported; offsets must not move')
    oldtree = dt_graph.parse_fdt(source[off:off + size])
    newtree = dt_graph.parse_fdt(overlay)
    if len(dt_graph.extract_fdts(overlay)[0]) != len(overlay):
        raise ValueError('replacement must be one bare FDT without trailing padding')
    for key in ('compatible', 'dtbo-hw_rev', 'dtbo-hw_rev_end'):
        a, b = oldtree.root.props.get(key), newtree.root.props.get(key)
        if a is None or b is None or a.data != b.data:
            raise ValueError('replacement changes or lacks board identity: ' + key)
    if not any(n.startswith('/fragment@') for n in newtree.nodes):
        raise ValueError('replacement has no overlay fragments')
    # Unknown trailers could be checksums/signatures. Never silently discard them.
    if overlay != source[off:off + size] and any(source[off + size:]):
        raise ValueError('nonzero trailer/padding requires independent format analysis')
    end = off + len(overlay)
    newtotal = total if end <= total else (end + 3) & ~3
    if newtotal > partition_bytes:
        raise ValueError('replacement exceeds verified partition capacity')
    out = bytearray(source)
    out[off:max(off + size, end)] = b'\0' * max(size, len(overlay))
    out[off:end] = overlay
    struct.pack_into('>I', out, 4, newtotal)
    struct.pack_into('>I', out, eoff + index * esize, len(overlay))
    result = bytes(out)
    dt_graph.dtbo_entries(result)
    # Preserve even unknown extended header/entry data.
    mask = bytearray(result)
    mask[4:8] = source[4:8]
    entrypos = eoff + index * esize
    mask[entrypos:entrypos + 4] = source[entrypos:entrypos + 4]
    mask[off:max(off + size, end)] = source[off:max(off + size, end)]
    if bytes(mask) != source:
        raise ValueError('unexpected byte change outside selected payload/size fields')
    return result, {'result': 'PACKED_OFFLINE_NOT_DEPLOYABLE',
                    'baseline_sha256': sha(source), 'candidate_sha256': sha(result),
                    'overlay_sha256': sha(overlay), 'selected_index': index,
                    'selected_offset': off, 'old_size': size, 'new_size': len(overlay),
                    'partition_bytes': partition_bytes,
                    'unchanged_entries': [e['index'] for e in entries if e['index'] != index]}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--baseline', required=True, type=Path)
    ap.add_argument('--baseline-sha256', required=True)
    ap.add_argument('--overlay', required=True, type=Path)
    ap.add_argument('--index', required=True, type=int)
    ap.add_argument('--partition-bytes', required=True, type=int)
    ap.add_argument('--output', required=True, type=Path)
    a = ap.parse_args()
    try:
        out, receipt = replace_last(a.baseline.read_bytes(), a.overlay.read_bytes(),
                                    a.index, a.partition_bytes, a.baseline_sha256)
        # Exclusive creation prevents overwriting sources or prior candidates.
        with a.output.open('xb') as f:
            f.write(out)
        print(json.dumps(receipt, indent=2, sort_keys=True))
    except (OSError, ValueError) as exc:
        print('FAIL CLOSED: ' + str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
