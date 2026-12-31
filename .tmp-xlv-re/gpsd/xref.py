import sys, collections
from elftools.elf.elffile import ELFFile
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN
from capstone.arm64 import ARM64_OP_REG, ARM64_OP_IMM

G = "/Users/wicked/nuxel-gnss-artifacts-DTK9/gpsd"
elf = ELFFile(open(G, "rb"))
text = elf.get_section_by_name(".text")
tdata = text.data(); tvaddr = text["sh_addr"]

targets = {}
for a in sys.argv[1:]:
    name, va = a.split("@"); targets[int(va, 16)] = name

md = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN)
md.detail = True
adrps = []
for ins in md.disasm(tdata, tvaddr):
    if ins.mnemonic == "adrp" and len(ins.operands) >= 2:
        o0, o1 = ins.operands[0], ins.operands[1]
        if o0.type == ARM64_OP_REG and o1.type == ARM64_OP_IMM:
            adrps.append((ins.address, o0.reg, o1.imm))

def find_refs(va):
    page = va & ~0xFFF; lo = va & 0xFFF
    hits = []
    for addr, reg, pg in adrps:
        if pg != page: continue
        buf = tdata[addr - tvaddr: addr - tvaddr + 40]
        for ins in md.disasm(buf, addr):
            if ins.mnemonic == "add" and len(ins.operands) == 3:
                o0, o1 = ins.operands[0], ins.operands[1]
                if (o0.type == ARM64_OP_REG and o0.reg == reg
                        and o1.type == ARM64_OP_IMM and o1.imm == lo):
                    hits.append(addr); break
            elif ins.mnemonic == "adrp":
                break
    return hits

for va, name in sorted(targets.items()):
    hits = find_refs(va)
    print("%-28s %#x -> %d refs: %s" % (name, va, len(hits),
          ", ".join(hex(h) for h in hits[:16])))
