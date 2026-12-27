#!/usr/bin/env python3
"""Fail closed when a module import has no matching qualified export CRC.

Use on the native build host. Pass the kernel export table followed by the
modpost-generated dependency table; never derive a table from guessed CRCs.
"""
import argparse
import subprocess


def exports(paths):
    result = {}
    for path in paths:
        with open(path) as source:
            for line in source:
                fields = line.split()
                if len(fields) < 3:
                    raise ValueError(f"malformed export row in {path}")
                crc, name = int(fields[0], 16), fields[1]
                if name in result and result[name] != crc:
                    raise ValueError(f"conflicting export CRC: {name}")
                result[name] = crc
    return result


def check(table, imports):
    failures = []
    for line in imports.splitlines():
        crc, name = line.split()
        if table.get(name) != int(crc, 16):
            failures.append(name)
    if not imports.strip():
        raise ValueError("empty version table; MODVERSIONS qualification unavailable")
    return failures


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('module')
    parser.add_argument('symvers', nargs='+')
    args = parser.parse_args()
    imported = subprocess.check_output(
        ['modprobe', '--show-modversions', args.module], text=True)
    failures = check(exports(args.symvers), imported)
    if failures:
        raise SystemExit('CRC qualification FAILED: ' + ', '.join(failures))
    print('All versioned imports match supplied export tables; provenance and vermagic require separate verification.')
