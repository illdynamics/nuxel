#!/usr/bin/env python3
"""Classify attached buffers in ONE complete, isolated WAYLAND_DEBUG=client log.

This is wire evidence, not proof of GPU rendering, successful compositor import,
scanout, or persistence. Never feed mixed connections or truncated logs. Keep raw
logs private; the summary emits only object IDs and counts. No policy mutation.
"""
import argparse
import collections
import json
import re
import sys

MESSAGE = re.compile(r'^\s*\[\s*(?:\d+:\d+:)?\d+(?:\.\d+)?\]\s*'
                     r'(?:\{[^}]*\}\s*)?(?P<out>->\s*)?'
                     r'(?P<iface>\w+)[@#](?P<id>\d+)\.(?P<method>\w+)\((?P<args>.*)\)\s*$')
NEW_BUFFER = re.compile(r'\bnew id wl_buffer[@#](\d+)\b')
BUFFER = re.compile(r'^wl_buffer[@#](\d+)(?:,|$)')
NEW_SURFACE = re.compile(r'\bnew id wl_surface[@#](\d+)\b')


def classify(lines):
    buffers = {}
    surfaces = {}
    counts = {}
    generations = collections.Counter()
    pending_async = set()
    errors = []
    messages = 0
    for line in lines:
        m = MESSAGE.match(line.rstrip('\n'))
        if not m:
            continue
        messages += 1
        iface, method, args = (m[k] for k in ('iface', 'method', 'args'))
        oid = int(m['id'])
        out = bool(m['out'])
        if out and iface == 'wl_compositor' and method == 'create_surface':
            target = NEW_SURFACE.search(args)
            if target:
                sid = int(target[1])
                generations[sid] += 1
                key = f'{sid}:{generations[sid]}'
                surfaces[sid] = {'key': key, 'pending': None}
                counts[key] = collections.Counter()
        elif out and iface == 'wl_shm_pool' and method == 'create_buffer':
            target = NEW_BUFFER.search(args)
            if target:
                buffers[int(target[1])] = 'shm'
        elif iface == 'zwp_linux_buffer_params_v1':
            if out and method == 'create':
                pending_async.add(oid)
            elif out and method == 'create_immed':
                target = NEW_BUFFER.search(args)
                if target:
                    buffers[int(target[1])] = 'dmabuf'
            elif not out and method == 'created':
                target = NEW_BUFFER.search(args)
                if target and oid in pending_async:
                    buffers[int(target[1])] = 'dmabuf'
                else:
                    errors.append('unmatched async DMA-BUF created event')
                pending_async.discard(oid)
            elif not out and method == 'failed':
                errors.append('DMA-BUF creation failed')
                pending_async.discard(oid)
        elif out and iface == 'wl_surface':
            surface = surfaces.get(oid)
            if surface is None:
                if method in ('attach', 'commit'):
                    errors.append(f'surface {oid} missing creation (incomplete or mixed trace)')
                continue
            if method == 'attach':
                target = BUFFER.match(args)
                # Resolve at attach time; the client may destroy its buffer
                # object before committing, while the server retains backing.
                surface['pending'] = (buffers.get(int(target[1]), 'unknown') if target
                                      else 'null' if args.startswith('nil') or args.startswith('null')
                                      else 'unknown')
            elif method == 'commit':
                kind = surface['pending']
                counts[surface['key']][kind or 'no_new_buffer'] += 1
                surface['pending'] = None
            elif method == 'destroy':
                surfaces.pop(oid, None)
        elif out and iface == 'wl_buffer' and method == 'destroy':
            buffers.pop(oid, None)
        elif not out and iface == 'wl_display' and method == 'error':
            errors.append('Wayland protocol error')
    return {'messages': messages, 'surfaces': {k: dict(v) for k, v in counts.items()},
            'errors': errors, 'scope': 'client wire submissions only'}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('trace')
    ap.add_argument('--surface', help='independently identified object:generation, e.g. 27:1')
    ap.add_argument('--min-frames', type=int, default=120)
    args = ap.parse_args()
    if args.min_frames < 1:
        ap.error('--min-frames must be positive')
    with open(args.trace, encoding='utf-8', errors='replace') as stream:
        result = classify(stream)
    selected = result['surfaces'].get(args.surface, {})
    candidate = bool(args.surface and selected.get('dmabuf', 0) >= args.min_frames
                     and not selected.get('shm', 0) and not selected.get('unknown', 0)
                     and not result['errors'])
    result['selected_surface'] = args.surface
    result['dmabuf_wire_candidate'] = candidate
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if candidate else 1


if __name__ == '__main__':
    sys.exit(main())
