import sys
from capstone import *

DATA = open('/Users/wicked/nuxel-gnss-artifacts-DTK9/gpsd','rb').read()
TEXT_BASE = 0x275000  # vaddr == offset for .text/.rodata (delta 0)

md = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN)
md.detail = True

def disasm(vaddr, count=120):
    off = vaddr - TEXT_BASE + TEXT_BASE  # file offset == vaddr in .text region
    code = DATA[off:off+count*4]
    for i in md.disasm(code, vaddr):
        print("%x:\t%s\t%s" % (i.address, i.mnemonic, i.op_str))

start = int(sys.argv[1], 16)
n = int(sys.argv[2]) if len(sys.argv) > 2 else 120
disasm(start, n)
