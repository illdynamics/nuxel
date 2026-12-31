import sys,g,re
from capstone import *
def annot(start,end):
    insns=list(g.md.disasm(g.D[start:end],start))
    page={}
    out=[]
    for i in insns:
        ops=[o.strip() for o in i.op_str.split(',')]
        note=''
        if i.mnemonic=='adrp': page[ops[0]]=int(ops[1].lstrip('#'),16)
        elif len(ops)==3 and ops[1] in page:
            try: lo=int(ops[2].lstrip('#'),0)
            except: continue
            s=g.cstr(page[ops[1]]+lo,70)
            if s: note='   ; "%s"'%s.replace('\n','')
        out.append("%x:\t%-8s %s%s"%(i.address,i.mnemonic,i.op_str,note))
    return '\n'.join(out)
def xref_scan(target):
    insns=list(g.md.disasm(g.D[g.TEXT[0]:g.TEXT[0]+g.TEXT[1]],g.TEXT[0]))
    page={}; res=[]
    for i in insns:
        ops=[o.strip() for o in i.op_str.split(',')]
        if i.mnemonic=='adrp': page[ops[0]]=(i.address,int(ops[1].lstrip('#'),16))
        elif len(ops)==3 and ops[1] in page:
            try: lo=int(ops[2].lstrip('#'),0)
            except: continue
            if page[ops[1]][1]+lo==target: res.append(i.address)
    return res
if __name__=='__main__':
    a=int(sys.argv[1],16); n=int(sys.argv[2]) if len(sys.argv)>2 else 200
    print(annot(a,a+n*4))
