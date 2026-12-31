import sys
from capstone import *
DATA = open('/Users/wicked/nuxel-gnss-artifacts-DTK9/lhd','rb').read()
TEXT_BASE, TEXT_SIZE = 0x18000, 0x2ce24
md = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN)
def disasm(vaddr, count=150):
    off = vaddr  # .text addr==off
    code = DATA[off:off+count*4]
    for i in md.disasm(code, vaddr):
        print("%x:\t%s\t%s" % (i.address, i.mnemonic, i.op_str))
start=int(sys.argv[1],16); n=int(sys.argv[2]) if len(sys.argv)>2 else 150
disasm(start,n)
