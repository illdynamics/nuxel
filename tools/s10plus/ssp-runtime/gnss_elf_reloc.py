#!/usr/bin/env python3
"""Relocating ELF loader model for the matched vendor gpsd.

The existing reference harness loads gpsd by copying PT_LOAD segments verbatim.
That leaves the .data.rel.ro vtables and .got entries as file bytes, which for
this PIE are *zero* (they are filled by R_AARCH64_RELATIVE dynamic relocations
at load time).  This is exactly why the vendor serializer driver produced zero
GlMeSrdTransaction::Add() calls under the old harness: every real vtable slot
was a null pointer, so the synthetic-interface fallback was required.

This module applies the loader's relocations so the real vtable/function
pointers are populated, allowing the *actual* ``GlMeSrdAsicConfig`` constructor
(0x4a6538), ``SetConfigParameters`` (gps.xml parser, 0x4a8c68), ``SetRfType``
(0x4a6a38) and ``SetHwAsicVersion`` (0x4a7210) to execute under Unicorn without
synthetic vtable stubs.

Offline reference only: nothing here opens a device or sends anything to
hardware.

Loader facts (read from the hash-matched DTK9 gpsd, not guessed):

  * .rela.dyn holds 12,797 relocations; 12,634 are R_AARCH64_RELATIVE (type
    1027), 153 R_AARCH64_ABS64 (type 257), 10 R_AARCH64_GLOB_DAT (type 1025).
  * R_AARCH64_RELATIVE semantics (static PIE, load bias 0):
        *(uint64)(r_offset) = r_addend
    9,282 of the RELATIVE addends target .text (virtual method bodies / out of
    line thunks); the rest target .data.rel.ro vtables, .got and .rodata
    pointers.  This is the vtable population step.
  * The GlMeSrdAsicConfig vtable lives at 0x7ab888 and its first slots are
    RELATIVE entries pointing at 0x79e6f8 / 0x79ed48 / 0x79eda0 ... (verified
    by reading the relocation table).
"""
from __future__ import annotations

import hashlib
import struct
from pathlib import Path
from typing import Dict, List, Tuple

EXPECTED_GPSD_SHA256 = (
    "502447386fbf55b7174827d61bb8f5b32d53dcbddba860ab9c79b489e98133fd"
)

# R_AARCH64 relocation type constants (ELF for ARM 64-bit).
R_AARCH64_RELATIVE = 1027
R_AARCH64_GLOB_DAT = 1025
R_AARCH64_ABS64 = 257
R_AARCH64_JUMP_SLOT = 1026


class RelocError(RuntimeError):
    pass


def _read_elf(path):
    path = Path(path)
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest != EXPECTED_GPSD_SHA256:
        raise RelocError("gpsd does not match the pinned DTK9 artifact (%s)" % digest)

    def _u32(off):
        return struct.unpack_from("<I", data, off)[0]

    # ELF header: e_ehsize @40, e_phnum @56 (LE64) -> e_phoff @32, e_phentsize @54
    phoff = struct.unpack_from("<Q", data, 32)[0]
    phentsize, phnum = struct.unpack_from("<HH", data, 54)
    phdrs = []
    for i in range(phnum):
        off = phoff + i * phentsize
        (ptype, p_flags, p_offset, p_vaddr, _ppaddr, p_filesz, p_memsz,
         p_align) = struct.unpack_from("<IIQQQQQQ", data, off)
        phdrs.append({
            "type": ptype, "offset": p_offset, "vaddr": p_vaddr,
            "filesz": p_filesz, "memsz": p_memsz, "flags": p_flags,
            "align": p_align,
        })
    # Section headers (needed for .dynamic -> DT_RELA/DT_RELASZ + .rela.dyn)
    shoff = struct.unpack_from("<Q", data, 40)[0]
    shentsize, shnum, shstrndx = struct.unpack_from("<HHH", data, 58)
    shdrs = []
    for i in range(shnum):
        off = shoff + i * shentsize
        (sh_name, sh_type, sh_flags, sh_addr, sh_offset, sh_size, sh_link,
         sh_info, sh_addralign, sh_entsize) = struct.unpack_from(
            "<IIQQQQIIQQ", data, off)
        shdrs.append({
            "name": sh_name, "type": sh_type, "flags": sh_flags,
            "addr": sh_addr, "offset": sh_offset, "size": sh_size,
            "link": sh_link, "info": sh_info, "entsize": sh_entsize,
        })
    # shstrtab
    shstr = shdrs[shstrndx]
    strtab = data[shstr["offset"]:shstr["offset"] + shstr["size"]]

    def _sname(sec):
        n = sec["name"]
        end = strtab.find(b"\x00", n)
        return strtab[n:end].decode("latin-1")

    by_name = {}
    for s in shdrs:
        try:
            by_name[_sname(s)] = s
        except Exception:
            pass

    # Collect SHT_RELA sections (type 4) and their relocations.
    relas = []
    for s in shdrs:
        if s["type"] == 4:  # SHT_RELA
            relas.append(s)

    return data, phdrs, by_name, relas


