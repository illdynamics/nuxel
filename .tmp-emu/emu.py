#!/usr/bin/env python3
# offline vendor emulator harness (synthetic data only)
import sys, struct, hashlib
from pathlib import Path
from elftools.elf.elffile import ELFFile
from unicorn import Uc, UC_ARCH_ARM64, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm64_const import *

ELF=sys.argv[1] if len(sys.argv)>1 else ".vendor-ro/libsec-ril.so"
OBJ, STR, STACK, STOP = 0x60000000, 0x60008000, 0x70000000, 0x50000000
with open(ELF,'rb') as f:
    e=ELFFile(f)
    segments=[(s['p_vaddr'],s.data()) for s in e.iter_segments() if s['p_type']=='PT_LOAD']
    dyn=list(e.get_section_by_name('.dynsym').iter_symbols())
    syms={s.name:s['st_value'] for s in dyn}
    relocs=list(e.get_section_by_name('.rela.dyn').iter_relocations())
    plt_base=e.get_section_by_name('.plt')['sh_addr']
    plts={plt_base+32+i*16: dyn[r['r_info_sym']].name for i,r in enumerate(e.get_section_by_name('.rela.plt').iter_relocations())}

class Stopped(Exception): pass

def run(name,args,logs=None,pre=None):
    u=Uc(UC_ARCH_ARM64,UC_MODE_ARM)
    for base,size in [(0,0x500000),(OBJ,0x100000),(STACK,0x100000),(STOP,0x1000)]:u.mem_map(base,size)
    for base,data in segments:u.mem_write(base,data)
    for r in relocs:
        t=r['r_info_type']
        if t==1027: val=r['r_addend']
        elif t in [257,1025]: val=dyn[r['r_info_sym']]['st_value']+r['r_addend']
        else: continue
        u.mem_write(r['r_offset'],struct.pack('<Q',val))
    def q(a,v):u.mem_write(a,struct.pack('<Q',v))
    q(OBJ,syms['_ZTV13IpcProtocol41']+16)
    q(OBJ+16,OBJ+0x2000); q(OBJ+0x2000,OBJ+0x3000); q(OBJ+0x3030,STOP)
    q(OBJ+0x68,OBJ+0x5000)
    u.reg_write(UC_ARM64_REG_TPIDR_EL0,OBJ+0x4000)
    sp=STACK+0x80000
    u.reg_write(UC_ARM64_REG_SP,sp);u.reg_write(UC_ARM64_REG_LR,STOP+4)
    _xl=0
    for i,arg in enumerate([OBJ]+args):
        if isinstance(arg,tuple) and arg[0]=='x':
            u.reg_write(UC_ARM64_REG_X0+arg[1],arg[2]); _xl=max(_xl,arg[1])
        else:
            u.reg_write(UC_ARM64_REG_X0+i,arg); _xl=max(_xl,i)
    u.mem_write(STR, bytes(range(16))); u.mem_write(STR+32, bytes(range(16,32)))
    if pre: pre(u)
    captured=[]
    def hook(uc,addr,size,data):
        if addr==STOP:
            ptr=uc.reg_read(UC_ARM64_REG_X1);n=uc.reg_read(UC_ARM64_REG_X2)
            captured.append(bytes(uc.mem_read(ptr,n)));uc.emu_stop();return
        if addr==STOP+4:uc.emu_stop();return
        if addr not in plts:return
        symbol=plts[addr]
        if symbol=='strlen':
            ptr=uc.reg_read(UC_ARM64_REG_X0);ret=bytes(uc.mem_read(ptr,4096)).index(0)
        elif symbol=='strlcpy' or symbol=='_ZN6Region11GetInstanceEv':
            if symbol=='strlcpy':
                dst=uc.reg_read(UC_ARM64_REG_X0);src=uc.reg_read(UC_ARM64_REG_X1);n=uc.reg_read(UC_ARM64_REG_X2)
                s=bytes(uc.mem_read(src,4096)).split(b'\0')[0]
                uc.mem_write(dst,s[:max(0,n-1)]+b'\0'); ret=len(s)
            else: ret=OBJ+0x6000
        elif symbol=='_Z12ReadPropertyPKciPcS0_':
            dst=uc.reg_read(UC_ARM64_REG_X2);src=uc.reg_read(UC_ARM64_REG_X3)
            value=bytes(uc.mem_read(src,128)).split(b'\0')[0]+b'\0'
            uc.mem_write(dst,value);ret=len(value)-1
        elif symbol=='_Z14CompareStringsPKcz':ret=0
        elif symbol=='memset':
            dst=uc.reg_read(UC_ARM64_REG_X0);n=uc.reg_read(UC_ARM64_REG_X2)
            uc.mem_write(dst,bytes([uc.reg_read(UC_ARM64_REG_X1)&255])*n);ret=dst
        elif symbol in ('__memcpy_chk','memcpy'):
            dst=uc.reg_read(UC_ARM64_REG_X0);src=uc.reg_read(UC_ARM64_REG_X1)
            n=uc.reg_read(UC_ARM64_REG_X2);cap=uc.reg_read(UC_ARM64_REG_X3)
            if symbol=='__memcpy_chk' and n>cap:raise RuntimeError('copy overflow')
            if n:uc.mem_write(dst,bytes(uc.mem_read(src,n)))
            ret=dst
        elif symbol.startswith('_ZN6Region') or symbol=='__android_log_buf_print':
            if logs is not None and symbol=='__android_log_buf_print':
                try:
                    fmt=uc.reg_read(UC_ARM64_REG_X4); b=bytes(uc.mem_read(fmt,256)).split(b'\0')[0]
                    logs.append(b)
                except Exception: pass
            ret=0
        elif syms.get(symbol):
            uc.reg_write(UC_ARM64_REG_PC,syms[symbol]);return
        else:raise RuntimeError(f'unhandled {symbol} at {addr:x}')
        uc.reg_write(UC_ARM64_REG_X0,ret);uc.reg_write(UC_ARM64_REG_PC,uc.reg_read(UC_ARM64_REG_LR))
    u.hook_add(UC_HOOK_CODE,hook)
    matches=[v for k,v in syms.items() if k.startswith(f'_ZN13IpcProtocol41{len(name)}{name}E')]
    if len(matches)!=1: raise RuntimeError(f'non-unique {name}: {matches}')
    addr=matches[0]
    try: u.emu_start(addr,STOP+8,count=2000000)
    except Exception as ex: return ('ERR',str(ex))
    if not captured: return ('NOTX',u.reg_read(UC_ARM64_REG_X0))
    return ('OK',captured)
