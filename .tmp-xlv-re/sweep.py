import capstone, struct, re
img = open('ram_image.bin','rb').read()
BASE = 0x800000
md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB)

instrs = {}
CH = 512
for start in range(0, len(img)-4, CH):
    for i in md.disasm(img[start:start+CH], BASE+start):
        instrs[i.address] = (i.mnemonic, i.op_str, i.bytes.hex())
print("total decoded:", len(instrs))

TARGETS = {0x864d4e: 'rpc_engine.cpp-str', 0x808664: 'pvt_api_internal.cpp'}
for addr in sorted(instrs):
    m, ops, hx = instrs[addr]
    if m == 'adr':
        mm = re.search(r'#(0x[0-9a-f]+)', ops)
        if mm:
            v = int(mm.group(1), 0)
            if v in TARGETS:
                print("ADR 0x%08x -> 0x%x %s | %s %s" % (addr, v, TARGETS[v], m, ops))
    elif m == 'ldr' and '[pc' in ops:
        mm = re.search(r'#(\d+)\]', ops)
        if mm:
            po = (addr + 4 + int(mm.group(1))) & ~3 - BASE
            if 0 <= po + 4 <= len(img):
                v = struct.unpack_from('<I', img, po)[0]
                if v in TARGETS:
                    print("LDRPOOL 0x%08x -> [0x%08x]=0x%x %s" % (addr, BASE+po, v, TARGETS[v]))

hits = [(a, m, o) for a,(m,o,h) in instrs.items() if re.search(r'#(0xde|222)\b', o)]
print("== #222 sites:", len(hits))
for a,m,o in sorted(hits)[:40]: print("  0x%08x: %s %s" % (a,m,o))

# also any reference to 0x8fae78 as immediate or pool value
h78 = []
for addr in sorted(instrs):
    m, ops, hx = instrs[addr]
    if '0x8fae78' in ops: h78.append((addr,m,ops))
    elif m == 'ldr' and '[pc' in ops:
        mm = re.search(r'#(\d+)\]', ops)
        if mm:
            po = (addr + 4 + int(mm.group(1))) & ~3 - BASE
            if 0 <= po+4 <= len(img):
                v = struct.unpack_from('<I', img, po)[0]
                if v == 0x8fae78: h78.append((addr,m,'pool->0x8fae78'))
print("== 0x8fae78 refs:", len(h78))
for a,m,o in sorted(h78)[:20]: print("  0x%08x: %s %s" % (a,m,o))
