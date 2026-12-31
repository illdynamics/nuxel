import struct
from capstone import *
DATA = open('/Users/wicked/nuxel-gnss-artifacts-DTK9/gpsd','rb').read()
TEXT_BASE, TEXT_SIZE = 0x275000, 0x4e7c08
md = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN)
code = DATA[TEXT_BASE:TEXT_BASE+TEXT_SIZE]

# collect all adrp with page in target pages
pages = {0xc8000}
insns = list(md.disasm(code, TEXT_BASE))
print("total insns:", len(insns))
adrps = {}
for idx, i in enumerate(insns):
    if i.mnemonic == 'adrp':
        reg, imm = i.op_str.split(', ')
        page = int(imm.replace('#',''), 16)
        if page in pages:
            adrp_reg = reg; adrp_page = page; adrp_pc = i.address; adrp_idx = idx
            # look ahead up to 30 insns for add dst,reg,#lo12
            for j in range(idx+1, min(idx+31, len(insns))):
                k = insns[j]
                if k.mnemonic == 'add':
                    p = k.op_str.split(', ')
                    if len(p)==3 and p[1]==adrp_reg:
                        lo = int(p[2].replace('#',''), 16) if '#' in p[2] else int(p[2])
                        print("%x adrp %s,#%x ; %x add -> %#x" % (adrp_pc, adrp_reg, adrp_page, k.address, adrp_page+lo))
                        break
                elif k.mnemonic not in ('mov','nop'):
                    # register clobbered? keep simple: only break if same reg reused as dst
                    p = k.op_str.split(', ')
                    if p and p[0]==adrp_reg and k.mnemonic!='ret':
                        pass
