import struct
D=open('/Users/wicked/nuxel-gnss-artifacts-DTK9/gpsd','rb').read()
RELA={}  # offset -> target vaddr (relative relocs)
off=0x5a48; size=0x4afb8
for a in range(off,off+size,24):
    r_offset,r_info,r_addend=struct.unpack_from('<QQq',D,a)
    typ=r_info & 0xffffffff
    if typ==8 or typ==1027:   # R_AARCH64_RELATIVE / ABSOLUTE
        RELA[r_offset]=r_addend
TEXT_LO,TEXT_HI=0x275000,0x275000+0x4e7c08
def q(a): return struct.unpack_from('<Q',D,a)[0] if a<len(D) else 0
def slot(a):
    """resolved pointer value at vaddr a (reloc-aware)"""
    v=RELA.get(a, q(a))
    return v
def in_text(v): return TEXT_LO<=v<TEXT_HI
def dis_target(v): return v-0x275000 if in_text(v) else None
