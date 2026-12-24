import sys
from capstone import *
DATA=open('/Users/wicked/nuxel-gnss-artifacts-DTK9/lhd','rb').read()
TEXT_BASE,TEXT_SIZE=0x18000,0x2ce24
md=Cs(CS_ARCH_ARM64,CS_MODE_LITTLE_ENDIAN)
targets={'GNSS_CONTROL':0xb525,'lhd_OnGnssControl':0xd032,'OnRpcTxNav':0x905a,
'GnssAck':0x91a4,'ESW:READY':0x9a02,'ReqGnss':0xc72a,'OnGnssData':0xbfea}
code=DATA[TEXT_BASE:TEXT_BASE+TEXT_SIZE]
insns=list(md.disasm(code,TEXT_BASE))
adrp_reg={}
for idx,i in enumerate(insns):
    if i.mnemonic=='adrp':
        reg,imm=i.op_str.split(', ')
        adrp_reg[reg]=(i.address,int(imm.replace('#',''),16))
    elif i.mnemonic=='add':
        p=i.op_str.split(', ')
        if len(p)==3 and p[1] in adrp_reg:
            pc,page=adrp_reg[p[1]]
            try: lo=int(p[2].replace('#',''),16) if '#' in p[2] else int(p[2])
            except ValueError: continue
            addr=page+lo
            for name,t in targets.items():
                if addr==t and i.address-pc<40: print("%x -> %s (%s)"%(i.address,name,hex(t)))
