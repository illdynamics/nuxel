import sys, struct
sys.path.insert(0,'.tmp-emu')
from unicorn import Uc, UC_ARCH_ARM64, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm64_const import *
from elftools.elf.elffile import ELFFile
ELF='.vendor-ro/libsec-ril.so'
OBJ=0x60000000; STACK=0x70000000; STOP=0x50000000; HEAP=0x80000000
with open(ELF,'rb') as f:
    e=ELFFile(f)
    segs=[(s['p_vaddr'],s.data()) for s in e.iter_segments() if s['p_type']=='PT_LOAD']
    dyn=list(e.get_section_by_name('.dynsym').iter_symbols())
    syms={s.name:s['st_value'] for s in dyn}
    relocs=list(e.get_section_by_name('.rela.dyn').iter_relocations())
    plt_base=e.get_section_by_name('.plt')['sh_addr']
    plts={plt_base+32+i*16: dyn[r['r_info_sym']].name for i,r in enumerate(e.get_section_by_name('.rela.plt').iter_relocations())}
    text=e.get_section_by_name('.text'); TEXT_LO=text['sh_addr']; TEXT_HI=TEXT_LO+text['sh_size']
heap_ptr=[HEAP]
touched=set()
def run(data, verbose=False):
    u=Uc(UC_ARCH_ARM64,UC_MODE_ARM)
    for base,size in [(0,0x500000),(OBJ,0x200000),(STACK,0x100000),(STOP,0x20000),(HEAP,0x400000)]: u.mem_map(base,size)
    for base,d in segs: u.mem_write(base,d)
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
    # object+0x18 = StringList* heap obj region; +0x10 = count
    u.reg_write(UC_ARM64_REG_TPIDR_EL0,OBJ+0x4000)
    u.reg_write(UC_ARM64_REG_SP,STACK+0x80000); u.reg_write(UC_ARM64_REG_LR,STOP+4)
    DATA=OBJ+0x10000; u.mem_write(DATA,data)
    u.reg_write(UC_ARM64_REG_X1,DATA)
    u.reg_write(UC_ARM64_REG_X2,OBJ+0x11000); u.reg_write(UC_ARM64_REG_X3,OBJ+0x12000); u.reg_write(UC_ARM64_REG_X4,OBJ+0x13000)
    # set q(OBJ+0x18, HEAP) for the vector base? the code loads [x19,#0x18] = ptr table
    q(OBJ+0x18, HEAP+0x1000)
    writes=[]
    def hook(uc,addr,size,d):
        if addr==STOP:
            # capture X1,X2
            try: writes.append(('STOP_CAPTURE', uc.reg_read(UC_ARM64_REG_X1), uc.reg_read(UC_ARM64_REG_X2)))
            except: pass
            uc.emu_stop(); return
        if addr==STOP+4: uc.emu_stop(); return
        if addr in plts:
            sym=plts[addr]
            if sym=='_Znwm':
                p=heap_ptr[0]; heap_ptr[0]+=0x1000
                uc.reg_write(UC_ARM64_REG_X0,p); uc.reg_write(UC_ARM64_REG_PC,uc.reg_read(UC_ARM64_REG_LR)); return
            if sym in ('__strncpy_chk2',):
                dst=uc.reg_read(UC_ARM64_REG_X0);src=uc.reg_read(UC_ARM64_REG_X1);n=uc.reg_read(UC_ARM64_REG_X2)
                s=bytes(uc.mem_read(src,n)); uc.mem_write(dst,s); uc.reg_write(UC_ARM64_REG_X0,dst); uc.reg_write(UC_ARM64_REG_PC,uc.reg_read(UC_ARM64_REG_LR)); return
            if syms.get(sym) is not None:
                uc.reg_write(UC_ARM64_REG_PC,syms[sym]); return
            # unknown external: stub return 0/ptr
            if sym in ('_ZN5Modem16NotifyRegistrantE14RegistrantTypeP7RilDatai','_ZN15CellInfoListV14C1Ei'):
                # CellInfo ctor: just return the ptr
                if sym=='_ZN15CellInfoListV14C1Ei':
                    uc.reg_write(UC_ARM64_REG_PC,uc.reg_read(UC_ARM64_REG_LR)); return
                uc.reg_write(UC_ARM64_REG_PC,uc.reg_read(UC_ARM64_REG_LR)); return
            uc.reg_write(UC_ARM64_REG_X0,0); uc.reg_write(UC_ARM64_REG_PC,uc.reg_read(UC_ARM64_REG_LR)); return
    u.hook_add(UC_HOOK_CODE,hook)
    m=[v for k,v in syms.items() if k.startswith('_ZN13IpcProtocol4120IpcRxNetCellInfoListE')]
    trace=[]
    def th(uc,addr,sz,d):
        if addr in plts:
            trace.append(plts[addr])
    u.hook_add(UC_HOOK_CODE,th)
    try: u.emu_start(m[0],STOP+8,count=5000000)
    except Exception as ex:
        print("emu_exc:",ex,"pc",hex(u.reg_read(UC_ARM64_REG_PC)))
        print("trace:",trace[-12:])
    print("STOP captures:", writes[:5])
    # Read object+0x14 (count) and object+0x18 (vec)
    cnt=struct.unpack('<I',u.mem_read(OBJ+0x14,4))[0]
    vec=struct.unpack('<Q',u.mem_read(OBJ+0x18,8))[0]
    print("count@OBJ+0x14 =",cnt,"vec@OBJ+0x18 =",hex(vec))
    if vec:
        try:
            for i in range(cnt):
                e0=struct.unpack('<I',u.mem_read(vec+i*4,4))[0]
                print("  vec[",i,"] =",hex(e0))
        except Exception as ex: print("vec read err",ex)
data=bytes.fromhex("00000400013230343038231ff376001d0100006e84140500003b570ffcff0c020000000000000000000000000000250100000000140500003b5c130000000000000000000000000000000000001700000000004e0c000028680f0000000000000000000000000000000000008201000000000019000038580f00000000000000")
frame=bytes([7+len(data),0,0,0,8,17,3])+data
run(frame)
