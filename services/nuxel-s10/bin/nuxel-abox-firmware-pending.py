#!/usr/bin/env python3
"""Complete ABOX firmware requests left pending before the real root was mounted.

Linux 4.14 shares pending firmware buffers between asynchronous and direct
requests. A runtime resume can therefore wait for the old fallback request even
when /lib/firmware now exists. Supply the existing Calliope bytes through the
kernel's firmware loading API before keepawake resumes the parent. This neither
changes PM policy nor declares the DSP ready; the normal MUB0 checks still apply.
"""
import hashlib
from pathlib import Path
import sys
import time

ABOX = Path('/sys/devices/platform/18c50000.abox')
FIRMWARE = Path('/lib/firmware')
NAMES = ('calliope_sram.bin', 'calliope_sram_2.bin',
         'calliope_dram.bin', 'calliope_dram_2.bin')


def complete_pending(abox, firmware):
    # Validate/read every requested image before starting any upload. Only this
    # device's four exact names are eligible; no global firmware timeout change
    # and no generic uevent path or arbitrary firmware name is accepted.
    pending = []
    for name in NAMES:
        request = abox / 'firmware' / name
        if not request.exists():
            continue
        if request.is_symlink() or request.resolve().parent != (abox / 'firmware').resolve():
            raise RuntimeError('unexpected firmware request path: ' + str(request))
        if not (request / 'loading').is_file() or not (request / 'data').is_file():
            raise RuntimeError('incomplete firmware interface: ' + name)
        data = (firmware / name).read_bytes()
        if not data:
            raise RuntimeError('empty firmware: ' + name)
        pending.append((name, request, data))
    for name, request, data in pending:
        # A request may have completed independently since enumeration.
        try:
            loading = (request / 'loading').open('wb', buffering=0)
        except FileNotFoundError:
            continue
        with loading:
            started = False
            try:
                loading.write(b'1\n')
                started = True
                with (request / 'data').open('wb', buffering=0) as target:
                    remaining = memoryview(data)
                    while remaining:
                        written = target.write(remaining)
                        if not written:
                            raise OSError('firmware upload made no progress')
                        remaining = remaining[written:]
                loading.write(b'0\n')
            except Exception:
                if started:
                    try:
                        loading.write(b'-1\n')
                    except OSError as abort_error:
                        print('ABOX firmware abort failed: ' + str(abort_error), file=sys.stderr)
                raise
        print('ABOX firmware supplied name=%s bytes=%d sha256=%s monotonic=%.6f' %
              (name, len(data), hashlib.sha256(data).hexdigest(), time.monotonic()), flush=True)
    return len(pending)


def main():
    try:
        complete_pending(ABOX, FIRMWARE)
    except (OSError, RuntimeError) as error:
        print('ABOX pending firmware failed: ' + str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
