import sys,struct,re
from capstone import *
P='/Users/wicked/nuxel-gnss-artifacts-DTK9/'
D=open(P+'gpsd','rb').read()
md=Cs(CS_ARCH_ARM64,CS_MODE_LITTLE_ENDIAN)
def cstr(v,n=90):
    if v is None or v<0 or v>=len(D): return ''
    e=D.find(b'\x00',v); s=D[v:e]
    try: return s.decode()[:n]
    except: return repr(s[:n])
def find_str(sub):
    out=[]
    i=0
    b=sub.encode() if isinstance(sub,str) else sub
    while True:
        j=D.find(b,i)
        if j<0: break
        out.append(j); i=j+1
    return out
TEXT=(0x275000,0x4e9170)
def disasm(vaddr,count=80):
    code=D[vaddr:vaddr+count*4]
    for i in md.disasm(code,vaddr):
        extra=''
        if i.mnemonic in ('adrp','add','ldr','b','bl'):
            pass
        print("%x:\t%-8s %s"%(i.address,i.mnemonic,i.op_str))
def xrefs(target, lo=TEXT[0], hi=TEXT[0]+TEXT[1]):
    """find adrp+add / adrp+ldr pairs resolving to target"""
    code=D[lo:hi]; res=[]; page={}
    for i in md.disasm(code,lo):
        if i.mnemonic=='adrp':
            r,imm=i.op_str.split(', '); page[r]=(i.address,int(imm.lstrip('#'),16))
        elif i.mnemonic in ('add','ldr','ldrb','ldrh'):
            p=[x.strip() for x in i.op_str.split(',')]
            if len(p)>=2 and p[-1] in page:
                pc,pg=page[p[-1]]
                try: lo2=int(p[-2].lstrip('#'),16) if '#' in p[-2] else int(p[-2])
                except: continue
                if pg+lo2==target: res.append(i.address)
    return res
