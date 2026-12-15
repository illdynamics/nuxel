#!/usr/bin/env python3
"""Recover function symbols from Android .gnu_debugdata (XZ mini-debuginfo).

Broadcom's vendor gpsd / lhd are stripped but embed a .gnu_debugdata section
containing an XZ-compressed mini-ELF whose .symtab/.strtab hold the original
demangled-capable C++ symbol names plus their virtual addresses and sizes.

For these two binaries the mini-ELF st_value directly matches the main
binary's virtual layout (both load .text at 0x275000), so the recovered
addresses are usable for objdump/capstone disassembly of the MEIF/ME2PE
codec and the host-side GlPe navigation engine.

Usage:
  python3 extract_gnss_symbols.py <vendor-binary> [--pattern SUBSTRING] [--demangle]

Notes:
  - Resolution of st_value depends on the toolchain; always sanity-check the
    first few addresses against the main ELF's section map (see --sanity).
  - No binary is executed. Output is address/size/name text only.
"""
import argparse
import io
import lzma
import sys

from elftools.elf.elffile import ELFFile


def extract_symbols(path):
    try:
        fp = open(path, 'rb')
    except OSError as exc:
        raise SystemExit(f"{path}: cannot open: {exc}")
    with fp:
        elf = ELFFile(f)
        sec = elf.get_section_by_name('.gnu_debugdata')
        if sec is None:
            raise SystemExit(f"{path}: no .gnu_debugdata section")
        f.seek(sec['sh_offset'])
        raw = f.read(sec['sh_size'])
    try:
        dec = lzma.decompress(raw)
    except lzma.LZMAError as exc:
        raise SystemExit(f"{path}: .gnu_debugdata is not XZ (or corrupt): {exc}")
    mini = ELFFile(io.BytesIO(dec))
    symtab = mini.get_section_by_name('.symtab')
    if symtab is None:
        raise SystemExit(f"{path}: decompressed mini-ELF has no .symtab")
    out = []
    for sym in symtab.iter_symbols():
        nm = sym.name
        if not nm:
            continue
        typ = sym['st_info']['type']
        if typ != 'STT_FUNC':
            continue
        if sym['st_size'] < 1 or sym['st_value'] == 0:
            continue
        out.append((sym['st_value'], sym['st_size'], nm))
    return out


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('binary')
    ap.add_argument('--pattern', help='substring filter on symbol name')
    ap.add_argument('--sanity', action='store_true',
                    help='also print the main ELF .text base for VA sanity check')
    args = ap.parse_args(argv)

    syms = extract_symbols(args.binary)
    if args.sanity:
        with open(args.binary, 'rb') as f:
            elf = ELFFile(f)
            t = elf.get_section_by_name('.text')
            print(f"# main-ELF .text base=0x{t['sh_addr']:x} size=0x{t['sh_size']:x}",
                  file=sys.stderr)

    for va, sz, nm in sorted(syms):
        if args.pattern and args.pattern not in nm:
            continue
        print(f"{va:016x} {sz:6x} {nm}")


if __name__ == '__main__':
    main(sys.argv[1:])
