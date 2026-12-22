import capstone, struct, re, sys
img = open('ram_image.bin','rb').read()
BASE = 0x800000
md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB)

def decode_at(addr):
    off = addr - BASE
    if off < 0 or off >= len(img): return None
    for i in md.disasm(img[off:off+8], addr):
        return i
    return None

visited = set()
worklist = [0x800161]
instrs = {}   # addr -> (mnemonic, op_str, bytes)
calls = set()
while worklist:
    a = worklist.pop()
    a &= ~1  # thumb align
    if a in visited or a < BASE or a >= BASE+len(img): continue
    visited.add(a)
    # linear decode this function until bx lr or runaway
    addr = a
    for _ in range(4096):
        off = addr - BASE
        if off+2 > len(img): break
        ins = decode_at(addr)
        if ins is None: break
        instrs[addr] = (ins.mnemonic, ins.op_str, ins.bytes.hex())
        m, ops = ins.mnemonic, ins.op_str
        if m in ('bx', 'bkpt', 'udf'):
            if m == 'bx': break
        if m.startswith('b') and ('#' in ops):
            tgt = None
            mm = re.search(r'#(0x[0-9a-f]+|\d+)', ops)
            if mm:
                tgt = int(mm.group(1), 0) & ~1
            if m in ('b', 'b.n') and tgt:
                worklist.append(tgt)
                break
            if m.startswith('bl') or m.startswith('bleq'):
                if tgt: calls.add(tgt); worklist.append(tgt)
        addr += ins.size

print("reachable instrs:", len(instrs), "functions seeded:", len(visited))

# resolve literal-pool loads and adr refs to target addrs
TARGETS = {0x864d4e: 'rpc_engine.cpp(str-in-patch_rpc_engine.cpp)',
           0x808664: 'pvt_api_internal.cpp',
           0x8fae78: 'assert Arg2 ptr'}
for addr, (m, ops, hx) in sorted(instrs.items()):
    if m == 'adr':
        mm = re.search(r'#(0x[0-9a-f]+)', ops)
        if mm and int(mm.group(1),0) in TARGETS:
            print("ADR ref 0x%08x -> %s" % (addr, TARGETS[int(mm.group(1),0)]))
    if m == 'ldr' and '[pc' in ops:
        mm = re.search(r'#(\d+)\]', ops)
        if mm:
            imm = int(mm.group(1))
            po = (addr + 4 + imm) & ~3 - BASE
            if 0 <= po+4 <= len(img):
                v = struct.unpack_from('<I', img, po)[0]
                if v in TARGETS:
                    print("LDR-pool 0x%08x -> [0x%08x]=0x%08x %s" % (addr, BASE+po, v, TARGETS[v]))

# immediates 222 / 74
for addr, (m, ops, hx) in sorted(instrs.items()):
    if re.search(r'#(0xde|222)\b', ops):
        print("LINE222: 0x%08x: %s %s" % (addr, m, ops))
print("--- done ---")
