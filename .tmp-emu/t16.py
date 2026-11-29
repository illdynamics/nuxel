import sys; sys.path.insert(0,'.tmp-emu')
import emu
STR=emu.STR
A=STR+0x400
def pre(u): u.mem_write(A,b"ims.mnc008.mcc204.gprs\0")
# correct ABI: x1=cid(h), x2=apn, x3=char, x4=int(proto?), x5=int(open?) ; x0=this injected
for proto in (0,2,3,4):
  for x5 in (0,1,5):
    res=emu.run('IpcTxSetPdpContext',[2,A,0,proto,x5],pre=pre)
    if res[0]=='OK':
      b=res[1][0]; print('proto',proto,'open',x5,'hdr',b[:9].hex(),'apn@',b[9:9+22].hex())
    else: print('proto',proto,'open',x5,res)
