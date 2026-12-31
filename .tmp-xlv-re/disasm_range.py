#!/usr/bin/env python3
import sys, struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB

BASE = 0x800000
img = open(sys.argv[1] if len(sys.argv)>1 else "/Users/wicked/x/nuxel-pwn-gnss-final/.tmp-xlv-re/ram_image.bin","rb").read()
md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
md.detail = True

def disasm(start, end):
    off = start - BASE
    code = img[off:end-BASE]
    for ins in md.disasm(code, start):
        print("0x%08x: %-24s %s %s" % (ins.address, ins.bytes.hex(), ins.mnemonic, ins.op_str))

def dump(start, n=64):
    off = start - BASE
    b = img[off:off+n]
    for i in range(0, len(b), 16):
        print("0x%08x: %s" % (start+i, " ".join("%02x"%x for x in b[i:i+16])))

def u32(addr):
    off = addr - BASE
    return struct.unpack_from("<I", img, off)[0]

if sys.argv[2] == "dump":
    dump(int(sys.argv[3],16), int(sys.argv[4]) if len(sys.argv)>4 else 64)
elif sys.argv[2] == "u32":
    print(hex(u32(int(sys.argv[3],16))))
else:
    disasm(int(sys.argv[2],16), int(sys.argv[3],16))
