import sys, struct
from capstone import *
DATA = open('/Users/wicked/nuxel-gnss-artifacts-DTK9/lhd','rb').read()
TEXT_BASE, TEXT_SIZE = 0x18000, 0x2ce24
md = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN)

CODE_TARGETS = {0x3d364:'disp', 0x3d388:'rpc24_handler', 0x35ef4:'navsender', 0x36198:'navpump', 0x3dbd4:'enc_data', 0x3dc40:'rxresp_disp', 0x3e3f8:'queue_val', 0x28db8:'chunk_read', 0x3ed54:'rel_txn_setup', 0x3dad0:'fn_3dad0', 0x40a9c:'sync_apply'}
STR_TARGETS = {0x7f71:'GlLhdInterface_ME2PE_RPC', 0x8e47:'LheBbdSsi', 0xd0c6:'asic_com_thru_TTY', 0xa722:'FWDone', 0xb04c:'FD_GOT_VERSION', 0xc900d:'EswPatchLoaded', 0x905a:'OnRpcTxNav_log', 0x91a4:'GnssAck', 0x9a02:'ESW_READY', 0xc72a:'ReqGnss', 0xbfea:'OnGnssData'}

code = DATA[TEXT_BASE:TEXT_BASE+TEXT_SIZE]
insns = list(md.disasm(code, TEXT_BASE))

# adrp/add resolution
adrp_reg = {}
refs = []  # (insn_addr, computed_addr, label)
for i in insns:
    if i.mnemonic == 'adrp':
        reg, imm = i.op_str.split(', ')
        adrp_reg[reg] = (i.address, int(imm.replace('#',''),16))
    elif i.mnemonic == 'add':
        p = [s.strip() for s in i.op_str.split(',')]
        if len(p) == 3 and p[1] in adrp_reg:
            pc, page = adrp_reg[p[1]]
            try: lo = int(p[2].replace('#',''),16) if '#' in p[2] else int(p[2])
            except ValueError: continue
            addr = page + lo
            for t, name in list(CODE_TARGETS.items()) + list(STR_TARGETS.items()):
                if addr == t and i.address - pc < 48:
                    refs.append((i.address, addr, name))

print("=== adrp/add refs ===")
for a, t, n in sorted(refs):
    print("%x -> %s (%x)" % (a, n, t))

# raw LE embeddings of code targets anywhere in file
print("=== raw LE embeddings (code targets) ===")
for t, name in CODE_TARGETS.items():
    pat = struct.pack('<Q', t)
    off = 0
    while True:
        off = DATA.find(pat, off)
        if off < 0: break
        print("%s @ file off %x (vaddr ~%x)" % (name, t, off))
        off += 1

# str xN,[xM,#0x10] inside functions referencing interesting strings or engine-ish offsets
print("=== str [reg,#0x10] near string refs ===")
ref_addrs = set(a for a, _, _ in refs)
for idx, i in enumerate(insns):
    if i.mnemonic == 'str' and '#0x10]' in i.op_str:
        window = insns[max(0,idx-60):idx+60]
        near = [r for r in refs if any(abs(w.address - r[0]) < 240 for w in window)]
        if near:
            print("%x: %s %s   (near %s)" % (i.address, i.mnemonic, i.op_str, [(hex(r[0]), r[2]) for r in near]))
