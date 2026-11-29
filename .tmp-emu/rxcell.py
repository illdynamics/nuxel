import sys, struct
sys.path.insert(0,'.tmp-emu')
from unicorn import Uc, UC_ARCH_ARM64, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm64_const import *
from elftools.elf.elffile import ELFFile
ELF='.vendor-ro/libsec-ril.so'
OBJ, STACK, STOP = 0x60000000, 0x70000000, 0x50000000
with open(ELF,'rb') as f:
    e=ELFFile(f)
    segs=[(s['p_vaddr'],s.data()) for s in e.iter_segments() if s['p_type']=='PT_LOAD']
    dyn=list(e.get_section_by_name('.dynsym').iter_symbols())
    syms={s.name:s['st_value'] for s in dyn}
    relocs=list(e.get_section_by_name('.rela.dyn').iter_relocations())
    plt_base=e.get_section_by_name('.plt')['sh_addr']
    plts={plt_base+32+i*16: dyn[r['r_info_sym']].name for i,r in enumerate(e.get_section_by_name('.rela.plt').iter_relocations())}
class Stop(Exception): pass
def run_rx(name, data_bytes, registrant=1):
    u=Uc(UC_ARCH_ARM64,UC_MODE_ARM)
    for base,size in [(0,0x500000),(OBJ,0x200000),(STACK,0x100000),(STOP,0x20000)]: u.mem_map(base,size)
    for base,data in segs: u.mem_write(base,data)
    for r in relocs:
        t=r['r_info_type']
        if t==1027: val=r['r_addend']
        elif t in (257,1025): val=dyn[r['r_info_sym']]['st_value']+r['r_addend']
        else: continue
        u.mem_write(r['r_offset'],struct.pack('<Q',val))
    def q(a,v): u.mem_write(a,struct.pack('<Q',v))
    q(OBJ,syms['_ZTV13IpcProtocol41']+16)
    q(OBJ+16,OBJ+0x2000); q(OBJ+0x2000,OBJ+0x3000); q(OBJ+0x3030,STOP)
    q(OBJ+0x68,OBJ+0x5000)
    u.reg_write(UC_ARM64_REG_TPIDR_EL0,OBJ+0x4000)
    sp=STACK+0x80000
    u.reg_write(UC_ARM64_REG_SP,sp); u.reg_write(UC_ARM64_REG_LR,STOP+4)
    # args: x0=this(OBJ), x1=data ptr, x2=int* (len?), x3=RegistrantType*, x4=?
    DATA=OBJ+0x10000
    u.mem_write(DATA,data_bytes)
    u.reg_write(UC_ARM64_REG_X1,DATA)
    u.reg_write(UC_ARM64_REG_X2,OBJ+0x11000)  # int scratch
    u.reg_write(UC_ARM64_REG_X3,OBJ+0x12000)  # registrant scratch
    u.reg_write(UC_ARM64_REG_X4,OBJ+0x13000)
    writes={}
    def hook(uc,addr,size,data):
        if addr in (STOP,STOP+4): uc.emu_stop(); return
        if addr in plts:
            sym=plts[addr]
            # log external calls; emulate broadly
            x0=uc.reg_read(UC_ARM64_REG_X0)
            writes.setdefault('calls',[]).append(sym)
            # crude libc stubs
            if sym in ('_Znwm',): 
                uc.reg_write(UC_ARM64_REG_X0, OBJ+0x14000); uc.reg_write(UC_ARM64_REG_PC,uc.reg_read(UC_ARM64_REG_LR)); return
            if sym in ('__strncpy_chk2','strncpy'):
                dst=uc.reg_read(UC_ARM64_REG_X0);src=uc.reg_read(UC_ARM64_REG_X1);n=uc.reg_read(UC_ARM64_REG_X2)
                s=bytes(uc.mem_read(src,n)); uc.mem_write(dst,s); uc.reg_write(UC_ARM64_REG_X0,dst); uc.reg_write(UC_ARM64_REG_PC,uc.reg_read(UC_ARM64_REG_LR)); return
            if sym and syms.get(sym) is None:
                # unknown external: skip (return x0)
                uc.reg_write(UC_ARM64_REG_PC,uc.reg_read(UC_ARM64_REG_LR)); return
            uc.reg_write(UC_ARM64_REG_PC,syms[sym]); return
    u.hook_add(UC_HOOK_CODE,hook)
    matches=[v for k,v in syms.items() if k.startswith(f'_ZN13IpcProtocol41{len(name)}{name}E')]
    print("target addr", [hex(m) for m in matches])
    try: u.emu_start(matches[0],STOP+8,count=3000000)
    except Exception as ex: print("emu stop:",ex)
    print("external calls:", writes.get('calls',[])[:20])
data=bytes.fromhex("00000400013230343038231ff376001d0100006e84140500003b570ffcff0c020000000000000000000000000000250100000000140500003b5c130000000000000000000000000000000000001700000000004e0c000028680f0000000000000000000000000000000000008201000000000019000038580f00000000000000")
# Build "full FMT frame" = 7-byte hdr + payload
frame=bytes([7+len(data),0,0,0,8,17,3])+data
run_rx('IpcRxNetCellInfoList', frame)
