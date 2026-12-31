#!/usr/bin/env python3
"""Static recovery of ESW RPC method (method_id, sub_id) pairs from gpsd.

Each Add/AddMethodHeader call site is preceded immediately by the sub_id in w2
and the method_id in w1.  We read the *last* w1/w2 assignment before the call
(reachable within the same basic block), which is the actual RPC selection,
not a stray buffer-size constant.
"""
from __future__ import annotations

import io
import json
import lzma
import re
import subprocess
from pathlib import Path

ADD_ADDR = 0x49541C
ADD_HDR_ADDR = 0x4954B0
REGION_LO, REGION_HI = 0x498D40, 0x49E800


def load_symbols(gpsd: Path):
    from elftools.elf.elffile import ELFFile
    with gpsd.open("rb") as f:
        elf = ELFFile(f)
        sec = elf.get_section_by_name(".gnu_debugdata")
        dbg = lzma.decompress(sec.data())
    e = ELFFile(io.BytesIO(dbg))
    symtab = e.get_section_by_name(".symtab")
    out = []
    for sym in symtab.iter_symbols():
        if sym["st_info"]["type"] == "STT_FUNC":
            out.append((sym["st_value"], sym["st_size"], sym.name))
    out.sort()
    return out


def owning_symbol(syms, addr):
    for a, s, n in syms:
        if a <= addr < a + s:
            return n
    return "(unknown)"


def main(gpsd: Path):
    syms = load_symbols(gpsd)
    r = subprocess.run(
        ["aarch64-linux-gnu-objdump", "-d",
         "--start-address=%#x" % REGION_LO,
         "--stop-address=%#x" % REGION_HI, str(gpsd)],
        capture_output=True, text=True)
    code = []
    for ln in r.stdout.splitlines():
        m = re.match(r"^\s*([0-9a-f]+):\s+(.+?)(?:\s+//.*)?$", ln)
        if m:
            a = int(m.group(1), 16)
            if a >= REGION_LO:
                code.append((a, m.group(2)))

    results = []
    for i, (addr, text) in enumerate(code):
        kind = None
        if ("49541c" in text):
            kind = "Add"
        elif ("4954b0" in text):
            kind = "AddMethodHeader"
        else:
            continue
        method = sub = None
        # walk back to the previous branch/ret to bound the block
        for a2, t2 in code[i - 1::-1]:
            if re.search(r"\b(b|bl|ret|br|blr|b\.\w+)\b", t2) and a2 != addr:
                break
            m1 = re.search(r"(?:mov|orr)\s+w1,\s*(?:wzr,\s*)?#(0x[0-9a-fA-F]+|\d+)$", t2.strip())
            m2 = re.search(r"(?:mov|orr)\s+w2,\s*(?:wzr,\s*)?#(0x[0-9a-fA-F]+|\d+)$", t2.strip())
            if method is None and m1:
                v = m1.group(1)
                method = int(v, 0) if v.startswith("0x") else int(v)
            if sub is None and m2:
                v = m2.group(1)
                sub = int(v, 0) if v.startswith("0x") else int(v)
            if method is not None and sub is not None:
                break
        results.append({
            "call_addr": addr, "kind": kind,
            "method_id": method, "sub_id": sub,
            "owner": owning_symbol(syms, addr),
        })
    return results


if __name__ == "__main__":
    import os
    gpsd = Path(os.path.expanduser("~/nuxel-gnss-artifacts-DTK9/gpsd"))
    results = main(gpsd)
    print(json.dumps(results, indent=2))
