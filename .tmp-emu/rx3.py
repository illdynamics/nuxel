import sys, struct
from unicorn import Uc, UC_ARCH_ARM64, UC_MODE_ARM, UC_HOOK_CODE, UC_HOOK_MEM_UNMAPPED
from unicorn.arm64_const import *
from elftools.elf.elffile import ELFFile
ELF='.vendor-ro/libsec-ril.so'
OBJ=0x60000000; STACK=0x70000000; STOP=0x50000000; HEAP=0x80000000; DATA=0x90000000
with open(ELF,'rb') as f:
    e=ELFFile(f)
    segs=[(s['p_vaddr'],s.data()) for s in e.iter_segments() if s['p_type']=='PT_LOAD']
    dyn=list(e.get_section_by_name('.dynsym').iter_symbols())
    syms={s.name:s['st_value'] for s in dyn}
    relocs=list(e.get_section_by_name('.rela.dyn').iter_relocations())
    plt_base=e.get_section_by_name('.plt')['sh_addr']
    plts={plt_base+32+i*16: dyn[r['r_info_sym']].name for i,r in enumerate(e.get_section_by_name('.rela.plt').iter_relocations())}
def run(payload, wlog=None, nrec=8):
    u=Uc(UC_ARCH_ARM64,UC_MODE_ARM)
    for base,size in [(0,0x500000),(OBJ,0x400000),(STACK,0x100000),(STOP,0x20000),(HEAP,0x1000000),(DATA,0x100000)]: u.mem_map(base,size)
    for base,d in segs: u.mem_write(base,d)
    for r in relocs:
        t=r['r_info_type']; 
        if t==1027: val=r['r_addend']
        elif t in (257,1025): val=dyn[r['r_info_sym']]['st_value']+r['r_addend']
        else: continue
        u.mem_write(r['r_offset'],struct.pack('<Q',val))
    def q(a,v): u.mem_write(a,struct.pack('<Q',v))
    q(OBJ,syms['_ZTV13IpcProtocol41']+16)
    q(OBJ+16,OBJ+0x2000); q(OBJ+0x2000,OBJ+0x3000); q(OBJ+0x3030,STOP)
    q(OBJ+0x68,OBJ+0x5000)
    q(OBJ+0x18,HEAP)          # vec base table
    u.reg_write(UC_ARM64_REG_TPIDR_EL0,OBJ+0x4000)
    u.reg_write(UC_ARM64_REG_SP,STACK+0x80000); u.reg_write(UC_ARM64_REG_LR,STOP+4)
    u.mem_write(DATA,payload)
    u.reg_write(UC_ARM64_REG_X1,DATA)
    u.reg_write(UC_ARM64_REG_X2,OBJ+0x11000); u.reg_write(UC_ARM64_REG_X3,OBJ+0x12000); u.reg_write(UC_ARM64_REG_X4,OBJ+0x13000)
    hp=[HEAP+0x80000]; calls=[]; cellstores=[]
    def hook(uc,addr,size,d):
        if addr==STOP or addr==STOP+4: uc.emu_stop(); return
        if addr in plts:
            s=plts[addr]; calls.append(s)
            lr=uc.reg_read(UC_ARM64_REG_LR)
            if s=='_Znwm':
                p=hp[0]; hp[0]+=0x2000; uc.reg_write(UC_ARM64_REG_X0,p); uc.reg_write(UC_ARM64_REG_PC,lr); return
            if s=='_ZN15CellInfoListV14C1Ei':
                uc.reg_write(UC_ARM64_REG_X0,uc.reg_read(UC_ARM64_REG_X0)); uc.reg_write(UC_ARM64_REG_PC,lr); return
            if s in ('__strncpy_chk2','strncpy','__strlcpy_chk'):
                dst=uc.reg_read(UC_ARM64_REG_X0);src=uc.reg_read(UC_ARM64_REG_X1);n=uc.reg_read(UC_ARM64_REG_X2)
                try:
                    s2=bytes(uc.mem_read(src,min(n,4096))); uc.mem_write(dst,s2)
                except: pass
                uc.reg_write(UC_ARM64_REG_X0,dst); uc.reg_write(UC_ARM64_REG_PC,lr); return
            if syms.get(s) is not None:
                uc.reg_write(UC_ARM64_REG_PC,syms[s]); return
            uc.reg_write(UC_ARM64_REG_X0,0); uc.reg_write(UC_ARM64_REG_PC,lr); return
    u.hook_add(UC_HOOK_CODE,hook)
    m=[v for k,v in syms.items() if k.startswith('_ZN13IpcProtocol4120IpcRxNetCellInfoListE')]
    # b1a if len< 0x13? guard - if payload too short just skip
    exc=None
    try: u.emu_start(m[0],STOP+8,count=8000000)
    except Exception as ex: exc=(str(ex),hex(u.reg_read(UC_ARM64_REG_PC)))
    # result: object at OBJ, count at OBJ+0x14, vec at OBJ+0x18 → return "CellInfoListV14" (vector of uint16 or RIL_CellInfo pointers?).
    cnt=struct.unpack('<I',u.mem_read(OBJ+0x14,4))[0]
    vec=struct.unpack('<Q',u.mem_read(OBJ+0x18,8))[0]
    print("exc:",exc)
    print("count@0x14 =",cnt,"vec@0x18 =",hex(vec))
    print("unhandled/calls tail:",[c for c in calls[-6:]])
    print("unmapped? none")
    return u,cnt,vec
if __name__=='__main__':
    payload=bytes.fromhex("00000400013230343038231ff376001d0100006e84140500003b570ffcff0c020000000000000000000000000000250100000000140500003b5c130000000000000000000000000000000000001700000000004e0c000028680f0000000000000000000000000000000000008201000000000019000038580f00000000000000")
    frame=bytes([7+len(payload),0,0,0,8,17,3])+payload
    run(frame)