def iter_relocations(data, relas):
    """Yield (r_offset, r_type, r_addend, r_sym) for every SHT_RELA section."""
    for s in relas:
        off = s["offset"]
        end = off + s["size"]
        entsize = s["entsize"] or 24
        while off < end:
            r_offset, r_info, r_addend = struct.unpack_from("<QQq", data, off)
            r_type = r_info & 0xFFFFFFFF
            r_sym = r_info >> 32
            yield r_offset, r_type, r_addend, r_sym
            off += entsize


def apply_relocations(mem: bytearray, data: bytes, relas) -> Dict[int, int]:
    """Apply the dynamic relocations to a bytearray-mapped image.

    Returns a summary dict: {type: count}.  For R_AARCH64_RELATIVE:
    *(u64 @ r_offset) = r_addend.  GLOB_DAT/ABS64/JUMP_SLOT would need the
    dynamic symbol table, which is not required for the constructor/config
    path (no external PLT symbol resolution during config load); unsupported
    symbols are recorded but left as-is so the call still fails loudly rather
    than silently.
    """
    counts: Dict[int, int] = {}
    for r_offset, r_type, r_addend, r_sym in iter_relocations(data, relas):
        counts[r_type] = counts.get(r_type, 0) + 1
        if r_offset + 8 > len(mem):
            continue
        if r_type == R_AARCH64_RELATIVE:
            # load bias is 0 for this static-PIE link layout
            struct.pack_into("<Q", mem, r_offset, r_addend & 0xFFFFFFFFFFFFFFFF)
        # GLOB_DAT / ABS64 / JUMP_SLOT reference .dynsym; leave unresolved
        # (the config path does not touch them) but do not crash the loader.
    return counts


def load_image(path) -> Tuple[bytearray, List[dict], bytes]:
    """Load the PIE image into a bytearray and apply RELATIVE relocations.

    Returns (memory_image, program_headers, file_bytes).  The image is laid
    out at the ELF virtual addresses (bias 0) exactly as the reference harness
    does, but with R_AARCH64_RELATIVE relocations applied afterward.
    """
    data, phdrs, by_name, relas = _read_elf(path)
    # Determine the image extent.
    lo = min(p["vaddr"] & ~0xFFF for p in phdrs if p["type"] == 1)
    hi = max((p["vaddr"] + p["memsz"] + 0xFFF) & ~0xFFF
             for p in phdrs if p["type"] == 1)
    mem = bytearray(hi - lo)
    for p in phdrs:
        if p["type"] != 1:
            continue
        base = p["vaddr"] - lo
        src = data[p["offset"]:p["offset"] + p["filesz"]]
        mem[base:base + p["filesz"]] = src
        if p["memsz"] > p["filesz"]:
            mem[base + p["filesz"]:base + p["memsz"]] = b"\x00" * (p["memsz"] - p["filesz"])
    apply_relocations(mem, data, relas)
    return mem, phdrs, data


def relocation_counts(data, relas):
    counts: Dict[int, int] = {}
    for r_offset, r_type, r_addend, r_sym in iter_relocations(data, relas):
        counts[r_type] = counts.get(r_type, 0) + 1
    return counts


if __name__ == "__main__":
    import sys
    path = Path(sys.argv[1] if len(sys.argv) > 1
                else "~/nuxel-gnss-artifacts-DTK9/gpsd").expanduser()
    data, phdrs, by_name, relas = _read_elf(path)
    counts = relocation_counts(data, relas)
    print("relocations:", counts)
    # sanity: GlMeSrdAsicConfig vtable 0x7ab888 should point into .text
    mem, phdrs2, _ = load_image(path)
    v = struct.unpack_from("<Q", mem, 0x7AB888 - (min(p['vaddr'] & ~0xFFF for p in phdrs2 if p['type']==1)))[0]
    print("GlMeSrdAsicConfig vtable slot0 -> %#x" % v)
