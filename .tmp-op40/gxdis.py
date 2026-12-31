#!/usr/bin/env python3
"""Capstone disasm helper for the hash-matched DTK9 gpsd (vaddr==file offset)."""
import sys, struct
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN

GPSD='/Users/wicked/nuxel-gnss-artifacts-DTK9/gpsd'
DATA=open(GPSD,'rb').read()
md=Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN)
md.detail=True

def disasm(vaddr, size):
    code=DATA[vaddr:vaddr+size]
    out=[]
    for i in md.disasm(code, vaddr):
        out.append(f"{i.address:#08x}: {i.mnemonic:10s} {i.op_str}")
    return "\n".join(out)

def xref_load(vaddr):
    """read a pointer-sized value at vaddr"""
    return struct.unpack_from('<Q', DATA, vaddr)[0]

if __name__=='__main__':
    a=int(sys.argv[1],16); n=int(sys.argv[2],16) if len(sys.argv)>2 else 0x200
    print(disasm(a,n))
