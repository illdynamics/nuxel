#!/usr/bin/env python3
"""Mission 24A R3 — offline verification of built ARM64 kernel modules.

Reads each .ko as an ELF64 relocatable, extracts MODULE_INFO strings
(vermagic, depends, name) and the __versions symbol-CRC table, then checks:

  * ELF class/machine (ELF64 little-endian AArch64, ET_REL),
  * vermagic present and modversions/flags present when CONFIG_MODVERSIONS=y,
  * every imported symbol CRC in __versions matches an authoritative export
    row from a supplied Module.symvers (kernel + module dependency tables),
  * no imported symbol is left unresolved by modpost (module __versions
    entries must resolve).

Works on macOS/Linux with stdlib only. No device access.
"""
import argparse
import struct
import sys

EM_AARCH64 = 183


def _elf_sections(data):
    if data[:4] != b'\x7fELF' or data[4] != 2 or data[5] != 1:
        raise SystemExit('not an ELF64 little-endian file')
    e_machine = struct.unpack_from('<H', data, 0x12)[0]
    e_type = struct.unpack_from('<H', data, 0x10)[0]
    e_shoff = struct.unpack_from('<Q', data, 0x28)[0]
    e_shentsize = struct.unpack_from('<H', data, 0x3A)[0]
    e_shnum = struct.unpack_from('<H', data, 0x3C)[0]
    e_shstrndx = struct.unpack_from('<H', data, 0x3E)[0]
    if e_type != 1:
        raise SystemExit('not a relocatable object (ET_REL)')
    if e_machine != EM_AARCH64:
        raise SystemExit(f'unexpected machine {e_machine}, not AArch64')
    shdrs = []
    for i in range(e_shnum):
        off = e_shoff + i * e_shentsize
        fields = struct.unpack_from('<IIQQQQIIQQ', data, off)
        shdrs.append(fields)
    strsec = shdrs[e_shstrndx]
    stroff = strsec[4]
    out = {}
    for sh in shdrs:
        name_off = sh[0]
        end = data.index(b'\0', stroff + name_off)
        name = data[stroff + name_off:end].decode('ascii', 'replace')
        out[name] = {'offset': sh[4], 'size': sh[5], 'type': sh[1]}
    return out


def _cstr_blob(raw):
    strings = []
    for part in raw.split(b'\0'):
        if part:
            strings.append(part.decode('utf-8', 'replace'))
    return strings


def verify(ko_path, symvers_paths, require_modversions=True):
    with open(ko_path, 'rb') as fh:
        data = fh.read()
    secs = _elf_sections(data)
    problems = []
    info = {}
    mi = secs.get('.modinfo')
    if not mi:
        problems.append('missing .modinfo section')
    else:
        blob = data[mi['offset']:mi['offset'] + mi['size']]
        for s in _cstr_blob(blob):
            if '=' in s:
                key, val = s.split('=', 1)
                info.setdefault(key, []).append(val)
    vermagic = None
    for v in info.get('vermagic', []):
        if v:
            vermagic = v
    if not vermagic:
        problems.append('missing vermagic')
    elif require_modversions and 'modversions' not in vermagic.split():
        problems.append(f'vermagic lacks modversions: {vermagic!r}')

    # Parse authoritative export tables.
    exports = {}
    for path in symvers_paths:
        with open(path) as fh:
            for lineno, line in enumerate(fh, 1):
                line = line.strip()
                if not line:
                    continue
                fields = line.split('\t')
                if len(fields) < 3:
                    fields = line.split()
                if len(fields) < 3:
                    problems.append(f'malformed symvers row {path}:{lineno}')
                    continue
                try:
                    crc = int(fields[0], 16)
                except ValueError:
                    problems.append(f'bad CRC in {path}:{lineno}')
                    continue
                exports[fields[1]] = crc

    # Parse __versions (struct modversion_info { unsigned long crc; char name[56]; }).
    vers = secs.get('__versions')
    imported = []
    if require_modversions and not vers:
        problems.append('missing __versions section')
    elif vers:
        blob = data[vers['offset']:vers['offset'] + vers['size']]
        # 4.14 amd64/arm64 modversion_info: unsigned long crc; char name[64-8]
        entry_size = 64
        if len(blob) % entry_size != 0:
            # Some configs use 56-byte names without padding alignment.
            problems.append(f'__versions size {len(blob)} not a multiple of {entry_size}')
        for i in range(0, len(blob) - entry_size + 1, entry_size):
            crc = struct.unpack_from('<Q', blob, i)[0]
            raw = blob[i + 8:i + entry_size]
            name = raw.split(b'\0')[0].decode('ascii', 'replace')
            if not name:
                continue
            imported.append((name, crc))
    for name, crc in imported:
        want = exports.get(name)
        if want is None:
            problems.append(f'unversioned import {name} (no export table row)')
        elif want != crc:
            problems.append(f'CRC mismatch {name}: module=0x{crc:08x} exports=0x{want:08x}')
    return {
        'module': ko_path, 'vermagic': vermagic,
        'depends': (info.get('depends') or [''])[0],
        'name': (info.get('name') or [''])[0],
        'imported_crc_count': len(imported), 'problems': problems,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('modules', nargs='+')
    ap.add_argument('--symvers', nargs='+', required=True)
    ap.add_argument('--allow-no-modversions', action='store_true')
    args = ap.parse_args()
    failed = False
    for mod in args.modules:
        try:
            res = verify(mod, args.symvers,
                         require_modversions=not args.allow_no_modversions)
        except SystemExit as exc:
            print(f'FAIL {mod}: {exc}')
            failed = True
            continue
        status = 'FAIL' if res['problems'] else 'OK'
        print(f"{status} {res['module']} name={res['name']} "
              f"depends={res['depends']!r} crc_imports={res['imported_crc_count']}")
        if res['vermagic']:
            print(f"     vermagic={res['vermagic']}")
        for p in res['problems']:
            print(f"     - {p}")
            failed = True
    if failed:
        raise SystemExit(1)
    print('KERNEL_MODULE_ABI_VERIFY_OK')


if __name__ == '__main__':
    main()
